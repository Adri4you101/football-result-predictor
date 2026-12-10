import json
from datetime import date, datetime, timezone
from pathlib import Path

import httpx

from frp.sources.rfef import download_rfef, load_rfef, to_dataframe

FIX = Path(__file__).parent / "fixtures"
ROUNDS = {"15": json.loads((FIX / "rfef_r15.json").read_text()), "16": json.loads((FIX / "rfef_r16.json").read_text())}


def _client(calls):
    def respond(req):
        r = req.url.params["r"]
        calls.append(r)
        return httpx.Response(200, json=ROUNDS.get(r, {"events": None}))
    return httpx.Client(transport=httpx.MockTransport(respond))


def test_download_and_load(tmp_path):
    calls = []
    download_rfef("2026-2027", tmp_path, _client(calls), rounds=range(14, 18), pause=0, today=date(2026, 12, 8))
    assert calls == ["14", "15", "16", "17"]
    ps = load_rfef(tmp_path)
    caceres = [p for p in ps if "Cacereño" in (p.home, p.away)]
    played, pending = caceres
    assert (played.home, played.away, played.home_goals, played.away_goals) == ("Cacereño", "Real Unión", 0, 2)
    assert played.start_utc == datetime(2026, 12, 6, 17, 15, tzinfo=timezone.utc) and played.matchday == 15
    assert pending.home_goals is None and pending.finished is False
    df = to_dataframe(ps)
    assert len(df) == 3 and set(df.competition) == {"RFEF1"}


def test_selective_refresh(tmp_path):
    calls = []
    c = _client(calls)
    download_rfef("2026-2027", tmp_path, c, rounds=range(14, 18), pause=0, today=date(2026, 12, 8))
    calls.clear()
    download_rfef("2026-2027", tmp_path, c, rounds=range(14, 18), pause=0, today=date(2026, 12, 8))
    # 14 and 17 empty and already requested: not repeated; 15 (played < 10 days ago) and 16 (pending) are
    assert calls == ["15", "16"]
    calls.clear()
    download_rfef("2026-2027", tmp_path, c, rounds=range(14, 18), pause=0, today=date(2026, 12, 30))
    # 15 is now old and complete; the empty ones (14, 17) are requested again every week; 16 still has no result
    assert calls == ["14", "16", "17"]


def test_retries_on_rate_limit(tmp_path):
    responses = [httpx.Response(429), httpx.Response(200, json=ROUNDS["15"])]
    c = httpx.Client(transport=httpx.MockTransport(lambda req: responses.pop(0)))
    download_rfef("2026-2027", tmp_path, c, rounds=[15], pause=0, wait_429=0, today=date(2026, 12, 8))
    assert len(load_rfef(tmp_path)) == 3


def test_distant_matchdays_are_not_refreshed(tmp_path):
    calls = []
    c = _client(calls)
    download_rfef("2026-2027", tmp_path, c, rounds=[16], pause=0, today=date(2026, 11, 1))
    calls.clear()
    download_rfef("2026-2027", tmp_path, c, rounds=[16], pause=0, today=date(2026, 11, 1))
    assert calls == []  # matchday 16 (13 Dec) is more than 2 weeks away: no need to request it again


def test_empty_matchday_is_requested_again_after_a_week(tmp_path):
    calls = []
    c = _client(calls)
    download_rfef("2027-2028", tmp_path, c, rounds=[1], pause=0, today=date(2027, 7, 1))  # no fixtures yet
    download_rfef("2027-2028", tmp_path, c, rounds=[1], pause=0, today=date(2027, 7, 3))
    assert calls == ["1"]  # empty 2 days ago: not repeated yet
    download_rfef("2027-2028", tmp_path, c, rounds=[1], pause=0, today=date(2027, 7, 8))
    assert calls == ["1", "1"]  # after a week it is requested again


def test_no_wait_after_last_attempt(tmp_path, monkeypatch):
    import frp.sources.rfef as rfef
    waits = []
    monkeypatch.setattr(rfef.time, "sleep", lambda s: waits.append(s))
    c = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(429)))
    import pytest
    with pytest.raises(RuntimeError):
        download_rfef("2026-2027", tmp_path, c, rounds=[15], pause=0, wait_429=10, today=date(2026, 12, 8))
    assert waits == [10, 20, 30]  # 4 attempts, 3 waits
