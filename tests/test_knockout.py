import numpy as np
import pytest

from frp.model.dixon_coles import matrix
from frp.model.knockout import extra_time_difference, final_matrix


def _draws(m):
    return float(np.trace(m))


def test_league_phase_identity():
    m90 = matrix(1.5, 1.1, -0.05)
    out = final_matrix(m90, 1.5, 1.1, None)
    assert out.shape == (16, 16)
    assert np.allclose(out[:11, :11], m90) and out.sum() == pytest.approx(1.0)


def test_single_match_has_no_draws():
    m90 = matrix(1.3, 1.2, -0.05)
    out = final_matrix(m90, 1.3, 1.2, 0)
    assert _draws(out) == pytest.approx(0.0, abs=1e-8)  # only the 15-15 edge from truncation
    assert out.sum() == pytest.approx(1.0)
    # a 90' win keeps its mass and also receives extra-time mass (0-0 + 2-0 in extra time)
    assert out[2, 0] > m90[2, 0]


def test_kicktipp_example():
    m90 = np.zeros((11, 11))
    m90[2, 2] = 1.0
    out = final_matrix(m90, 1.2, 1.2, 0)
    assert out[8, 7] > 0 and out[7, 8] > 0  # 2-2, extra time 0-0, shootout 6-5
    assert out[2, 2] == 0 and out[3, 2] > 0  # goal in extra time
    assert out[:2, :].sum() == 0 and out[:, :2].sum() == 0  # never below 2-2


def test_second_leg_after_2_0_first_leg():
    # first leg: today's away side won 2-0 at home -> today's home side needs to win by 2 to force extra time
    d = extra_time_difference("round-of-16", 2, (2, 0))
    assert d == 2
    m90 = matrix(1.6, 1.0, -0.05)
    out = final_matrix(m90, 1.6, 1.0, d)
    assert out[2, 0] == 0 and out[3, 1] < m90[3, 1]  # i - j == 2 goes to extra time
    assert out[1, 1] == pytest.approx(m90[1, 1])  # draw in the second leg: knocked out at 90', no extra time


def test_extra_time_difference_cases():
    assert extra_time_difference("league-phase", None, None) is None
    assert extra_time_difference("group-stage", None, None) is None  # old Champions League format
    assert extra_time_difference("round-of-16", 1, None) is None  # first leg
    assert extra_time_difference("round-of-16", None, None) == 0  # single match
    assert extra_time_difference("quarterfinals", 2, None) is None  # second leg without known first leg
    assert extra_time_difference("final", None, None) == 0


def test_adjust_draws():
    from frp.model.knockout import adjust_draws
    m = np.full((3, 3), 1 / 9)  # 3 draws and 6 non-draws, all 1/9
    a = adjust_draws(m, 0.5)
    # draws: 3 x 0.5/9 = 1/6; non-draws: 6/9 = 4/6 -> total 5/6; renormalised: draw 1/15 each, rest 2/15
    assert a[0, 0] == pytest.approx(1 / 15) and a[1, 0] == pytest.approx(2 / 15)
    assert a.sum() == pytest.approx(1.0)
