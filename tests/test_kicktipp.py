import numpy as np
import pytest

from frp.kicktipp import best_prediction, expected_points, points


@pytest.mark.parametrize(
    "pred,actual,expected",
    [
        ((2, 1), (2, 1), 6),
        ((2, 1), (3, 2), 3),
        ((2, 1), (1, 0), 3),
        ((2, 1), (2, 0), 2),
        ((2, 1), (1, 2), 0),
        ((1, 1), (1, 1), 6),
        ((1, 1), (0, 0), 3),
        ((1, 1), (1, 0), 0),
        ((0, 2), (1, 3), 3),
    ],
)
def test_points_table(pred, actual, expected):
    assert points(pred, actual) == expected


def _example_matrix():
    m = np.zeros((11, 11))
    m[1, 1] = 0.20
    for i, j in [(1, 0), (2, 1), (2, 0), (3, 1), (3, 0)]:
        m[i, j] = 0.16
    return m


def test_best_is_not_the_most_likely():
    m = _example_matrix()
    pred, ep = best_prediction(m)
    assert pred == (1, 0)  # tied at 2.40 with (2,1),(2,0),(3,1): the one with fewest goals wins
    assert ep == pytest.approx(2.40)
    assert expected_points((1, 1), m) == pytest.approx(1.20)


def _close_matrix():
    m = np.zeros((11, 11))
    m[2, 1], m[1, 2], m[1, 1], m[0, 0] = 0.31, 0.28, 0.21, 0.20
    return m


def test_split_options_are_other_tendencies_almost_as_good_as_the_best():
    from frp.kicktipp import split_options
    m = _close_matrix()
    assert best_prediction(m) == ((2, 1), pytest.approx(1.86))
    # 1-1 (1.86) and 0-0 (1.83) are draws: only the better one; 1-2 (1.68) is too far behind
    assert split_options(m) == [((1, 1), pytest.approx(1.86))]


def test_same_tendency_is_not_a_split():
    from frp.kicktipp import split_options
    assert split_options(_example_matrix()) == []  # 2-1, 2-0 and 3-1 tie with 1-0, but they're all home wins


def test_no_split_options_when_the_best_is_clear():
    from frp.kicktipp import split_options
    m = np.zeros((11, 11))
    m[2, 0] = 1.0
    assert split_options(m) == []


def test_partner_score_is_the_next_best_with_the_same_tendency():
    from frp.kicktipp import partner_score
    assert partner_score(_example_matrix()) == ((2, 0), pytest.approx(2.40))  # 1-0 is the best; 2-0 ties, fewer goals
    assert partner_score(_close_matrix()) == ((1, 0), pytest.approx(0.93))  # best 2-1; 1-0 is the next home win
