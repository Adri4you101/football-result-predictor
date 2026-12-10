"""Shared utilities of the draw experiments.

Generates (and caches) predictions with weekly temporal validation, just like
`frp.evaluation.predictions`, but keeping λ home, λ away and rho of each match so the matrix can be
rebuilt with model variants.

Always run from the repo root: `.venv/bin/python experiments/draws/<script>.py`.
"""
import math
import pickle
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from frp.kicktipp import best_prediction, points
from frp.model.dixon_coles import fit, lambdas, matrix
from frp.model.market import blend, implied_probs, prob_1x2

CACHE = Path(__file__).parent / "cache"
SINCE = date(2024, 7, 1)  # 2024/25 (extra, out of sample), 2025/26 (selection), 2026/27 (measurement)
SEL_CUTOFF = date(2025, 7, 1)
EVAL_CUTOFF = date(2026, 7, 1)
XI = 0.0019
WEIGHT = 0.5


def season(f: date) -> str:
    a = f.year if f.month >= 7 else f.year - 1
    return f"{a}/{str(a + 1)[2:]}"


def sign(m) -> int:
    return (m[0] > m[1]) - (m[0] < m[1])


@dataclass
class P:
    date: date
    competition: str
    round: str
    home: str
    away: str
    lh: float
    la: float
    rho: float
    p_market: tuple | None
    actual: tuple[int, int]  # at 90'

    @property
    def season(self) -> str:
        return season(self.date)


def _monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def laliga_preds(redo: bool = False) -> list[P]:
    """LaLiga with the LaLiga-only model (the one used in production and measured in the backtest)."""
    path = CACHE / "laliga.pkl"
    if path.exists() and not redo:
        return pickle.loads(path.read_bytes())
    from frp.cli import history
    df = history()
    df["date"] = pd.to_datetime(df["date"]).dt.date
    target = df[df["date"] >= SINCE]
    out = []
    for monday, week in target.groupby(target["date"].map(_monday), sort=True):
        mod = fit(df, ref_date=monday, xi=XI)
        for f in week.itertuples():
            lh, la = lambdas(mod, f.home, f.away)
            out.append(P(f.date, "LaLiga", "", f.home, f.away, lh, la, mod.rho,
                         implied_probs(f.odds_1, f.odds_x, f.odds_2),
                         (int(f.home_goals), int(f.away_goals))))
    CACHE.mkdir(exist_ok=True)
    path.write_bytes(pickle.dumps(out))
    return out


def espn_preds(redo: bool = False) -> list[P]:
    """Champions and Copa with the joint model, result at 90' (FT as it is; AET/PEN rebuilt)."""
    path = CACHE / "espn.pkl"
    if path.exists() and not redo:
        return pickle.loads(path.read_bytes())
    from frp.cli import ESPN, KICKTIPP_ROUNDS, training
    from frp.sources.espn import load
    train = training()
    train["date"] = pd.to_datetime(train["date"]).dt.date
    target = []
    for comp in ("Champions", "Copa"):
        rounds = KICKTIPP_ROUNDS[comp]
        for p in load(ESPN / comp):
            if not p.finished or p.start_utc.date() < SINCE or (rounds is not None and p.round not in rounds):
                continue
            g90 = (p.home_goals, p.away_goals) if p.status == "FT" else p.goals90
            if g90 is None:
                continue
            target.append((p, g90))
    by_week = {}
    for p, g in target:
        by_week.setdefault(_monday(p.start_utc.date()), []).append((p, g))
    out = []
    for monday in sorted(by_week):
        mod = fit(train, ref_date=monday, xi=XI)
        for p, g in by_week[monday]:
            lh, la = lambdas(mod, p.home, p.away, competition=p.competition, neutral=p.neutral)
            out.append(P(p.start_utc.date(), p.competition, p.round, p.home, p.away, lh, la, mod.rho,
                         implied_probs(*p.odds) if p.odds else None, (int(g[0]), int(g[1]))))
    CACHE.mkdir(exist_ok=True)
    path.write_bytes(pickle.dumps(out))
    return out


def base_matrix(p: P, weight: float = WEIGHT, rho: float | None = None) -> np.ndarray:
    return blend(matrix(p.lh, p.la, p.rho if rho is None else rho), p.p_market, weight)


@dataclass
class Metrics:
    n: int
    pts: float
    hit: float
    exact: float
    logloss: float
    picks_draw: float
    mean_p_draw: float
    actual_draws: float


def measure(preds: list[P], fmat, fpick=None) -> Metrics:
    """fmat(p) -> matrix; fpick(p, m) -> score (by default, maximum expected points)."""
    pts = hit = ex = ll = pd_ = mpd = ad = 0.0
    for p in preds:
        m = fmat(p)
        pick = fpick(p, m) if fpick else best_prediction(m)[0]
        pr = prob_1x2(m)
        r = p.actual
        pts += points(pick, r)
        hit += sign(pick) == sign(r)
        ex += pick == r
        ll -= math.log(max(pr[{1: 0, 0: 1, -1: 2}[sign(r)]], 1e-12))
        pd_ += sign(pick) == 0
        mpd += pr[1]
        ad += sign(r) == 0
    n = len(preds)
    return Metrics(n, pts / n, hit / n, ex / n, ll / n, pd_ / n, mpd / n, ad / n)


def points_per_match(preds: list[P], fmat, fpick=None) -> np.ndarray:
    out = []
    for p in preds:
        m = fmat(p)
        pick = fpick(p, m) if fpick else best_prediction(m)[0]
        out.append(points(pick, p.actual))
    return np.array(out, dtype=float)


def bootstrap_diff(a: np.ndarray, b: np.ndarray, n: int = 5000, seed: int = 0) -> tuple[float, float, float]:
    """Paired mean difference (a − b) per match and 95% bootstrap interval."""
    rng = np.random.default_rng(seed)
    d = a - b
    idx = rng.integers(0, len(d), (n, len(d)))
    means = d[idx].mean(axis=1)
    return float(d.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def row(name: str, m: Metrics) -> str:
    return (f"| {name} | {m.n} | {m.pts:.3f} | {m.hit:.1%} | {m.exact:.1%} | {m.logloss:.4f} | "
            f"{m.picks_draw:.1%} | {m.mean_p_draw:.1%} | {m.actual_draws:.1%} |")


HEADER = ("| Variant | n | Pts/match | 1X2 | Exact | Log-loss | Picks draw | Mean P(X) | Actual draws |\n"
          "|---|---|---|---|---|---|---|---|---|")


if __name__ == "__main__":
    import common  # so the cache stores common.P and not __main__.P
    redo = "--redo" in sys.argv
    a, b = common.laliga_preds(redo), common.espn_preds(redo)
    print(len(a), "LaLiga;", len(b), "Champions/Copa")
