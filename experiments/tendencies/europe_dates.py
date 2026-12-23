"""Dates of every European club match (Champions League, Europa League, Conference League) since August 2023,
from ESPN's unofficial scoreboard (one request per day; only Tuesday-Thursday, when they're played).
Cache: data/raw/espn/europe_dates/{league}/{YYYYMMDD}.json (gitignored), list of [home, away] ESPN names.

Usage (from the repo root): PYTHONPATH=. .venv/bin/python experiments/tendencies/europe_dates.py
"""
import json
import time
from datetime import date, timedelta
from pathlib import Path

import httpx

URL = "https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard"
LEAGUES = ("uefa.champions", "uefa.europa", "uefa.europa.conf")
CACHE = Path("data/raw/espn/europe_dates")
START = date(2023, 8, 1)


def days(end: date):
    d = START
    while d <= end:
        if d.weekday() in (1, 2, 3) and d.month not in (6, 7):
            yield d
        d += timedelta(days=1)


def download(end: date | None = None) -> None:
    end = end or date.today() - timedelta(days=1)
    with httpx.Client(timeout=20, headers={"User-Agent": "Mozilla/5.0"}) as client:
        for league in LEAGUES:
            folder = CACHE / league
            folder.mkdir(parents=True, exist_ok=True)
            n = 0
            for d in days(end):
                f = folder / f"{d:%Y%m%d}.json"
                if f.exists():
                    continue
                r = client.get(URL.format(league=league), params={"dates": f"{d:%Y%m%d}"})
                r.raise_for_status()
                games = []
                for e in r.json().get("events", []):
                    teams = {c["homeAway"]: c["team"]["displayName"] for c in e["competitions"][0]["competitors"]}
                    if e["status"]["type"].get("completed"):
                        games.append([teams.get("home"), teams.get("away")])
                f.write_text(json.dumps(games))
                n += 1
                time.sleep(0.15)
            print(league, "new days:", n, flush=True)


def load() -> list[tuple[date, str]]:
    """(day, ESPN team name) for every team that played a European match that day."""
    out = []
    for league in LEAGUES:
        for f in sorted((CACHE / league).glob("*.json")):
            d = date(int(f.stem[:4]), int(f.stem[4:6]), int(f.stem[6:]))
            for home, away in json.loads(f.read_text()):
                out += [(d, home), (d, away)]
    return out


if __name__ == "__main__":
    download()
    print(len(load()), "team-days")
