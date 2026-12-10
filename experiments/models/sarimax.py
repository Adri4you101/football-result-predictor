"""SARIMAX on each team's goal series (statsmodels).

Per team, two series in chronological order of their previous league matches (the last
WINDOW): goals for and goals against, with the exogenous variable "plays at home". ARX(1) model
with constant (SARIMAX(1,0,0), no seasonal component: a 38-match season has no useful seasonality
and with so little data a larger ARMA doesn't converge reliably).

λ home = mean(forecast of the home side's goals for at home, forecast of the away side's goals against away);
λ away, the other way round. Independent goals (Poisson). Teams with fewer than
MIN_MATCHES matches (newly promoted) use the league's average goals.
"""
import warnings
from dataclasses import dataclass, field
from datetime import date

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

from experiments.models import base
from experiments.models.common import before, poisson_matrix

WINDOW = 76  # two seasons
MIN_MATCHES = 15
BOUNDS = (0.2, 4.0)


def _forecast(series: np.ndarray, at_home: np.ndarray) -> tuple[float, float]:
    """One-step forecast if the next match is at home and if it is away."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = SARIMAX(series, exog=at_home.reshape(-1, 1), order=(1, 0, 0), trend="c").fit(disp=False)
        home = float(res.forecast(1, exog=np.array([[1.0]]))[0])
        away = float(res.forecast(1, exog=np.array([[0.0]]))[0])
    return home, away


@dataclass
class Sarimax:
    home_mean: float
    away_mean: float
    # team -> (for at home, for away, against at home, against away)
    forecasts: dict[str, tuple[float, float, float, float]] = field(default_factory=dict)

    def lambdas(self, home: str, away: str) -> tuple[float, float]:
        mh, ma = self.home_mean, self.away_mean
        ph = self.forecasts.get(home, (mh, ma, ma, mh))
        pa = self.forecasts.get(away, (mh, ma, ma, mh))
        lh = np.clip((ph[0] + pa[3]) / 2, *BOUNDS)
        la = np.clip((pa[1] + ph[2]) / 2, *BOUNDS)
        return float(lh), float(la)

    def matrix(self, row) -> np.ndarray:
        return poisson_matrix(*self.lambdas(row.home, row.away))


def fit(matches: pd.DataFrame, ref_date: date, teams: set[str] | None = None) -> Sarimax:
    """`teams`: only fits those (the ones playing that week); by default, all from the last year."""
    df = before(matches, ref_date)
    rate = base.fit(matches, ref_date)
    model = Sarimax(rate.home_mean, rate.away_mean)
    if teams is None:
        recent = df[pd.to_datetime(df["date"]) >= pd.Timestamp(ref_date) - pd.Timedelta(days=365)]
        teams = set(recent["home"]) | set(recent["away"])
    for e in sorted(teams):
        home = df[df["home"] == e]
        away = df[df["away"] == e]
        series = pd.concat([
            pd.DataFrame({"date": home["date"], "gf": home["home_goals"], "ga": home["away_goals"], "at_home": 1.0}),
            pd.DataFrame({"date": away["date"], "gf": away["away_goals"], "ga": away["home_goals"], "at_home": 0.0}),
        ]).sort_values("date", kind="stable").tail(WINDOW)
        if len(series) < MIN_MATCHES:
            continue
        at_home = series["at_home"].to_numpy()
        gf = _forecast(series["gf"].to_numpy(dtype=float), at_home)
        ga = _forecast(series["ga"].to_numpy(dtype=float), at_home)
        model.forecasts[e] = (gf[0], gf[1], ga[0], ga[1])
    return model
