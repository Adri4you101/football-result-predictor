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
