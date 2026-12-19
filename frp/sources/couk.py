"""football-data.co.uk history: results and odds."""
import io
import os
from datetime import date, datetime
from pathlib import Path

import httpx
import pandas as pd

from frp.teams import normalize

URL = "https://www.football-data.co.uk/mmz4281/{season}/{league}.csv"
SEASONS = ["2324", "2425", "2526", "2627"]
COLUMNS = ["date", "home", "away", "home_goals", "away_goals", "odds_1", "odds_x", "odds_2",
           "odds_over25", "odds_under25"]
# Only pre-match odds that also exist in production (fixtures.csv has Avg and B365; never Pinnacle closing odds)
_ODDS_PREFERENCE = ["Avg", "B365"]


def read_couk_csv(content: bytes) -> pd.DataFrame:
    """co.uk CSVs start with a UTF-8 BOM and the rest is latin-1."""
    if content.startswith(b"\xef\xbb\xbf"):
        content = content[3:]
    return pd.read_csv(io.StringIO(content.decode("latin-1")))


def _played(df) -> int:
    return int(df[["HomeTeam", "AwayTeam", "FTHG", "FTAG"]].notna().all(axis=1).sum()) if "FTHG" in df else 0


def download(url: str, dest: Path, client: httpx.Client | None = None) -> Path:
    """Downloads a co.uk CSV; only replaces the file if what was received is a CSV with matches."""
    r = client.get(url) if client else httpx.get(url, timeout=30, follow_redirects=True)
    r.raise_for_status()
    try:
        df = read_couk_csv(r.content)
    except Exception as e:
        raise ValueError(f"{url}: not a valid CSV ({type(e).__name__})") from None
    if not {"HomeTeam", "AwayTeam"} <= set(df.columns):
        raise ValueError(f"{url}: CSV without match columns")
    dest = Path(dest)
    if dest.exists():  # a season only grows: fewer played matches than the saved copy means a truncated download
        try:
            before = _played(read_couk_csv(dest.read_bytes()))
        except Exception:
            before = 0  # an unreadable saved copy: replace it
        if _played(df) < before:
            raise ValueError(f"{url}: {_played(df)} matches, fewer than the {before} saved (truncated?)")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp")
    tmp.write_bytes(r.content)
    os.replace(tmp, dest)
    return dest


def download_seasons(seasons: list[str] = SEASONS, dest: Path = Path("data/raw"),
                     league: str = "SP1", client: httpx.Client | None = None) -> list[Path]:
    """The current and previous seasons are always downloaded (right after a season change the previous one may
    still be missing its last matchdays); the others only if missing."""
    paths = []
    for s in seasons:
        path = Path(dest) / f"{league}_{s}.csv"
        if s in seasons[-2:] or not path.exists():
            try:
                download(URL.format(season=s, league=league), path, client=client)
            except Exception as e:
                if s == seasons[-1]:
                    raise  # the current season is essential
                print(f"Warning: could not refresh {league} {s} ({type(e).__name__}); using the saved copy")
        paths.append(path)
    return paths


def _date(text: str) -> date:
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(text.strip(), fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognised date: {text!r}")


def extract_odds(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index, columns=["odds_1", "odds_x", "odds_2"], dtype=float)
    for pref in _ODDS_PREFERENCE:
        cols = [f"{pref}H", f"{pref}D", f"{pref}A"]
        if not all(c in df.columns for c in cols):
            continue
        block = df[cols].apply(pd.to_numeric, errors="coerce")
        missing = out.isna().any(axis=1) & block.notna().all(axis=1)
        out.loc[missing] = block.loc[missing].to_numpy()
    return out


def extract_goal_odds(df: pd.DataFrame) -> pd.DataFrame:
    """Over/under 2.5 goals odds (pre-match average; Bet365 if missing)."""
    out = pd.DataFrame(index=df.index, columns=["odds_over25", "odds_under25"], dtype=float)
    for pref in ("Avg", "B365"):
        cols = [f"{pref}>2.5", f"{pref}<2.5"]
        if not all(c in df.columns for c in cols):
            continue
        block = df[cols].apply(pd.to_numeric, errors="coerce")
        missing = out.isna().any(axis=1) & block.notna().all(axis=1)
        out.loc[missing] = block.loc[missing].to_numpy()
    return out


def load_matches(paths: list[Path], normalizer=normalize) -> pd.DataFrame:
    parts = []
    for path in paths:
        df = read_couk_csv(Path(path).read_bytes())
        df = df.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
        if df.empty:
            continue
        p = pd.DataFrame({
            "date": df["Date"].map(_date),
            "home": df["HomeTeam"].map(normalizer),
            "away": df["AwayTeam"].map(normalizer),
            "home_goals": df["FTHG"].astype(int),
            "away_goals": df["FTAG"].astype(int),
        })
        parts.append(pd.concat([p, extract_odds(df), extract_goal_odds(df)], axis=1))
    if not parts:
        return pd.DataFrame(columns=COLUMNS)
    return pd.concat(parts, ignore_index=True)[COLUMNS].sort_values("date", kind="stable").reset_index(drop=True)
