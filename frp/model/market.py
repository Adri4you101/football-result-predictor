"""Implied probabilities from the odds and blending with the model's matrix."""
import math

import numpy as np

Prob1X2 = tuple[float, float, float]


def implied_probs(c1, cx, c2) -> Prob1X2 | None:
    odds = (c1, cx, c2)
    if any(c is None or (isinstance(c, float) and math.isnan(c)) or c <= 1.0 for c in odds):
        return None
    inverses = [1.0 / c for c in odds]
    total = sum(inverses)  # bookmaker margin spread proportionally
    return tuple(i / total for i in inverses)


def _masks(n: int):
    i, j = np.indices((n, n))
    return i > j, i == j, i < j


def prob_1x2(matrix: np.ndarray) -> Prob1X2:
    return tuple(float(matrix[m].sum()) for m in _masks(matrix.shape[0]))


def blend(matrix: np.ndarray, p_market: Prob1X2 | None, model_weight: float) -> np.ndarray:
    if p_market is None:
        return matrix
    p_model = prob_1x2(matrix)
    out = matrix.copy()
    for mask, pm, pk in zip(_masks(matrix.shape[0]), p_model, p_market):
        target = model_weight * pm + (1 - model_weight) * pk
        if pm > 0:
            out[mask] *= target / pm
    return out / out.sum()


# ------------------------------------------------- goal odds and draw risk
# Draw risk levels (P(draw) of the 90' blend), from docs/research/DRAWS.md:
# in LaLiga 2024/25-2026/27 actual draws were 10.7% / 27.5% / 32.5%.
DRAW_THRESHOLDS = (0.23, 0.28)


def draw_level(p_draw: float) -> str:
    low, high = DRAW_THRESHOLDS
    return "low" if p_draw < low else "medium" if p_draw < high else "high"


def prob_over25(c_over, c_under) -> float | None:
    """P(over 2.5 goals) without the bookmaker margin."""
    if any(c is None or (isinstance(c, float) and math.isnan(c)) or c <= 1.0 for c in (c_over, c_under)):
        return None
    a, b = 1 / c_over, 1 / c_under
    return a / (a + b)


def goal_probs(goal_odds) -> tuple[float | None, float | None]:
    """(P(over 2.5), P(both teams score)) without margin from (over, under) or (over, under, btts yes, btts no)."""
    if not goal_odds:
        return None, None
    over = prob_over25(*goal_odds[:2])
    btts = prob_over25(*goal_odds[2:4]) if len(goal_odds) >= 4 else None  # same two-way de-margining
    return over, btts


def market_goals_params(p_1x2: Prob1X2 | None, p_over25: float | None,
                        p_btts: float | None = None) -> tuple[float, float, float] | None:
    """(λ home, λ away, ρ) of the Dixon-Coles whose P(1), P(2) and P(over 2.5) match the market's.
    Production for LaLiga when there are goal odds (docs/research/ASIAN_HANDICAP.md). None if odds are missing.
    With P(both teams score) too, least squares on P(1), P(X), P(2), P(over 2.5) and P(both score)
    (docs/research/FULL_MARKET.md: slightly better exact-score likelihood)."""
    from scipy.optimize import least_squares

    from frp.model.dixon_coles import matrix

    if p_1x2 is None or p_over25 is None:
        return None
    i, j = np.indices((11, 11))
    if p_btts is None:
        target = np.array([p_1x2[0], p_1x2[2], p_over25])
    else:
        target = np.array([p_1x2[0], p_1x2[1], p_1x2[2], p_over25, p_btts])

    def residual(x):
        m = matrix(math.exp(x[0]), math.exp(x[1]), x[2])
        if p_btts is None:
            return np.array([m[i > j].sum(), m[i < j].sum(), m[(i + j) > 2].sum()]) - target
        return np.array([m[i > j].sum(), m[i == j].sum(), m[i < j].sum(), m[(i + j) > 2].sum(),
                         m[1:, 1:].sum()]) - target

    r = least_squares(residual, x0=[math.log(1.5), math.log(1.1), 0.0],
                      bounds=([-3, -3, -0.25], [2, 2, 0.25]), xtol=1e-10, ftol=1e-10)
    return math.exp(r.x[0]), math.exp(r.x[1]), float(r.x[2])


def market_goals_matrix(p_1x2: Prob1X2 | None, p_over25: float | None,
                        p_btts: float | None = None) -> np.ndarray | None:
    """Score matrix of `market_goals_params` (the "1X2 + over/under 2.5" model). None if odds are missing."""
    from frp.model.dixon_coles import matrix

    params = market_goals_params(p_1x2, p_over25, p_btts)
    return None if params is None else matrix(*params)
