"""football-data.org fixtures and odds for upcoming matches (co.uk fixtures.csv)."""
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import zlib
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

from frp.sources.couk import download, extract_goal_odds, extract_odds, read_couk_csv
from frp.teams import normalize

MATCHES_URL = "https://api.football-data.org/v4/competitions/{comp}/matches"
FIXTURES_URL = "https://www.football-data.co.uk/fixtures.csv"
PENDING_STATUSES = {"SCHEDULED", "TIMED"}


@dataclass(frozen=True)
class Match:
    id: int
    start_utc: datetime
    home: str
    away: str
    matchday: int | None


def upcoming_matches(token: str, days: int = 10, client: httpx.Client | None = None,
                     competition: str = "PD", today: date | None = None) -> list[Match]:
    today = today or datetime.now(timezone.utc).date()
    params = {"dateFrom": today.isoformat(), "dateTo": (today + timedelta(days=days)).isoformat()}
    own = client is None
    c = client or httpx.Client(timeout=30)
    try:
        r = c.get(MATCHES_URL.format(comp=competition), params=params, headers={"X-Auth-Token": token})
    except httpx.HTTPError as e:  # no URL or headers in the message
        raise RuntimeError(f"football-data.org: network error ({type(e).__name__})") from None
    finally:
        if own:
            c.close()
    if r.status_code != 200:
        raise RuntimeError(f"football-data.org: HTTP {r.status_code}")
    matches = []
    for m in r.json()["matches"]:
        if m["status"] not in PENDING_STATUSES:
            continue
        matches.append(Match(
            id=int(m["id"]),
            start_utc=datetime.fromisoformat(m["utcDate"].replace("Z", "+00:00")),
            home=normalize(m["homeTeam"]["name"]),
            away=normalize(m["awayTeam"]["name"]),
            matchday=m.get("matchday"),
        ))
    return sorted(matches, key=lambda p: (p.start_utc, p.id))


def download_fixtures(dest: Path = Path("data/raw/fixtures.csv")) -> Path:
    return download(FIXTURES_URL, dest)


def upcoming_odds(fixtures_csv_path: Path, league: str = "SP1") -> dict[tuple[str, str], tuple[float, float, float]]:
    df = read_couk_csv(Path(fixtures_csv_path).read_bytes())
    df = df[df["Div"] == league]
    odds = extract_odds(df)
    out = {}
    for idx, row in df.iterrows():
        c = odds.loc[idx]
        if c.isna().any() or (c <= 1.0).any():  # odds ≤ 1 are impossible: ignored (same as the website)
            continue
        out[(normalize(row["HomeTeam"]), normalize(row["AwayTeam"]))] = tuple(float(x) for x in c)
    return out


def matches_from_fixtures(fixtures_csv_path: Path, league: str = "SP1") -> list[Match]:
    """Fallback fixture list (no key): co.uk fixtures.csv, with UK times."""
    df = read_couk_csv(Path(fixtures_csv_path).read_bytes())
    df = df[df["Div"] == league]
    london = ZoneInfo("Europe/London")
    matches = []
    for f in df.itertuples():
        try:
            local_dt = datetime.strptime(f"{f.Date} {f.Time}", "%d/%m/%Y %H:%M").replace(tzinfo=london)
        except (TypeError, ValueError):
            print(f"Warning: {f.HomeTeam}-{f.AwayTeam} has no valid date/time in fixtures.csv; skipped")
            continue
        home, away = normalize(f.HomeTeam), normalize(f.AwayTeam)
        key = f"{f.Date}|{home}|{away}".encode()
        matches.append(Match(zlib.crc32(key), local_dt.astimezone(timezone.utc), home, away, None))
    return sorted(matches, key=lambda p: (p.start_utc, p.id))


def upcoming_goal_odds(fixtures_csv_path: Path, league: str = "SP1") -> dict[tuple[str, str], tuple[float, float]]:
    """(over 2.5 odds, under 2.5 odds) of the upcoming matches."""
    df = read_couk_csv(Path(fixtures_csv_path).read_bytes())
    df = df[df["Div"] == league]
    odds = extract_goal_odds(df)
    return {(normalize(f["HomeTeam"]), normalize(f["AwayTeam"])): tuple(float(x) for x in odds.loc[idx])
            for idx, f in df.iterrows() if not odds.loc[idx].isna().any()}
