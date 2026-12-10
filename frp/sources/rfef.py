"""Primera RFEF group 1 (TheSportsDB, public test key): for CP Cacereño's 1X2 in the bar pool.

The free plan cuts almost everything, but `eventsround` returns the full matchday. Limit ~30 requests/minute:
we wait `pause` seconds between requests. Times (`strTimestamp`) are in UTC.
"""
import json
import math
import os
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import httpx
import pandas as pd

URL = "https://www.thesportsdb.com/api/v1/json/123/eventsround.php"
LEAGUE = 5086
COMPETITION = "RFEF1"
REFRESH_DAYS = 10
LOOKAHEAD_DAYS = 14  # future matchdays: only those in the next 2 weeks are refreshed
EMPTY_RETRY_DAYS = 7  # an empty matchday (fixtures not published yet) is requested again after a week
_FIELDS = ["idEvent", "strTimestamp", "strHomeTeam", "strAwayTeam", "intHomeScore", "intAwayScore", "intRound",
           "strStatus"]


@dataclass(frozen=True)
class RfefMatch:
    id: str
    start_utc: datetime
    home: str
    away: str
    home_goals: int | None
    away_goals: int | None
    matchday: int | None

    @property
    def finished(self) -> bool:
        return self.home_goals is not None and self.away_goals is not None


def _int(v) -> int | None:
    return None if v in (None, "") else int(v)


def _start(e: dict) -> datetime:
    return datetime.fromisoformat(e["strTimestamp"]).replace(tzinfo=timezone.utc)


def _must_request(events: list | None, today: date, queried: str | None = None) -> bool:
    if events is None:
        return True  # matchday never requested
    if not events:  # empty: the fixtures may not be published yet
        return queried is None or (today - date.fromisoformat(queried)).days >= EMPTY_RETRY_DAYS
    for e in events:
        day = _start(e).date()
        if today - timedelta(days=REFRESH_DAYS) <= day <= today + timedelta(days=LOOKAHEAD_DAYS):
            return True  # recent (may be corrected) or upcoming (kick-off times)
        if _int(e.get("intHomeScore")) is None and day < today:
            return True  # already played and still without a result
    return False


def _request(client: httpx.Client, params: dict, wait_429: float, attempts: int = 4) -> httpx.Response:
    for k in range(attempts):
        resp = client.get(URL, params=params)
        if resp.status_code != 429:
            return resp
        if k < attempts - 1:
            time.sleep(wait_429 * (k + 1))  # rate limit: wait and retry
    return resp


def download_rfef(season: str, folder: Path, client: httpx.Client, rounds=range(1, 61), pause: float = 2.5,
                  today: date | None = None, wait_429: float = 30.0) -> Path:
    today = today or datetime.now(timezone.utc).date()
    path = Path(folder) / f"{season}.json"
    data = json.loads(path.read_text()) if path.exists() else {"rounds": {}}
    data.setdefault("queried", {})
    requested = 0
    try:
        for r in rounds:
            if not _must_request(data["rounds"].get(str(r)), today, data["queried"].get(str(r))):
                continue
            if requested:
                time.sleep(pause)
            resp = _request(client, {"id": LEAGUE, "r": r, "s": season}, wait_429)
            requested += 1
            if resp.status_code != 200:
                raise RuntimeError(f"TheSportsDB matchday {r}: HTTP {resp.status_code}")
            events = resp.json().get("events") or []
            data["rounds"][str(r)] = [{k: e.get(k) for k in _FIELDS} for e in events]
            data["queried"][str(r)] = today.isoformat()
    finally:  # what was already downloaded is saved even if interrupted halfway
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
        os.replace(tmp, path)
    return path


def load_rfef(folder: Path) -> list[RfefMatch]:
    matches: dict[str, RfefMatch] = {}
    for path in sorted(Path(folder).glob("*.json")):
        for r, events in json.loads(path.read_text())["rounds"].items():
            for e in events:
                if not e.get("strTimestamp"):
                    continue  # no date: cannot be placed in a weekend
                matches[e["idEvent"]] = RfefMatch(
                    id=str(e["idEvent"]), start_utc=_start(e), home=e["strHomeTeam"].strip(),
                    away=e["strAwayTeam"].strip(), home_goals=_int(e.get("intHomeScore")),
                    away_goals=_int(e.get("intAwayScore")), matchday=_int(e.get("intRound")))
    return sorted(matches.values(), key=lambda p: (p.start_utc, p.id))


def to_dataframe(matches: list[RfefMatch]) -> pd.DataFrame:
    rows = [{"date": p.start_utc.date(), "home": p.home, "away": p.away,
             "home_goals": p.home_goals, "away_goals": p.away_goals,
             "odds_1": math.nan, "odds_x": math.nan, "odds_2": math.nan,
             "competition": COMPETITION, "neutral": False} for p in matches if p.finished]
    return pd.DataFrame(rows)
