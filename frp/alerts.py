"""Telegram alerts when the confirmed XI comes out (phase 3).

Every 10 minutes (GitHub Actions) we check whether any match starts in less than an hour and hasn't been alerted yet.
`python -m frp.alerts` only does that check (no dependencies, so an empty run takes seconds) and writes
`pending=true|false` to $GITHUB_OUTPUT. If there is one, `python -m frp alert` recomputes everything; once the XI
is confirmed, it sends a message and records it (with the XI sent) in data/alerts.json. BSD sometimes marks a
provisional XI as confirmed and fixes it minutes later (Zaragoza–Barcelona, 15 Dec), so alerted matches keep being
checked until kick-off and a correction is sent if the confirmed XI changes.

The token and chat go in TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID (.env or secrets), never in the repo or in logs.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

WEB = Path("site/data")
ALERTS = Path("data/alerts.json")
COMPETITIONS = {"laliga": "LaLiga", "champions": "Champions", "copa": "Copa",
                "premier": "Premier League"}  # premier: Boxing Day round only, remove after 27 Dec
BEFORE = timedelta(minutes=60)
MADRID = ZoneInfo("Europe/Madrid")
WEB_URL = "https://adri4you101.github.io/football-result-predictor/"


def _start(p: dict) -> datetime:
    return datetime.fromisoformat(p["start_utc"].replace("Z", "+00:00"))


def _key(comp: str, p: dict) -> str:
    return f"{comp}:{p['id']}"


def read_data(web: Path = WEB) -> dict[str, dict]:
    out = {}
    for comp in COMPETITIONS:
        path = web / f"{comp}.json"
        if path.exists():
            out[comp] = json.loads(path.read_text())
    return out


def read_alerted(path: Path = ALERTS) -> dict:
    """key → {"start": start_utc, "xi": {"home": [...], "away": [...]}}. Old entries are just the start (a string)."""
    return json.loads(path.read_text()) if path.exists() else {}


def _alert_start(v) -> str:
    return v if isinstance(v, str) else v["start"]


def pending(data: dict[str, dict], alerted, now: datetime, before: timedelta = BEFORE) -> list[tuple[str, dict]]:
    """Matches starting in (now, now + before] that haven't been alerted, or were alerted but can still have their
    confirmed XI corrected (until kick-off). Old-format entries (no XI saved) are done."""
    return [(comp, p) for comp, d in data.items() for p in d.get("matches", [])
            if now < _start(p) <= now + before and not isinstance(alerted.get(_key(comp, p)), str)]


def _xi(p: dict) -> dict[str, list[str]]:
    lineup = p.get("lineup") or {}
    return {side: list((lineup.get(side) or {}).get("starters") or []) for side in ("home", "away")}


def _missing(lineup: dict, side: str) -> list[str]:
    a = (lineup.get(side) or {}).get("missing") or {}
    return list(a.get("attack", [])) + list(a.get("defence", []))


def alert_text(comp: str, new: dict, previous: dict | None) -> str:
    time = _start(new).astimezone(MADRID).strftime("%H:%M")
    best = new["best"]["score"]
    before = (previous or {}).get("best", {}).get("score")
    change = "unchanged" if before in (None, best) else f"was {before}"
    p = new["prob"]
    lines = [f"⚽ XI confirmed · {COMPETITIONS[comp]} {time}",
             f"{new['home']} – {new['away']}",
             f"Pick {best} ({change}) · {p['1']:.0%} / {p['X']:.0%} / {p['2']:.0%}"]
    lineup = new.get("lineup") or {}
    for side, team in (("home", new["home"]), ("away", new["away"])):
        out = _missing(lineup, side)
        if out:
            lines.append(f"Usual starters missing for {team}: {', '.join(out)}")
    return "\n".join(lines)


def correction_text(comp: str, new: dict, sent: dict[str, list[str]]) -> str:
    """The confirmed XI changed after the alert: who comes in and who goes out, and the pick now."""
    time = _start(new).astimezone(MADRID).strftime("%H:%M")
    p = new["prob"]
    lines = [f"⚠️ XI corrected · {COMPETITIONS[comp]} {time}", f"{new['home']} – {new['away']}"]
    now = _xi(new)
    for side, team in (("home", new["home"]), ("away", new["away"])):
        before = sent.get(side) or []
        ins = [n for n in now[side] if n not in before]
        outs = [n for n in before if n not in now[side]]
        if ins or outs:
            lines.append(f"{team}: in {', '.join(ins) or '—'} · out {', '.join(outs) or '—'}")
    lines.append(f"Pick {new['best']['score']} · {p['1']:.0%} / {p['X']:.0%} / {p['2']:.0%}")
    return "\n".join(lines)


def send_telegram(token: str, chat: str, text: str, client=None) -> None:
    """Sends the message. Errors never carry the URL (it contains the token)."""
    import httpx
    client = client or httpx.Client(timeout=20)
    try:
        r = client.post(f"https://api.telegram.org/bot{token}/sendMessage",
                        json={"chat_id": chat, "text": text, "disable_web_page_preview": True})
    except httpx.HTTPError as e:
        raise RuntimeError(f"Telegram: network failure ({type(e).__name__})") from None
    if r.status_code != 200:
        raise RuntimeError(f"Telegram: HTTP error {r.status_code}")


def _write(alerted: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(dict(sorted(alerted.items())), indent=1))
    os.replace(tmp, path)


def alert(predict, now: datetime, token: str | None, chat: str | None,
          web: Path = WEB, alerts_path: Path = ALERTS) -> int:
    """If there are pending matches: recompute (`predict`) and alert about those whose XI is already confirmed."""
    alerted = read_alerted(alerts_path)
    before = read_data(web)
    pend = pending(before, alerted, now)
    if not pend:
        print("Alerts: no pending match in the next hour")
        return 0
    failure = predict()
    after = read_data(web)
    messages, keys = [], []
    for comp, previous in pend:
        new = next((p for p in after.get(comp, {}).get("matches", []) if p["id"] == previous["id"]), None)
        if not new or (new.get("lineup") or {}).get("status") != "confirmed":
            continue
        xi, sent = _xi(new), alerted.get(_key(comp, new))
        if sent is None:
            messages.append(alert_text(comp, new, previous))
        elif xi != sent["xi"]:
            messages.append(correction_text(comp, new, sent["xi"]))
        else:
            continue
        keys.append((_key(comp, new), {"start": new["start_utc"], "xi": xi}))
    print(f"Alerts: {len(pend)} pending, {len(messages)} new or corrected confirmed XI")
    if not messages:
        return 1 if failure else 0
    if not (token and chat):
        print("Alerts: TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID missing; nothing is marked as alerted")
        print("\n\n".join(messages))
        return 1
    send_telegram(token, chat, "\n\n".join(messages) + f"\n\n{WEB_URL}")
    limit = now - timedelta(days=3)  # don't pile up old matches
    alerted = {k: v for k, v in alerted.items()
               if datetime.fromisoformat(_alert_start(v).replace("Z", "+00:00")) > limit}
    alerted.update(keys)
    _write(alerted, alerts_path)
    return 1 if failure else 0


def main() -> int:
    any_pending = bool(pending(read_data(), read_alerted(), datetime.now(timezone.utc)))
    print(f"pending={'true' if any_pending else 'false'}")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a") as f:
            f.write(f"pending={'true' if any_pending else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
