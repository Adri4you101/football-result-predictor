"""Did either team play (or is it about to play) a European match in the 7 days before a match?

Context for Adrián on the website (Champions League, Europa League, Conference League, from ESPN's scoreboard). It
does NOT change the prediction: on 13,563 matches the odds already price the fatigue (docs/research/TENDENCIES.md).
"""
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from frp.prediction import write_json_atomic
from frp.sources.espn import EspnMatch, fetch_day, parse_scoreboard, team_name

EUROPE = {"Champions League": "uefa.champions", "Europa League": "uefa.europa",
          "Conference League": "uefa.europa.conf"}
WINDOW = timedelta(days=7)
GAP = timedelta(hours=6)  # a European match must start at least this long before (the match itself never counts)


def _start(p: dict) -> datetime:
    return datetime.fromisoformat(p["start_utc"].replace("Z", "+00:00"))


def entry(team: str, m: EspnMatch, kickoff: datetime) -> dict:
    home = m.home == team
    out = {"competition": m.competition, "start_utc": m.start_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "opponent": m.away if home else m.home, "venue": "home" if home else "away",
           "days_before": (kickoff.date() - m.start_utc.date()).days, "score": None, "result": None}
    if m.finished and m.home_goals is not None:
        gf, ga = (m.home_goals, m.away_goals) if home else (m.away_goals, m.home_goals)
        out["score"] = f"{gf}-{ga}"
        out["result"] = "W" if gf > ga else "D" if gf == ga else "L"
        if m.status == "PEN" and m.home_penalties is not None:  # level after extra time: who went through
            mine, theirs = (m.home_penalties, m.away_penalties) if home else (m.away_penalties, m.home_penalties)
            out["result"] = "W" if mine > theirs else "L"
            out["score"] += f" ({mine}-{theirs} pens)"
    return out


def annotate(data: dict, euro: list[EspnMatch]) -> dict:
    """Adds `europe` = {"home": ..., "away": ...} (the latest European match of each team in the window, or None)."""
    for p in data.get("matches", []):
        kickoff = _start(p)
        sides = {}
        for side in ("home", "away"):
            team = team_name(p[side])  # same canonical names as ESPN's matches
            near = [m for m in euro if team in (m.home, m.away) and kickoff - WINDOW <= m.start_utc <= kickoff - GAP]
            sides[side] = entry(team, max(near, key=lambda m: m.start_utc), kickoff) if near else None
        p["europe"] = sides
    return data


def european_matches(first: date, last: date, fetch) -> list[EspnMatch]:
    """Every European match from `first` to `last`. `fetch(league, day)` returns ESPN's scoreboard JSON."""
    out, d = [], first
    while d <= last:
        for name, league in EUROPE.items():
            out += parse_scoreboard(fetch(league, d), name)
        d += timedelta(days=1)
    return out


def update(paths: list[Path], now: datetime | None = None, fetch=None) -> int:
    """Annotates the website JSONs in place. Returns how many matches have a European match nearby."""
    import httpx
    now = now or datetime.now(timezone.utc)
    files = {p: json.loads(p.read_text()) for p in paths if p.exists()}
    kickoffs = [_start(m) for d in files.values() for m in d.get("matches", [])]
    if not kickoffs:
        return 0
    first = max(min(kickoffs) - WINDOW, now - timedelta(days=8)).date() - timedelta(days=1)
    last = min(max(kickoffs), now + timedelta(days=21)).date()
    if fetch is None:
        client = httpx.Client(timeout=20)
        fetch = lambda league, day: fetch_day(league, day, client)  # noqa: E731
    euro = european_matches(first, last, fetch)
    n = 0
    for path, data in files.items():
        annotate(data, euro)
        n += sum(bool(p["europe"]["home"] or p["europe"]["away"]) for p in data.get("matches", []))
        write_json_atomic(data, path)
    return n
