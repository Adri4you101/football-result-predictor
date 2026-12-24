"""Team crests for the website: ESPN's free logos, saved next to the data (`site/data/crests/`).

The page then only loads its own files (CSP `img-src 'self'`) and never calls ESPN from the visitor's browser. Only
the teams that appear on the website (each match's two teams and their streaks' opponents) are downloaded, once;
`site/data/crests.json` maps our team name to its file. A team ESPN doesn't list keeps no crest.
"""
import json
from pathlib import Path
from urllib.parse import urlparse

import httpx

from frp.prediction import write_json_atomic
from frp.sources.espn import team_name
from frp.teams import SEGUNDA_TO_ESPN
from frp.teams_europe import ESPN_TO_COUK

TEAMS_URL = "https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/teams"
IMAGE_URL = "https://a.espncdn.com/combiner/i?img={path}&h=64&w=64"  # 64 px: sharp at 20-24 px on a phone
# Spanish leagues first: a name two teams could go by goes to the first one
LEAGUES = ("esp.1", "esp.2", "eng.1", "eng.2", "ger.1", "ita.1", "fra.1", "ned.1", "por.1", "bel.1", "tur.1",
           "sco.1", "gre.1", "uefa.champions", "uefa.europa", "uefa.europa.conf")
# co.uk names that are neither ESPN's long nor short name
EXTRA = {"Nottingham Forest": "Nott'm Forest", "Wolverhampton Wanderers": "Wolves", "West Ham United": "West Ham"}
ESPN_TO_SEGUNDA = {espn: couk for couk, espn in SEGUNDA_TO_ESPN.items()}
MAX_BYTES = 200_000


def names_on_site(paths) -> set[str]:
    names = set()
    for path in paths:
        try:
            data = json.loads(Path(path).read_text())
        except (OSError, ValueError):
            continue
        for p in data.get("matches", []) + [m for r in data.get("rounds", []) for m in r.get("matches", [])]:
            names |= {p.get("home"), p.get("away")}
            for side in ("home", "away"):
                for s in ((p.get("profile") or {}).get(side) or {}).get("streaks") or []:
                    names |= {g.get("opponent") for g in s.get("games") or []}
    return {n for n in names if n}


def candidates(team: dict) -> set[str]:
    """Every name of ours an ESPN team may go by."""
    out = set()
    for espn in {team.get("displayName"), team.get("shortDisplayName")} - {None}:
        out |= {espn, team_name(espn)}
        for table in (ESPN_TO_COUK, ESPN_TO_SEGUNDA, EXTRA):
            if espn in table:
                out.add(table[espn])
    return out


def _logo_path(team: dict) -> str | None:
    for logo in team.get("logos") or []:
        url = urlparse(logo.get("href") or "")
        if url.netloc.endswith("espncdn.com") and url.path.endswith(".png") and "dark" not in url.path:
            return url.path
    return None


def _fetch(league: str) -> dict:
    r = httpx.get(TEAMS_URL.format(league=league), timeout=20)
    r.raise_for_status()
    return r.json()


def _download(url: str) -> bytes:
    r = httpx.get(url, timeout=20)
    r.raise_for_status()
    return r.content


def update(paths, folder: Path, fetch=None, download=None) -> tuple[int, list[str]]:
    """Downloads the missing crests; returns (teams with a crest, sorted names still without one)."""
    fetch, download = fetch or _fetch, download or _download
    folder = Path(folder)
    index_path = folder.parent / "crests.json"
    try:
        index = json.loads(index_path.read_text())
    except (OSError, ValueError):
        index = {}
    index = {k: v for k, v in index.items() if (folder / Path(v).name).exists()}
    wanted = names_on_site(paths)
    todo = wanted - set(index)
    if todo:
        found: dict[str, tuple[str, str]] = {}
        for league in LEAGUES:
            try:
                teams = fetch(league)["sports"][0]["leagues"][0]["teams"]
            except Exception as e:  # one league down doesn't stop the rest
                print(f"Crests: {league} skipped ({type(e).__name__})")
                continue
            for t in teams:
                team = t.get("team") or {}
                path, tid = _logo_path(team), str(team.get("id", ""))
                if path and tid.isdigit():
                    for name in candidates(team) & todo:
                        found.setdefault(name, (tid, path))
        folder.mkdir(parents=True, exist_ok=True)
        for name, (tid, path) in sorted(found.items()):
            file = folder / f"{tid}.png"
            if not file.exists():
                try:
                    png = download(IMAGE_URL.format(path=path))
                except Exception as e:
                    print(f"Crests: {name} not downloaded ({type(e).__name__})")
                    continue
                if not png.startswith(b"\x89PNG\r\n\x1a\n") or len(png) > MAX_BYTES:
                    print(f"Crests: {name} skipped (not a PNG)")
                    continue
                file.write_bytes(png)
            index[name] = f"data/{folder.name}/{tid}.png"
        write_json_atomic(dict(sorted(index.items())), index_path)
    missing = sorted(wanted - set(index))
    return len(wanted & set(index)), missing
