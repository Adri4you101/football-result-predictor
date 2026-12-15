"""Result "after penalties" (as Kicktipp scores the Champions League and Copa): 90' + extra time + shootout goals."""
import numpy as np
from scipy.stats import poisson

# Shootout scores (winner, loser) and their approximate frequency. The winner is 50/50.
SHOOTOUTS = {(4, 3): 0.24, (4, 2): 0.17, (5, 4): 0.13, (3, 2): 0.10, (5, 3): 0.08, (3, 1): 0.07,
             (6, 5): 0.06, (4, 1): 0.03, (7, 6): 0.03, (3, 0): 0.03, (8, 7): 0.01}
_TOTAL_SHOOTOUTS = sum(SHOOTOUTS.values())
ROUNDS_WITHOUT_EXTRA_TIME = {"league-phase", "group-stage"}
# In the Champions League league phase the model overestimates draws (docs/research/DRAWS.md).
# Chosen with temporal validation after adding the European leagues: ×0.6 is the best in 2024/25-2025/26 (selection)
# and in 2026/27 (test): log-loss 0.842 → 0.833 against ×0.8; predicted P(X) 13.7% against 12.2% actual.
CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR = 0.6
EXTRA_TIME_FRACTION = 30 / 90
MAX_EXTRA_TIME_GOALS = 6
# Competitions the pool scores on the 90' result (a draw is a draw), not after extra time and penalties
SCORED_AT_90 = {"Copa"}


def extra_time_difference(round_: str, leg: int | None, first_leg: tuple[int, int] | None) -> int | None:
    """Difference (home − away at 90') that leads to extra time. None if there can't be any or it's unknown.

    `first_leg` is oriented as in the first leg (first-leg home, first-leg away); the second leg's home side
    was the first leg's away side.
    """
    if round_ in ROUNDS_WITHOUT_EXTRA_TIME or leg == 1:
        return None
    if leg == 2:
        return None if first_leg is None else first_leg[0] - first_leg[1]
    return 0


def final_matrix(m90: np.ndarray, lh: float, la: float, extra_time_if_difference: int | None,
                 max_goals: int = 15) -> np.ndarray:
    n = max_goals + 1
    out = np.zeros((n, n))
    k = min(m90.shape[0], n)
    if extra_time_if_difference is None:
        out[:k, :k] = m90[:k, :k]
        return out / out.sum()
    d = extra_time_if_difference
    px = poisson.pmf(np.arange(MAX_EXTRA_TIME_GOALS + 1), lh * EXTRA_TIME_FRACTION)
    py = poisson.pmf(np.arange(MAX_EXTRA_TIME_GOALS + 1), la * EXTRA_TIME_FRACTION)
    for i in range(k):
        for j in range(k):
            q = m90[i, j]
            if q == 0:
                continue
            if i - j != d:
                out[i, j] += q
                continue
            for x, pxv in enumerate(px):
                for y, pyv in enumerate(py):
                    qe = q * pxv * pyv
                    a, b = i + x, j + y
                    if x != y:
                        out[min(a, n - 1), min(b, n - 1)] += qe
                        continue
                    for (g, p), f in SHOOTOUTS.items():
                        weight = qe * f / _TOTAL_SHOOTOUTS / 2
                        for sa, sb in ((g, p), (p, g)):
                            out[min(a + sa, n - 1), min(b + sb, n - 1)] += weight
    # extra-time mass beyond MAX_EXTRA_TIME_GOALS is negligible (<1e-6)
    return out / out.sum()


def adjust_draws(m: np.ndarray, factor: float) -> np.ndarray:
    """Multiplies the diagonal (draws) by `factor` and renormalises."""
    a = m.copy()
    np.fill_diagonal(a, np.diag(a) * factor)
    return a / a.sum()
