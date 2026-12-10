"""Models that only use the pre-match odds (co.uk `Avg` averages, also in fixtures.csv).

- 1X2 over a shape: rescales a shape matrix by blocks (home/draw/away), like
  frp.model.market.blend with weight 0.
- 1X2 + over/under 2.5: finds (λ home, λ away, ρ) of a Dixon-Coles that exactly reproduces the market's
  P(1), P(2) and P(over 2.5). That way the market also decides how many goals are expected.
"""
import math

import numpy as np
from scipy.optimize import least_squares

from experiments.models.common import poisson_matrix
from frp.model.market import blend, implied_probs, prob_1x2


def _valid(c) -> bool:
    return c is not None and not (isinstance(c, float) and math.isnan(c)) and c > 1.0


def prob_over25(c_over, c_under) -> float | None:
    if not (_valid(c_over) and _valid(c_under)):
        return None
    a, b = 1 / c_over, 1 / c_under
    return a / (a + b)


def p1x2(row):
    return implied_probs(row.odds_1, row.odds_x, row.odds_2)


def matrix_1x2(shape: np.ndarray, row) -> np.ndarray:
    """Market 1X2 probabilities spread with the shape of `shape`."""
    return blend(shape, p1x2(row), 0.0)


_I, _J = np.indices((11, 11))
_OVER = (_I + _J) > 2


def _summary(m):
    return np.array([m[_I > _J].sum(), m[_I < _J].sum(), m[_OVER].sum()])


def goals_matrix(row, initial=(1.5, 1.1)) -> np.ndarray | None:
    """Dixon-Coles whose (P1, P2, P>2.5) matches the market's. None if odds are missing."""
    p = p1x2(row)
    pm = prob_over25(row.odds_over25, row.odds_under25)
    if p is None or pm is None:
        return None
    target = np.array([p[0], p[2], pm])

    def resid(x):
        return _summary(poisson_matrix(math.exp(x[0]), math.exp(x[1]), x[2])) - target

    r = least_squares(resid, x0=[math.log(initial[0]), math.log(initial[1]), 0.0],
                      bounds=([-3, -3, -0.25], [2, 2, 0.25]), xtol=1e-10, ftol=1e-10)
    return poisson_matrix(math.exp(r.x[0]), math.exp(r.x[1]), r.x[2])


def linear_pool(a: np.ndarray, b: np.ndarray | None, weight_a: float) -> np.ndarray:
    """Linear pool of two full matrices (if b is missing, a stays)."""
    if b is None:
        return a
    m = weight_a * a + (1 - weight_a) * b
    return m / m.sum()


__all__ = ["matrix_1x2", "goals_matrix", "linear_pool", "blend", "prob_1x2", "p1x2"]
