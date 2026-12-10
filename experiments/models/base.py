"""Baseline: independent Poisson with the league's average home and away goals."""
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

from experiments.models.common import before, poisson_matrix, time_weights


@dataclass
class MeanRate:
    home_mean: float
    away_mean: float

    def lambdas(self, home: str, away: str) -> tuple[float, float]:
        return self.home_mean, self.away_mean

    def matrix(self, row) -> np.ndarray:
        return poisson_matrix(self.home_mean, self.away_mean)


def fit(matches: pd.DataFrame, ref_date: date, xi: float = 0.0019) -> MeanRate:
    df = before(matches, ref_date)
    w = time_weights(df["date"], ref_date, xi)
    return MeanRate(float(np.average(df["home_goals"], weights=w)),
                    float(np.average(df["away_goals"], weights=w)))
