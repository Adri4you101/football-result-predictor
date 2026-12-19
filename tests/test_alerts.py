import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from frp import alerts

NOW = datetime(2026, 12, 8, 17, 0, tzinfo=timezone.utc)


def _match(id_, minutes, status="predicted", best="2-1", missing=None):
    start = (NOW + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")
    side = {"formation": "4-3-3", "starters": [], "missing": missing or {"attack": [], "defence": []}, "absences": []}
    return {"id": id_, "start_utc": start, "home": "Villarreal", "away": "Sabah FK",
            "prob": {"1": 0.8176, "X": 0.1141, "2": 0.0683},
            "best": {"score": best, "expected_points": 2.11, "most_likely": best},
            "lineup": {"status": status, "home": side, "away": dict(side)}}


def test_pending_only_in_the_previous_hour_and_until_kick_off():
    data = {"champions": {"matches": [_match(1, 45), _match(2, 90), _match(3, -5), _match(4, 30), _match(5, 20)]}}
    alerted = {"champions:4": "2026-12-08T17:30:00Z",  # old format (no XI saved): done
               "champions:5": {"start": "2026-12-08T17:20:00Z", "xi": {"home": [], "away": []}}}
    pend = alerts.pending(data, alerted, NOW)
    assert [(c, p["id"]) for c, p in pend] == [("champions", 1), ("champions", 5)]  # 5 can still be corrected


def test_pending_includes_the_one_hour_limit():
    data = {"laliga": {"matches": [_match(7, 60)]}}
    assert len(alerts.pending(data, {}, NOW)) == 1


def test_alert_text_unchanged():
    t = alerts.alert_text("champions", _match(1, 45, "confirmed", "3-1"), _match(1, 45, "predicted", "3-1"))
    assert "Villarreal – Sabah FK" in t
    assert "18:45" in t  # Madrid time
    assert "3-1 (unchanged)" in t
    assert "82%" in t


def test_alert_text_with_change_and_missing_players():
    new = _match(1, 45, "confirmed", "2-1", missing={"attack": ["G. Moreno"], "defence": ["J. Foyth"]})
    t = alerts.alert_text("champions", new, _match(1, 45, "predicted", "3-1"))
    assert "2-1 (was 3-1)" in t
    assert "G. Moreno" in t and "J. Foyth" in t


def test_send_telegram_does_not_leak_the_token():
    def respond(request):
        return httpx.Response(401, json={"ok": False})
    client = httpx.Client(transport=httpx.MockTransport(respond))
    with pytest.raises(RuntimeError) as e:
        alerts.send_telegram("123:SECRET", "42", "hello", client=client)
    assert "SECRET" not in str(e.value) and "401" in str(e.value)


def _with_xi(m, home):
    m["lineup"]["home"] = dict(m["lineup"]["home"], starters=home)
    return m


def _prepare(tmp_path, monkeypatch, status_after, xi=("A", "B")):
    web = tmp_path / "site"
    web.mkdir()
    (web / "champions.json").write_text(json.dumps({"matches": [_match(1, 45, "predicted", "3-1")]}))
    alerts_path = tmp_path / "alerts.json"

    def predict():
        m = _with_xi(_match(1, 45, status_after, "2-1"), list(xi))
        (web / "champions.json").write_text(json.dumps({"matches": [m]}))
        return 0
    sent = []
    monkeypatch.setattr(alerts, "send_telegram", lambda token, chat, text, client=None: sent.append(text))
    return web, alerts_path, predict, sent


def test_alert_confirmed_sends_and_does_not_repeat(tmp_path, monkeypatch):
    web, path, predict, sent = _prepare(tmp_path, monkeypatch, "confirmed")
    kw = dict(web=web, alerts_path=path, predict=predict, now=NOW, token="t", chat="c")
    assert alerts.alert(**kw) == 0
    assert len(sent) == 1 and "2-1 (was 3-1)" in sent[0]
    assert "champions:1" in json.loads(path.read_text())
    calls = []
    kw["predict"] = lambda: calls.append(1) or predict()
    assert alerts.alert(**kw) == 0
    assert calls == [1] and len(sent) == 1  # rechecked until kick-off, but the same XI isn't sent again


def test_alert_sends_a_correction_when_the_confirmed_xi_changes(tmp_path, monkeypatch):
    web, path, predict, sent = _prepare(tmp_path, monkeypatch, "confirmed", xi=("Livaković", "Balde"))
    kw = dict(web=web, alerts_path=path, predict=predict, now=NOW, token="t", chat="c")
    alerts.alert(**kw)

    def corrected():
        m = _with_xi(_match(1, 45, "confirmed", "2-1"), ["J. García", "Balde"])
        (web / "champions.json").write_text(json.dumps({"matches": [m]}))
        return 0
    kw["predict"] = corrected
    alerts.alert(**kw)
    assert len(sent) == 2 and "XI corrected" in sent[1]
    assert "Villarreal: in J. García · out Livaković" in sent[1] and "Sabah FK" not in sent[1].split("\n", 2)[2]
    assert json.loads(path.read_text())["champions:1"]["xi"]["home"] == ["J. García", "Balde"]
    alerts.alert(**kw)
    assert len(sent) == 2  # same corrected XI: nothing new


def test_no_more_checks_after_kick_off(tmp_path, monkeypatch):
    web, path, predict, sent = _prepare(tmp_path, monkeypatch, "confirmed")
    alerts.alert(web=web, alerts_path=path, predict=predict, now=NOW, token="t", chat="c")
    calls = []
    later = NOW + timedelta(minutes=46)
    assert alerts.alert(web=web, alerts_path=path, predict=lambda: calls.append(1) or 0, now=later,
                        token="t", chat="c") == 0
    assert calls == []


def test_alert_predicted_does_not_send_and_stays_pending(tmp_path, monkeypatch):
    web, path, predict, sent = _prepare(tmp_path, monkeypatch, "predicted")
    assert alerts.alert(web=web, alerts_path=path, predict=predict, now=NOW, token="t", chat="c") == 0
    assert sent == []
    assert not path.exists() or "champions:1" not in json.loads(path.read_text())


def test_alert_without_telegram_does_not_mark_as_alerted(tmp_path, monkeypatch):
    web, path, predict, sent = _prepare(tmp_path, monkeypatch, "confirmed")
    assert alerts.alert(web=web, alerts_path=path, predict=predict, now=NOW, token=None, chat=None) == 1
    assert not path.exists() or "champions:1" not in json.loads(path.read_text())


def test_cli_alert_uses_predict_and_keys(monkeypatch):
    from frp import cli
    seen = {}
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "c")
    monkeypatch.setattr(alerts, "alert", lambda predict, now, token, chat: seen.update(
        predict=predict, token=token, chat=chat) or 0)
    assert cli.main(["alert"]) == 0
    assert seen == {"predict": cli.cmd_predict, "token": "t", "chat": "c"}
