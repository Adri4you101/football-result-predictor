"""Shared pieces of the comparison: data loading with goal odds, matrices and metrics."""
import math
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import poisson

from frp.kicktipp import points
from frp.sources.couk import _date, extract_odds, read_couk_csv
from frp.teams import normalize

ROOT = Path(__file__).resolve().parents[2]
MAX_GOALS = 10  # 11x11 matrices, like frp.model.dixon_coles.matrix


def load(paths: list[Path] | None = None) -> pd.DataFrame:
    """Like frp.sources.couk.load_matches, plus the average over/under 2.5 goals odds (Avg>2.5)."""
    paths = paths or sorted((ROOT / "data/raw").glob("SP1_*.csv"))
    parts = []
    for path in paths:
        df = read_couk_csv(Path(path).read_bytes()).dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
        if df.empty:
            continue
        p = pd.DataFrame({
            "date": df["Date"].map(_date),
            "home": df["HomeTeam"].map(normalize),
            "away": df["AwayTeam"].map(normalize),
            "home_goals": df["FTHG"].astype(int),
            "away_goals": df["FTAG"].astype(int),
        })
        ou = pd.DataFrame(index=df.index)
        for col, names in (("odds_over25", ("Avg>2.5", "B365>2.5")), ("odds_under25", ("Avg<2.5", "B365<2.5"))):
            series = pd.Series(np.nan, index=df.index)
            for n in names:
                if n in df:
                    series = series.fillna(pd.to_numeric(df[n], errors="coerce"))
            ou[col] = series
        parts.append(pd.concat([p, extract_odds(df), ou], axis=1))
    return pd.concat(parts, ignore_index=True).sort_values("date", kind="stable").reset_index(drop=True)


def monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def season(d: date) -> str:
    """'2025/26' for a match from July 2025 to June 2026."""
    a = d.year if d.month >= 7 else d.year - 1
    return f"{a}/{str(a + 1)[2:]}"


def poisson_matrix(lh: float, la: float, rho: float = 0.0) -> np.ndarray:
    g = np.arange(MAX_GOALS + 1)
    m = np.outer(poisson.pmf(g, lh), poisson.pmf(g, la))
    if rho:
        m[0, 0] *= 1 - lh * la * rho
        m[0, 1] *= 1 + lh * rho
        m[1, 0] *= 1 + la * rho
        m[1, 1] *= 1 - rho
        m = np.clip(m, 0, None)
    return m / m.sum()


def time_weights(dates: pd.Series, ref_date: date, xi: float) -> np.ndarray:
    days = (pd.Timestamp(ref_date) - pd.to_datetime(dates)).dt.days.to_numpy(dtype=float)
    return np.exp(-xi * days)


def before(matches: pd.DataFrame, ref_date: date) -> pd.DataFrame:
    """Only matches played before ref_date (the Monday of the week to predict)."""
    return matches[pd.to_datetime(matches["date"]) < pd.Timestamp(ref_date)]


# --- metrics --------------------------------------------------------------

def sign(m) -> int:
    return int(m[0] > m[1]) - int(m[0] < m[1])


def index_1x2(m) -> int:
    return {1: 0, 0: 1, -1: 2}[sign(m)]


def rps(p1x2, actual) -> float:
    """Ranked probability score over 3 ordered categories (1, X, 2). Lower is better."""
    o = np.zeros(3)
    o[index_1x2(actual)] = 1.0
    return float(((np.cumsum(p1x2)[:2] - np.cumsum(o)[:2]) ** 2).sum() / 2)


def log_loss(p1x2, actual) -> float:
    return -math.log(max(p1x2[index_1x2(actual)], 1e-12))


def points_per_match(picks, actuals) -> np.ndarray:
    return np.array([points((int(p[0]), int(p[1])), (int(r[0]), int(r[1]))) for p, r in zip(picks, actuals)], dtype=float)


def bootstrap_ci(values: np.ndarray, n: int = 5000, seed: int = 0, level: float = 0.95):
    """Percentile interval of the mean, resampling matches."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(values), size=(n, len(values)))
    means = values[idx].mean(axis=1)
    a = (1 - level) / 2
    return float(np.quantile(means, a)), float(np.quantile(means, 1 - a))
