"""Negative binomial (NB2) with attack/defence per team: a log-link GLM, time weighting, L2 penalty like the
Dixon-Coles and a common dispersion α (Var = μ + α μ²). Home and away goals independent.
With α → 0 it's an independent Poisson.
"""
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import digamma, gammaln
from scipy.stats import nbinom

from experiments.models.common import MAX_GOALS, before, time_weights


def _ll_and_derivatives(y, mu, alpha):
    r = 1.0 / alpha
    ll = gammaln(y + r) - gammaln(r) - gammaln(y + 1) + r * np.log(r / (r + mu)) + y * np.log(mu / (r + mu))
    d_logmu = r * (y - mu) / (r + mu)
    d_r = digamma(y + r) - digamma(r) + np.log(r / (r + mu)) + 1 - (r + y) / (r + mu)
    return ll, d_logmu, -r * d_r  # d/d log α = d/dr · dr/dlog α = −r · d/dr


@dataclass
class NegativeBinomial:
    attack: dict[str, float]
    defence: dict[str, float]
    home_advantage: float
    mean: float
    alpha: float

    def lambdas(self, home: str, away: str) -> tuple[float, float]:
        lh = np.exp(self.mean + self.home_advantage + self.attack.get(home, 0.0) + self.defence.get(away, 0.0))
        la = np.exp(self.mean + self.attack.get(away, 0.0) + self.defence.get(home, 0.0))
        return float(lh), float(la)

    def matrix(self, row) -> np.ndarray:
        lh, la = self.lambdas(row.home, row.away)
        g = np.arange(MAX_GOALS + 1)
        r = 1.0 / self.alpha
        m = np.outer(nbinom.pmf(g, r, r / (r + lh)), nbinom.pmf(g, r, r / (r + la)))
        return m / m.sum()


def fit(matches: pd.DataFrame, ref_date: date, xi: float = 0.0019, ridge: float = 2.0) -> NegativeBinomial:
    df = before(matches, ref_date)
    teams = sorted(set(df["home"]) | set(df["away"]))
    idx = {e: i for i, e in enumerate(teams)}
    n = len(teams)
    h = df["home"].map(idx).to_numpy()
    a = df["away"].map(idx).to_numpy()
    x = df["home_goals"].to_numpy(dtype=float)
    y = df["away_goals"].to_numpy(dtype=float)
    w = time_weights(df["date"], ref_date, xi)

    def objective(p):
        at, de, mu, home, log_alpha = p[:n], p[n:2 * n], p[2 * n], p[2 * n + 1], p[2 * n + 2]
        lh = np.exp(mu + home + at[h] + de[a])
        la = np.exp(mu + at[a] + de[h])
        alpha = np.exp(log_alpha)
        ll_h, gh, ah = _ll_and_derivatives(x, lh, alpha)
        ll_a, ga, aa = _ll_and_derivatives(y, la, alpha)
        gh, ga = w * gh, w * ga
        grad = np.zeros_like(p)
        grad[:n] = np.bincount(h, gh, n) + np.bincount(a, ga, n)
        grad[n:2 * n] = np.bincount(a, gh, n) + np.bincount(h, ga, n)
        grad[2 * n] = gh.sum() + ga.sum()
        grad[2 * n + 1] = gh.sum()
        grad[2 * n + 2] = (w * (ah + aa)).sum()
        f = -(w * (ll_h + ll_a)).sum() + ridge * (at @ at + de @ de)
        grad = -grad
        grad[:n] += 2 * ridge * at
        grad[n:2 * n] += 2 * ridge * de
        return f, grad

    fit.last_objective = (objective, 2 * n + 3)  # to check the gradient in the tests
    p0 = np.zeros(2 * n + 3)
    p0[2 * n] = np.log(max((x.mean() + y.mean()) / 2, 0.2))
    p0[2 * n + 1] = 0.25
    p0[2 * n + 2] = np.log(0.05)
    # minimum α 1e-4: practically Poisson (football has hardly any overdispersion once the opponent is modelled)
    bounds = [(None, None)] * (2 * n + 2) + [(np.log(1e-4), np.log(2.0))]
    res = minimize(objective, p0, jac=True, method="L-BFGS-B", bounds=bounds)
    p = res.x
    at, de = p[:n] - p[:n].mean(), p[n:2 * n] - p[n:2 * n].mean()
    return NegativeBinomial({e: float(at[i]) for e, i in idx.items()}, {e: float(de[i]) for e, i in idx.items()},
                            float(p[2 * n + 1]), float(p[2 * n] + p[:n].mean() + p[n:2 * n].mean()),
                            float(np.exp(p[2 * n + 2])))
