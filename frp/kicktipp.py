"""Points rules of the Kicktipp pool and choice of the best prediction.

Win:  2 tendency, 3 goal difference, 6 exact.
Draw: 3 tendency, 6 exact.
"""
import numpy as np

Score = tuple[int, int]


def _sign(s: Score) -> int:
    return (s[0] > s[1]) - (s[0] < s[1])


def points(pred: Score, actual: Score) -> int:
    if pred == actual:
        return 6
    if _sign(pred) != _sign(actual):
        return 0
    if _sign(actual) == 0:
        return 3
    if pred[0] - pred[1] == actual[0] - actual[1]:
        return 3
    return 2


def _points_table(pred: Score, n: int) -> np.ndarray:
    t = np.empty((n, n))
    for i in range(n):
        for j in range(n):
            t[i, j] = points(pred, (i, j))
    return t


def expected_points(pred: Score, matrix: np.ndarray) -> float:
    return float((_points_table(pred, matrix.shape[0]) * matrix).sum())


def best_prediction(matrix: np.ndarray, max_goals: int = 5) -> tuple[Score, float]:
    """Maximum expected points. Tie-break: higher probability, fewer total goals, fewer home goals."""
    candidates = []
    for i in range(max_goals + 1):
        for j in range(max_goals + 1):
            ep = round(expected_points((i, j), matrix), 9)
            candidates.append((-ep, -round(float(matrix[i, j]), 12), i + j, i, (i, j), ep))
    best = min(candidates)
    return best[4], best[5]
