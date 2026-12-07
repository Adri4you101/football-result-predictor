"""Modelo Dixon-Coles (1997) con ponderación temporal y penalización L2.

λ_local     = exp(media + ventaja_local + ataque[local] + defensa[visitante])
λ_visitante = exp(media + ataque[visitante] + defensa[local])
(defensa positiva = encaja más). Corrección τ en 0-0, 1-0, 0-1 y 1-1.
"""
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import poisson

RHO_LIMITE = 0.25


@dataclass
class ModeloDC:
    ataque: dict[str, float]
    defensa: dict[str, float]
    ventaja_local: float
    rho: float
    media: float


def _tau_y_derivadas(x, y, lh, la, rho):
    tau = np.ones_like(lh)
    d_lh = np.zeros_like(lh)  # d log τ / d log λh
    d_la = np.zeros_like(lh)
    d_rho = np.zeros_like(lh)
    m = (x == 0) & (y == 0)
    tau[m] = 1 - lh[m] * la[m] * rho
    d_lh[m] = d_la[m] = -lh[m] * la[m] * rho / tau[m]
    d_rho[m] = -lh[m] * la[m] / tau[m]
    m = (x == 0) & (y == 1)
    tau[m] = 1 + lh[m] * rho
    d_lh[m] = lh[m] * rho / tau[m]
    d_rho[m] = lh[m] / tau[m]
    m = (x == 1) & (y == 0)
    tau[m] = 1 + la[m] * rho
    d_la[m] = la[m] * rho / tau[m]
    d_rho[m] = la[m] / tau[m]
    m = (x == 1) & (y == 1)
    tau[m] = 1 - rho
    d_rho[m] = -1 / tau[m]
    return tau, d_lh, d_la, d_rho


def ajustar(partidos: pd.DataFrame, fecha_ref: date, xi: float = 0.0019, ridge: float = 2.0) -> ModeloDC:
    df = partidos[pd.to_datetime(partidos["fecha"]) < pd.Timestamp(fecha_ref)]
    if df.empty:
        raise ValueError("No hay partidos anteriores a fecha_ref para ajustar el modelo")
    equipos = sorted(set(df["local"]) | set(df["visitante"]))
    idx = {e: i for i, e in enumerate(equipos)}
    n = len(equipos)
    h = df["local"].map(idx).to_numpy()
    a = df["visitante"].map(idx).to_numpy()
    x = df["goles_local"].to_numpy(dtype=float)
    y = df["goles_visitante"].to_numpy(dtype=float)
    dias = (pd.Timestamp(fecha_ref) - pd.to_datetime(df["fecha"])).dt.days.to_numpy(dtype=float)
    w = np.exp(-xi * dias)

    def objetivo(p):
        at, de, mu, home, rho = p[:n], p[n:2 * n], p[2 * n], p[2 * n + 1], p[2 * n + 2]
        lh = np.exp(mu + home + at[h] + de[a])
        la = np.exp(mu + at[a] + de[h])
        tau, t_lh, t_la, t_rho = _tau_y_derivadas(x, y, lh, la, rho)
        ll = w * (x * np.log(lh) - lh + y * np.log(la) - la + np.log(np.maximum(tau, 1e-10)))
        g_lh = w * (x - lh + t_lh)
        g_la = w * (y - la + t_la)
        grad = np.zeros_like(p)
        grad[:n] = np.bincount(h, g_lh, n) + np.bincount(a, g_la, n)
        grad[n:2 * n] = np.bincount(a, g_lh, n) + np.bincount(h, g_la, n)
        grad[2 * n] = g_lh.sum() + g_la.sum()
        grad[2 * n + 1] = g_lh.sum()
        grad[2 * n + 2] = (w * t_rho).sum()
        f = -ll.sum() + ridge * (at @ at + de @ de)
        grad = -grad
        grad[:n] += 2 * ridge * at
        grad[n:2 * n] += 2 * ridge * de
        return f, grad

    p0 = np.zeros(2 * n + 3)
    p0[2 * n] = np.log(max((x.mean() + y.mean()) / 2, 0.1))
    p0[2 * n + 1] = 0.25
    limites = [(None, None)] * (2 * n + 2) + [(-RHO_LIMITE, RHO_LIMITE)]
    res = minimize(objetivo, p0, jac=True, method="L-BFGS-B", bounds=limites)
    if not res.success:
        raise RuntimeError(f"Dixon-Coles no converge: {res.message}")
    p = res.x
    at, de = p[:n] - p[:n].mean(), p[n:2 * n] - p[n:2 * n].mean()
    mu = p[2 * n] + p[:n].mean() + p[n:2 * n].mean()
    return ModeloDC(
        ataque={e: float(at[i]) for e, i in idx.items()},
        defensa={e: float(de[i]) for e, i in idx.items()},
        ventaja_local=float(p[2 * n + 1]),
        rho=float(p[2 * n + 2]),
        media=float(mu),
    )


def lambdas(modelo: ModeloDC, local: str, visitante: str) -> tuple[float, float]:
    at, de = modelo.ataque, modelo.defensa
    lh = np.exp(modelo.media + modelo.ventaja_local + at.get(local, 0.0) + de.get(visitante, 0.0))
    la = np.exp(modelo.media + at.get(visitante, 0.0) + de.get(local, 0.0))
    return float(lh), float(la)


def matriz(lambda_local: float, lambda_visitante: float, rho: float, max_goles: int = 10) -> np.ndarray:
    g = np.arange(max_goles + 1)
    m = np.outer(poisson.pmf(g, lambda_local), poisson.pmf(g, lambda_visitante))
    m[0, 0] *= 1 - lambda_local * lambda_visitante * rho
    m[0, 1] *= 1 + lambda_local * rho
    m[1, 0] *= 1 + lambda_visitante * rho
    m[1, 1] *= 1 - rho
    m = np.clip(m, 0, None)
    return m / m.sum()
