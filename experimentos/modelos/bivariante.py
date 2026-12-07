"""Poisson bivariante (Karlis y Ntzoufras, 2003) con ponderación temporal y penalización L2.

X = X1 + X3, Y = X2 + X3 con Xk ~ Poisson(λk) independientes:
  λ1 = exp(media + ventaja_local + ataque[local] + defensa[visitante])
  λ2 = exp(media + ataque[visitante] + defensa[local])
  λ3 = exp(c) (covarianza común; correlación positiva entre los goles de los dos equipos)
P(x, y) = e^-(λ1+λ2+λ3) Σ_k λ1^(x-k) λ2^(y-k) λ3^k / ((x-k)! (y-k)! k!)
"""
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln

from experimentos.modelos.comun import MAX_GOLES, anteriores, pesos_temporales


def _terminos(x, y, l1, l2, l3):
    """log de cada término k del sumatorio (−inf si k > min(x, y)); forma (partidos, K)."""
    k = np.arange(MAX_GOLES + 1)[None, :]
    xk, yk = x[:, None] - k, y[:, None] - k
    ok = (xk >= 0) & (yk >= 0)
    xk, yk = np.where(ok, xk, 0), np.where(ok, yk, 0)
    t = (xk * np.log(l1)[:, None] + yk * np.log(l2)[:, None] + k * np.log(l3)[:, None]
         - gammaln(xk + 1) - gammaln(yk + 1) - gammaln(k + 1))
    return np.where(ok, t, -np.inf), xk, yk, k


@dataclass
class Bivariante:
    ataque: dict[str, float]
    defensa: dict[str, float]
    ventaja_local: float
    media: float
    lambda3: float

    def lambdas(self, local: str, visitante: str) -> tuple[float, float]:
        """(λ1, λ2): las medias de goles son λ1+λ3 y λ2+λ3."""
        l1 = np.exp(self.media + self.ventaja_local + self.ataque.get(local, 0.0) + self.defensa.get(visitante, 0.0))
        l2 = np.exp(self.media + self.ataque.get(visitante, 0.0) + self.defensa.get(local, 0.0))
        return float(l1), float(l2)

    def matriz(self, fila) -> np.ndarray:
        l1, l2 = self.lambdas(fila.local, fila.visitante)
        g = np.arange(MAX_GOLES + 1)
        x, y = np.repeat(g, len(g)), np.tile(g, len(g))
        n = len(x)
        t, *_ = _terminos(x, y, np.full(n, l1), np.full(n, l2), np.full(n, self.lambda3))
        m = np.exp(np.logaddexp.reduce(t, axis=1) - (l1 + l2 + self.lambda3)).reshape(len(g), len(g))
        return m / m.sum()


def ajustar(partidos: pd.DataFrame, fecha_ref: date, xi: float = 0.0019, ridge: float = 2.0) -> Bivariante:
    df = anteriores(partidos, fecha_ref)
    equipos = sorted(set(df["local"]) | set(df["visitante"]))
    idx = {e: i for i, e in enumerate(equipos)}
    n = len(equipos)
    h = df["local"].map(idx).to_numpy()
    a = df["visitante"].map(idx).to_numpy()
    x = np.minimum(df["goles_local"].to_numpy(), MAX_GOLES)
    y = np.minimum(df["goles_visitante"].to_numpy(), MAX_GOLES)
    w = pesos_temporales(df["fecha"], fecha_ref, xi)

    def objetivo(p):
        at, de, mu, home, c = p[:n], p[n:2 * n], p[2 * n], p[2 * n + 1], p[2 * n + 2]
        l1 = np.exp(mu + home + at[h] + de[a])
        l2 = np.exp(mu + at[a] + de[h])
        l3 = np.full_like(l1, np.exp(c))
        t, xk, yk, k = _terminos(x, y, l1, l2, l3)
        log_s = np.logaddexp.reduce(t, axis=1)
        q = np.exp(t - log_s[:, None])  # peso de cada término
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

    ajustar.ultimo_objetivo = (objetivo, 2 * n + 3)  # para comprobar el gradiente en los tests
    p0 = np.zeros(2 * n + 3)
    p0[2 * n] = np.log(max(min(x.mean(), y.mean()), 0.2))
    p0[2 * n + 1] = 0.25
    p0[2 * n + 2] = np.log(0.1)
    limites = [(None, None)] * (2 * n + 2) + [(np.log(1e-4), np.log(1.0))]
    res = minimize(objetivo, p0, jac=True, method="L-BFGS-B", bounds=limites)
    p = res.x
    at, de = p[:n] - p[:n].mean(), p[n:2 * n] - p[n:2 * n].mean()
    return Bivariante({e: float(at[i]) for e, i in idx.items()}, {e: float(de[i]) for e, i in idx.items()},
                      float(p[2 * n + 1]), float(p[2 * n] + p[:n].mean() + p[n:2 * n].mean()), float(np.exp(p[2 * n + 2])))
