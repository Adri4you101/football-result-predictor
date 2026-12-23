"""Own Elo (World Football Elo style) and its 1X2 through an ordered logit; shared by the Elo and ensemble experiments."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize


def run_elo(df: pd.DataFrame, k: float, gd: bool, home_pts: float = 60.0) -> np.ndarray:
    """Pre-match rating gap (home − away, no home advantage) of every row, in df's order (sorted by date)."""
    r: dict[str, float] = {}
    out = np.empty(len(df))
    neutral = df["neutral"].fillna(False).to_numpy() if "neutral" in df else np.zeros(len(df), bool)
    for i, (h, a, hg, ag) in enumerate(zip(df["home"], df["away"], df["home_goals"], df["away_goals"])):
        rh, ra = r.get(h, 1500.0), r.get(a, 1500.0)
        out[i] = rh - ra
        e = 1 / (1 + 10 ** (-(rh - ra + (0 if neutral[i] else home_pts)) / 400))
        s = 1.0 if hg > ag else 0.5 if hg == ag else 0.0
        g = abs(hg - ag)
        mult = (1 if g <= 1 else 1.5 if g == 2 else (11 + g) / 8) if gd else 1
        r[h], r[a] = rh + k * mult * (s - e), ra - k * mult * (s - e)
    return out


def elo_probs(d: np.ndarray, neutral: np.ndarray, theta) -> np.ndarray:
    h, delta, c = theta
    z = c * (d + np.where(neutral, 0, h)) * np.log(10) / 400
    p1 = 1 / (1 + np.exp(-(z - delta)))
    p2 = 1 / (1 + np.exp(-(-z - delta)))
    px = np.clip(1 - p1 - p2, 1e-4, 1)
    p = np.stack([p1, px, p2], 1)
    return p / p.sum(1, keepdims=True)


def fit_logit(d, neutral, outcome) -> tuple:
    def nll(t):
        p = elo_probs(d, neutral, (t[0], abs(t[1]), abs(t[2])))
        return -np.mean(np.log(p[np.arange(len(d)), outcome]))
    t = minimize(nll, [60, 0.6, 1.0], method="Nelder-Mead", options={"maxiter": 2000}).x
    return (t[0], abs(t[1]), abs(t[2]))


def outcome_of(hg, ag):
    return np.where(hg > ag, 0, np.where(hg == ag, 1, 2))
