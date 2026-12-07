"""Binomial negativa (NB2) con ataque/defensa por equipo: un GLM de enlace log, ponderación temporal,
penalización L2 como el Dixon-Coles y una dispersión α común (Var = μ + α μ²). Goles de local y
visitante independientes. Con α → 0 es un Poisson independiente.
"""
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import digamma, gammaln
from scipy.stats import nbinom

from experimentos.modelos.comun import MAX_GOLES, anteriores, pesos_temporales


def _ll_y_derivadas(y, mu, alfa):
    r = 1.0 / alfa
    ll = gammaln(y + r) - gammaln(r) - gammaln(y + 1) + r * np.log(r / (r + mu)) + y * np.log(mu / (r + mu))
    d_logmu = r * (y - mu) / (r + mu)
    d_r = digamma(y + r) - digamma(r) + np.log(r / (r + mu)) + 1 - (r + y) / (r + mu)
    return ll, d_logmu, -r * d_r  # d/d log α = d/dr · dr/dlog α = −r · d/dr


@dataclass
class BinomialNegativa:
    ataque: dict[str, float]
    defensa: dict[str, float]
    ventaja_local: float
    media: float
    alfa: float

    def lambdas(self, local: str, visitante: str) -> tuple[float, float]:
        lh = np.exp(self.media + self.ventaja_local + self.ataque.get(local, 0.0) + self.defensa.get(visitante, 0.0))
        la = np.exp(self.media + self.ataque.get(visitante, 0.0) + self.defensa.get(local, 0.0))
        return float(lh), float(la)

    def matriz(self, fila) -> np.ndarray:
        lh, la = self.lambdas(fila.local, fila.visitante)
        g = np.arange(MAX_GOLES + 1)
        r = 1.0 / self.alfa
        m = np.outer(nbinom.pmf(g, r, r / (r + lh)), nbinom.pmf(g, r, r / (r + la)))
        return m / m.sum()


def ajustar(partidos: pd.DataFrame, fecha_ref: date, xi: float = 0.0019, ridge: float = 2.0) -> BinomialNegativa:
    df = anteriores(partidos, fecha_ref)
    equipos = sorted(set(df["local"]) | set(df["visitante"]))
    idx = {e: i for i, e in enumerate(equipos)}
    n = len(equipos)
    h = df["local"].map(idx).to_numpy()
    a = df["visitante"].map(idx).to_numpy()
    x = df["goles_local"].to_numpy(dtype=float)
    y = df["goles_visitante"].to_numpy(dtype=float)
    w = pesos_temporales(df["fecha"], fecha_ref, xi)

    def objetivo(p):
        at, de, mu, home, log_alfa = p[:n], p[n:2 * n], p[2 * n], p[2 * n + 1], p[2 * n + 2]
        lh = np.exp(mu + home + at[h] + de[a])
        la = np.exp(mu + at[a] + de[h])
        alfa = np.exp(log_alfa)
        ll_h, gh, ah = _ll_y_derivadas(x, lh, alfa)
        ll_a, ga, aa = _ll_y_derivadas(y, la, alfa)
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

    ajustar.ultimo_objetivo = (objetivo, 2 * n + 3)  # para comprobar el gradiente en los tests
    p0 = np.zeros(2 * n + 3)
    p0[2 * n] = np.log(max((x.mean() + y.mean()) / 2, 0.2))
    p0[2 * n + 1] = 0.25
    p0[2 * n + 2] = np.log(0.05)
    # α mínimo 1e-4: prácticamente Poisson (el fútbol apenas tiene sobredispersión una vez se modela al rival)
    limites = [(None, None)] * (2 * n + 2) + [(np.log(1e-4), np.log(2.0))]
    res = minimize(objetivo, p0, jac=True, method="L-BFGS-B", bounds=limites)
    p = res.x
    at, de = p[:n] - p[:n].mean(), p[n:2 * n] - p[n:2 * n].mean()
    return BinomialNegativa({e: float(at[i]) for e, i in idx.items()}, {e: float(de[i]) for e, i in idx.items()},
                            float(p[2 * n + 1]), float(p[2 * n] + p[:n].mean() + p[n:2 * n].mean()),
                            float(np.exp(p[2 * n + 2])))
