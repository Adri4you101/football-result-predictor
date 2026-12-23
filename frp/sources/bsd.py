"""BSD / Bzzoiro (sports.bzzoiro.com, API v2): predicted and confirmed lineups, absences and odds.

Licence: storing for internal use and showing in our app is allowed; redistributing the raw data is not.
Free plan: 7,500 requests/day. The key goes in BZZOIRO_API_KEY (.env / Actions secret), never in the repo.
"""
import difflib
import json
import os
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

import httpx

from frp.teams import UnknownTeam, normalize

BASE = "https://sports.bzzoiro.com/api/v2/"
LEAGUES = {"LaLiga": 3, "Champions": 7, "Copa": 41}
TIME_MARGIN = timedelta(hours=3)
SIMILARITY_THRESHOLD = 0.55
_NOISE = {"fc", "cf", "sc", "ac", "ssc", "losc", "rc", "sk", "club", "kv", "fk", "afc", "as", "cd", "ud", "sd", "rcd",
          "1", "de", "the"}


def _key(name: str) -> str:
    try:
        name = normalize(name)  # Spanish teams, through the alias table
    except UnknownTeam:
        pass
    no_accents = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    no_accents = no_accents.replace("munchen", "munich").replace("praha", "prague").replace(".", " ")
    return " ".join(t for t in no_accents.replace("-", " ").split() if t not in _NOISE)


def similarity(a: str, b: str) -> float:
    ka, kb = _key(a), _key(b)
    if ka == kb:
        return 1.0
    if ka and kb and (ka in kb or kb in ka):
        return 0.9
    return difflib.SequenceMatcher(None, ka, kb).ratio()


def _start(e: dict) -> datetime:
    return datetime.fromisoformat(e["event_date"].replace("Z", "+00:00"))


def pair(matches: list[tuple[str, str, datetime]], events: list[dict]) -> dict[tuple[str, str], dict]:
    """Pairs each (home, away, start_utc) with the BSD event that starts at the same time (±3 h) and whose names
    are most similar. That way no BSD ↔ our-names table is needed."""
    out = {}
    for home, away, start in matches:
        best, score = None, 0.0
        for e in events:
            if abs(_start(e) - start) > TIME_MARGIN:
                continue
            s = min(similarity(home, e["home_team"]), similarity(away, e["away_team"]))
            if s > score:
                best, score = e, s
        if best is not None and score >= SIMILARITY_THRESHOLD:
            out[(home, away)] = best
    return out


class BsdClient:
    def __init__(self, token: str, client: httpx.Client | None = None):
        self._c = client or httpx.Client(base_url=BASE, timeout=30)
        self._h = {"Authorization": f"Token {token}"}

    def close(self) -> None:
        self._c.close()

    def _get(self, path: str, params: dict | None = None) -> dict:
        try:
            r = self._c.get(path if path.startswith("http") else BASE + path, params=params, headers=self._h)
        except httpx.HTTPError as e:  # no URL or headers (they carry the key)
            raise RuntimeError(f"BSD: network error ({type(e).__name__})") from None
        if r.status_code != 200:
            raise RuntimeError(f"BSD {path.split('?')[0]}: HTTP {r.status_code}")
        return r.json()

    def events(self, competition: str, start, end, status: str | None = None) -> list[dict]:
        params = {"league_id": LEAGUES[competition], "date_from": start.isoformat(), "date_to": end.isoformat()}
        if status:
            params["status"] = status
        out, path = [], "events/"
        while path:
            d = self._get(path, params)
            out += d.get("results", [])
            path, params = d.get("next"), None
            if path and not path.startswith(BASE):  # the key only travels to BSD
                raise RuntimeError("BSD: pagination outside BSD; stopping")
        return out

    def odds(self, event_id: int) -> dict:
        return self._get(f"events/{event_id}/odds/").get("odds") or {}

    def match_xg(self, event_id: int, cache: Path | None = None) -> dict:
        """Trimmed per-match stats of a finished match: xG, whether BSD estimated it, shots and shots on target.
        Cached (only for internal use: the licence doesn't allow publishing it)."""
        path = Path(cache) / f"{event_id}.json" if cache else None
        if path and path.exists():
            return _normalise_xg(json.loads(path.read_text()))
        d = self._get(f"events/{event_id}/stats/")
        st = d.get("stats") or {}
        side = lambda k: [(st.get(s) or {}).get(k) for s in ("home", "away")]  # noqa: E731
        out = {"xg": side("xg"), "estimated": d.get("xg_estimated"), "shots": side("total_shots"),
               "on_target": side("shots_on_target")}
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(out))
            os.replace(tmp, path)
        return _normalise_xg(out)

    def lineup(self, event_id: int, cache: Path | None = None) -> dict:
        """Lineup (predicted or confirmed) and absences. Confirmed ones of finished matches are cached."""
        path = Path(cache) / f"{event_id}.json" if cache else None
        if path and path.exists():
            return json.loads(path.read_text())
        d = self._get(f"events/{event_id}/lineups/")
        if path and d.get("lineup_status") == "confirmed":
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
            os.replace(tmp, path)
        return d


