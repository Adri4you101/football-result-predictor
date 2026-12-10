"""Production Dixon-Coles (frp.model.dixon_coles), wrapped with the comparison's interface."""
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

from frp.model import dixon_coles as dc


@dataclass
class DixonColes:
    model: dc.DCModel

    def lambdas(self, home: str, away: str) -> tuple[float, float]:
        return dc.lambdas(self.model, home, away)

    def matrix(self, row) -> np.ndarray:
        return dc.matrix(*self.lambdas(row.home, row.away), self.model.rho)


def fit(matches: pd.DataFrame, ref_date: date, xi: float = 0.0019, ridge: float = 2.0) -> DixonColes:
    return DixonColes(dc.fit(matches, ref_date=ref_date, xi=xi, ridge=ridge))
