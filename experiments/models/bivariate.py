"""Bivariate Poisson (Karlis and Ntzoufras, 2003) with time weighting and L2 penalty.

X = X1 + X3, Y = X2 + X3 with independent Xk ~ Poisson(λk):
  λ1 = exp(mean + home_advantage + attack[home] + defence[away])
  λ2 = exp(mean + attack[away] + defence[home])
  λ3 = exp(c) (common covariance; positive correlation between both teams' goals)
P(x, y) = e^-(λ1+λ2+λ3) Σ_k λ1^(x-k) λ2^(y-k) λ3^k / ((x-k)! (y-k)! k!)
"""
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln

from experiments.models.common import MAX_GOALS, before, time_weights


def _terms(x, y, l1, l2, l3):
    """log of each term k of the sum (−inf if k > min(x, y)); shape (matches, K)."""
    k = np.arange(MAX_GOALS + 1)[None, :]
    xk, yk = x[:, None] - k, y[:, None] - k
    ok = (xk >= 0) & (yk >= 0)
    xk, yk = np.where(ok, xk, 0), np.where(ok, yk, 0)
    t = (xk * np.log(l1)[:, None] + yk * np.log(l2)[:, None] + k * np.log(l3)[:, None]
         - gammaln(xk + 1) - gammaln(yk + 1) - gammaln(k + 1))
    return np.where(ok, t, -np.inf), xk, yk, k


@dataclass
class Bivariate:
    attack: dict[str, float]
    defence: dict[str, float]
    home_advantage: float
    mean: float
    lambda3: float

    def lambdas(self, home: str, away: str) -> tuple[float, float]:
        """(λ1, λ2): the goal means are λ1+λ3 and λ2+λ3."""
        l1 = np.exp(self.mean + self.home_advantage + self.attack.get(home, 0.0) + self.defence.get(away, 0.0))
        l2 = np.exp(self.mean + self.attack.get(away, 0.0) + self.defence.get(home, 0.0))
        return float(l1), float(l2)

    def matrix(self, row) -> np.ndarray:
        l1, l2 = self.lambdas(row.home, row.away)
        g = np.arange(MAX_GOALS + 1)
        x, y = np.repeat(g, len(g)), np.tile(g, len(g))
        n = len(x)
        t, *_ = _terms(x, y, np.full(n, l1), np.full(n, l2), np.full(n, self.lambda3))
        m = np.exp(np.logaddexp.reduce(t, axis=1) - (l1 + l2 + self.lambda3)).reshape(len(g), len(g))
        return m / m.sum()


def fit(matches: pd.DataFrame, ref_date: date, xi: float = 0.0019, ridge: float = 2.0) -> Bivariate:
    df = before(matches, ref_date)
    teams = sorted(set(df["home"]) | set(df["away"]))
    idx = {e: i for i, e in enumerate(teams)}
    n = len(teams)
    h = df["home"].map(idx).to_numpy()
    a = df["away"].map(idx).to_numpy()
    x = np.minimum(df["home_goals"].to_numpy(), MAX_GOALS)
    y = np.minimum(df["away_goals"].to_numpy(), MAX_GOALS)
    w = time_weights(df["date"], ref_date, xi)

    def objective(p):
        at, de, mu, home, c = p[:n], p[n:2 * n], p[2 * n], p[2 * n + 1], p[2 * n + 2]
        l1 = np.exp(mu + home + at[h] + de[a])
        l2 = np.exp(mu + at[a] + de[h])
        l3 = np.full_like(l1, np.exp(c))
        t, xk, yk, k = _terms(x, y, l1, l2, l3)
        log_s = np.logaddexp.reduce(t, axis=1)
        q = np.exp(t - log_s[:, None])  # weight of each term
        ll = w * (log_s - l1 - l2 - l3)
        g1 = w * ((q * xk).sum(1) - l1)  # d ll / d log λ1
        g2 = w * ((q * yk).sum(1) - l2)
        g3 = w * ((q * k).sum(1) - l3)
        grad = np.zeros_like(p)
        grad[:n] = np.bincount(h, g1, n) + np.bincount(a, g2, n)
        grad[n:2 * n] = np.bincount(a, g1, n) + np.bincount(h, g2, n)
        grad[2 * n] = g1.sum() + g2.sum()
        grad[2 * n + 1] = g1.sum()
        grad[2 * n + 2] = g3.sum()
        f = -ll.sum() + ridge * (at @ at + de @ de)
        grad = -grad
        grad[:n] += 2 * ridge * at
        grad[n:2 * n] += 2 * ridge * de
        return f, grad

    fit.last_objective = (objective, 2 * n + 3)  # to check the gradient in the tests
    p0 = np.zeros(2 * n + 3)
    p0[2 * n] = np.log(max(min(x.mean(), y.mean()), 0.2))
    p0[2 * n + 1] = 0.25
    p0[2 * n + 2] = np.log(0.1)
    bounds = [(None, None)] * (2 * n + 2) + [(np.log(1e-4), np.log(1.0))]
    res = minimize(objective, p0, jac=True, method="L-BFGS-B", bounds=bounds)
    p = res.x
    at, de = p[:n] - p[:n].mean(), p[n:2 * n] - p[n:2 * n].mean()
    return Bivariate({e: float(at[i]) for e, i in idx.items()}, {e: float(de[i]) for e, i in idx.items()},
                     float(p[2 * n + 1]), float(p[2 * n] + p[:n].mean() + p[n:2 * n].mean()), float(np.exp(p[2 * n + 2])))
