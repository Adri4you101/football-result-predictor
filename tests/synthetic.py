"""Simulated matches with known parameters, for tests."""
from datetime import date, timedelta

import numpy as np
import pandas as pd

TEAMS = ["Strong", "B", "C", "D", "E", "Weak"]
ATTACK = [0.45, 0.2, 0.0, 0.0, -0.2, -0.45]
DEFENCE = [-0.4, -0.2, 0.0, 0.05, 0.2, 0.35]  # positive = concedes more


def simulate(seed=42, seasons=3, start=date(2023, 8, 1)):
    rng = np.random.default_rng(seed)
    rows, day = [], start
    for _ in range(seasons):
        for i, h in enumerate(TEAMS):
            for j, a in enumerate(TEAMS):
                if i == j:
                    continue
                lh = np.exp(0.1 + 0.3 + ATTACK[i] + DEFENCE[j])
                la = np.exp(0.1 + ATTACK[j] + DEFENCE[i])
                rows.append((day, h, a, int(rng.poisson(lh)), int(rng.poisson(la))))
                day += timedelta(days=3)
    df = pd.DataFrame(rows, columns=["date", "home", "away", "home_goals", "away_goals"])
    for c in ("odds_1", "odds_x", "odds_2"):
        df[c] = np.nan
    return df
