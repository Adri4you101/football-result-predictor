"""Other leagues from football-data.co.uk: foreign ones, to rate Champions League opponents better, and the
Segunda División (SP2), to rate Copa opponents better."""
from pathlib import Path

import pandas as pd

from frp.sources.couk import URL, download, load_matches
from frp.teams import segunda_name
from frp.teams_europe import european_name

EUROPEAN_LEAGUES = ["E0", "D1", "I1", "F1", "N1", "P1", "B1", "T1", "SC0", "G1", "SP2"]
EUROPEAN_SEASONS = ["2324", "2425", "2526", "2627"]


def download_europe(dest: Path = Path("data/raw/europe"), seasons=EUROPEAN_SEASONS, leagues=EUROPEAN_LEAGUES,
                    client=None) -> list[str]:
    """The current and previous seasons are always downloaded again; finished ones only if missing.
    Each league is independent: returns the list of those that failed (their previous file is kept)."""
    failures = []
    for league in leagues:
        for s in seasons:
            path = Path(dest) / f"{league}_{s}.csv"
            if s in seasons[-2:] or not path.exists():  # current and previous always (season change)
                try:
                    download(URL.format(season=s, league=league), path, client=client)
                except Exception as e:
                    failures.append(f"{league}_{s}")
                    print(f"League {league} {s}: ERROR {type(e).__name__}: {e}")
    return failures


def load_europe(paths: list[Path]) -> pd.DataFrame:
    parts = []
    for path in paths:
        try:
            league = Path(path).stem.split("_")[0]
            df = load_matches([path], normalizer=segunda_name if league == "SP2" else european_name)
        except Exception as e:  # a broken file must not take down Champions and Copa
            print(f"Warning: ignoring {Path(path).stem} ({type(e).__name__})")
            continue
        parts.append(df.assign(competition=league, neutral=False))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