def _xg_number(v):
    """BSD's xG per side: {"actual": …, "estimated": …} (real xG, or BSD's estimate when there's none) or a number.
    Returns (value, estimated?)."""
    if isinstance(v, dict):
        if isinstance(v.get("actual"), (int, float)):
            return float(v["actual"]), False
        if isinstance(v.get("estimated"), (int, float)):
            return float(v["estimated"]), True
        return None, None
    return (float(v), None) if isinstance(v, (int, float)) else (None, None)


def _normalise_xg(s: dict) -> dict:
    (h, eh), (a, ea) = (_xg_number(v) for v in (s.get("xg") or [None, None]))
    estimated = s.get("estimated") if eh is None and ea is None else bool(eh or ea)
    return dict(s, xg=[h, a], estimated=estimated)


def _event_odds(client, event_id: int):
    o = client.odds(event_id) or {}
    one_x_two = tuple(o.get(k) for k in ("home_win", "draw", "away_win"))
    goals = tuple(o.get(k) for k in ("over_25_goals", "under_25_goals"))
    btts = tuple(o.get(k) for k in ("btts_yes", "btts_no"))
    valid = lambda t: all(isinstance(x, (int, float)) and x > 1.0 for x in t)  # noqa: E731
    if valid(goals) and valid(btts):
        goals = goals + btts  # (over, under, both score yes, no)
    return (tuple(float(x) for x in one_x_two) if valid(one_x_two) else None,
            tuple(float(x) for x in goals) if valid(goals) else None)


def bsd_context(client, competition: str, matches: list[tuple[str, str, datetime]], regs: list[dict],
                now: datetime | None = None) -> dict[tuple[str, str], dict]:
    """For each of our matches paired in BSD: summarised lineup (predicted/confirmed, missing starters, absences)
    and fresh odds (1X2 and over/under 2.5). Unpaired matches are left out."""
    from frp.lineups import lineup_summary
    if not matches:
        return {}
    starts = [p[2] for p in matches]
    events = client.events(competition, min(starts).date() - timedelta(days=1), max(starts).date() + timedelta(days=1))
    out = {}
    for (home, away), e in pair(matches, events).items():
        try:  # each match on its own: a 429 or a 404 doesn't leave the others without data
            odds, goals = _event_odds(client, e["id"])
        except Exception as err:
            print(f"BSD {home}-{away}: no odds ({type(err).__name__})")
            odds = goals = None
        try:
            lineup = lineup_summary(client.lineup(e["id"]), regs, before=_start(e))
        except Exception as err:
            print(f"BSD {home}-{away}: no lineup ({type(err).__name__})")
            lineup = None
        out[(home, away)] = {"lineup": lineup, "odds": odds, "goal_odds": goals}
    return out
