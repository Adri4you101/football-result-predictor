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


# A score with another tendency within this many expected points of the best is "almost as good": the pair can
# split the match (one each) at almost no cost. Only other tendencies count: 1-0 against 2-0 changes little.
SPLIT_TOLERANCE = 0.05


def _tendency(s: Score) -> int:
    return (s[0] > s[1]) - (s[0] < s[1])


def _ranked(matrix: np.ndarray, max_goals: int) -> list:
    """Every score, best first. Tie-break: higher probability, fewer total goals, fewer home goals."""
    candidates = []
    for i in range(max_goals + 1):
        for j in range(max_goals + 1):
            ep = round(expected_points((i, j), matrix), 9)
            candidates.append((-ep, -round(float(matrix[i, j]), 12), i + j, i, (i, j), ep))
    return sorted(candidates)


def best_prediction(matrix: np.ndarray, max_goals: int = 5) -> tuple[Score, float]:
    """Maximum expected points. Tie-break: higher probability, fewer total goals, fewer home goals."""
    best = _ranked(matrix, max_goals)[0]
    return best[4], best[5]


def split_options(matrix: np.ndarray, max_goals: int = 5, tolerance: float = SPLIT_TOLERANCE) -> list[tuple[Score, float]]:
    """For each tendency other than the best's (home win / draw / away win), its best score if its expected points
    are within `tolerance` of the best: the pair can pick different tendencies at almost no cost."""
    ranked = _ranked(matrix, max_goals)
    top, seen, out = ranked[0], set(), []
    for c in ranked[1:]:
        tendency = _tendency(c[4])
        if tendency == _tendency(top[4]) or tendency in seen:
            continue
        seen.add(tendency)
        if top[5] - c[5] <= tolerance + 1e-9:
            out.append((c[4], c[5]))
    return out


def partner_score(matrix: np.ndarray, max_goals: int = 5) -> tuple[Score, float]:
    """Next best score with the same tendency as the best (e.g. 0-4 next to 0-3): for the partner in the pairs pool."""
    ranked = _ranked(matrix, max_goals)
    c = next(c for c in ranked[1:] if _tendency(c[4]) == _tendency(ranked[0][4]))
    return c[4], c[5]
