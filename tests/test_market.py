import math

import numpy as np
import pytest

from frp.model.dixon_coles import matrix
from frp.model.market import blend, implied_probs, prob_1x2


def test_implied_sum_to_one():
    p = implied_probs(2.0, 3.5, 4.0)
    assert sum(p) == pytest.approx(1.0)
    assert p[0] > p[1] > p[2]


def test_implied_none_if_missing():
    assert implied_probs(2.0, None, 4.0) is None
    assert implied_probs(2.0, math.nan, 4.0) is None


def test_blend_weight_zero_is_market():
    m = matrix(1.5, 1.0, -0.05)
    pm = (0.3, 0.3, 0.4)
    assert prob_1x2(blend(m, pm, 0.0)) == pytest.approx(pm)


def test_blend_weight_one_is_identity():
    m = matrix(1.5, 1.0, -0.05)
    assert np.allclose(blend(m, (0.3, 0.3, 0.4), 1.0), m)
    assert np.allclose(blend(m, None, 0.5), m)


def test_blend_keeps_proportions_within_region():
    m = matrix(1.5, 1.0, -0.05)
    r = blend(m, (0.2, 0.3, 0.5), 0.5)
    assert r[2, 1] / r[1, 0] == pytest.approx(m[2, 1] / m[1, 0])
    assert r.sum() == pytest.approx(1.0)


def test_prob_over25_without_margin():
    from frp.model.market import prob_over25
    assert prob_over25(1.9, 1.9) == pytest.approx(0.5)
    assert prob_over25(1.9, None) is None


def test_market_goals_matrix_reproduces_odds():
    from frp.model.market import market_goals_matrix, prob_over25
    p = implied_probs(2.0, 3.6, 3.9)
    pm = prob_over25(1.85, 2.0)
    m = market_goals_matrix(p, pm)
    p1, _, p2 = prob_1x2(m)
    i, j = np.indices(m.shape)
    assert p1 == pytest.approx(p[0], abs=1e-4) and p2 == pytest.approx(p[2], abs=1e-4)
    assert m[(i + j) > 2].sum() == pytest.approx(pm, abs=1e-4)
    assert market_goals_matrix(None, pm) is None and market_goals_matrix(p, None) is None


def test_draw_level():
    from frp.model.market import draw_level
    assert [draw_level(x) for x in (0.10, 0.229, 0.23, 0.279, 0.28, 0.4)] == \
        ["low", "low", "medium", "medium", "high", "high"]
