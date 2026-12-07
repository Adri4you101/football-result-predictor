"""Modelo Dixon-Coles (1997) con ponderación temporal y penalización L2.

λ_local     = exp(media + nivel[comp] + ventaja_local·(no neutral) + ataque[local] + defensa[visitante])
λ_visitante = exp(media + nivel[comp] + ataque[visitante] + defensa[local])
(defensa positiva = encaja más; nivel[LaLiga] = 0). Corrección τ en 0-0, 1-0, 0-1 y 1-1.
"""
from dataclasses import dataclass, field
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import poisson

RHO_LIMITE = 0.25
TOLERANCIA_GRADIENTE = 1e-2
COMPETICION_BASE = "LaLiga"
# Equipo de Copa sin historial = categoría inferior: (ataque, defensa) por debajo de la media de Primera.
PRIOR_INFERIOR = (-0.4, 0.4)


@dataclass
class ModeloDC:
    ataque: dict[str, float]
    defensa: dict[str, float]
    ventaja_local: float
    rho: float
    media: float
    nivel: dict[str, float] = field(default_factory=lambda: {COMPETICION_BASE: 0.0})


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
    if "competicion" in df:
        # Partidos de Copa entre dos equipos que no son de Primera ni de Champions: no dicen nada de cómo
        # rendirán contra uno de Primera y, con goleadas en rondas previas, inflan a los modestos.
        comp = df["competicion"].fillna(COMPETICION_BASE)
        primera = comp.isin([COMPETICION_BASE, "Champions"])
        conocidos = set(df.loc[primera, "local"]) | set(df.loc[primera, "visitante"])
        # el filtro es solo para la Copa: las ligas extranjeras se quedan enteras
        df = df[(comp != "Copa") | df["local"].isin(conocidos) | df["visitante"].isin(conocidos)]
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
    comp_col = df["competicion"].fillna(COMPETICION_BASE) if "competicion" in df else pd.Series(COMPETICION_BASE, index=df.index)
    otras = sorted(set(comp_col) - {COMPETICION_BASE})
    cidx = comp_col.map({c: i for i, c in enumerate(otras)}).fillna(-1).astype(int).to_numpy()
    nc = len(otras)
    casa = (1.0 - df["neutral"].fillna(False).astype(float).to_numpy()) if "neutral" in df else np.ones(len(df))
    con_nivel = cidx >= 0
    # Equipos que solo aparecen en Copa (categorías inferiores): la penalización L2 los atrae hacia
    # PRIOR_INFERIOR en vez de hacia la media, para que dos victorias contra otros modestos no los
    # pongan por encima de un equipo de Primera.
    # (equipos que solo aparecen en la Copa; los de ligas extranjeras no son "inferiores")
    de_primera = set(df.loc[comp_col != "Copa", "local"]) | set(df.loc[comp_col != "Copa", "visitante"])
    obj_at = np.array([0.0 if e in de_primera else PRIOR_INFERIOR[0] for e in equipos])
    obj_de = np.array([0.0 if e in de_primera else PRIOR_INFERIOR[1] for e in equipos])

    def objetivo(p):
        at, de, mu, home, rho = p[:n], p[n:2 * n], p[2 * n], p[2 * n + 1], p[2 * n + 2]
        niv = np.where(con_nivel, p[2 * n + 3:][np.maximum(cidx, 0)] if nc else 0.0, 0.0)
        eta_h = mu + niv + home * casa + at[h] + de[a]
        eta_a = mu + niv + at[a] + de[h]
        lh, la = np.exp(eta_h), np.exp(eta_a)
        tau, t_lh, t_la, t_rho = _tau_y_derivadas(x, y, lh, la, rho)
        ll = w * (x * eta_h - lh + y * eta_a - la + np.log(np.maximum(tau, 1e-10)))  # log λ = η: sin log(0)
        g_lh = w * (x - lh + t_lh)
        g_la = w * (y - la + t_la)
        grad = np.zeros_like(p)
        grad[:n] = np.bincount(h, g_lh, n) + np.bincount(a, g_la, n)
        grad[n:2 * n] = np.bincount(a, g_lh, n) + np.bincount(h, g_la, n)
        grad[2 * n] = g_lh.sum() + g_la.sum()
        grad[2 * n + 1] = (g_lh * casa).sum()
        grad[2 * n + 2] = (w * t_rho).sum()
        if nc:
            grad[2 * n + 3:] = np.bincount(cidx[con_nivel], (g_lh + g_la)[con_nivel], nc)
        da, dd = at - obj_at, de - obj_de
        f = -ll.sum() + ridge * (da @ da + dd @ dd)
        grad = -grad
        grad[:n] += 2 * ridge * da
        grad[n:2 * n] += 2 * ridge * dd
        return f, grad

    p0 = np.zeros(2 * n + 3 + nc)
    p0[:n], p0[n:2 * n] = obj_at, obj_de
    p0[2 * n] = np.log(max((x.mean() + y.mean()) / 2, 0.1))
    p0[2 * n + 1] = 0.25
    limites = [(None, None)] * (2 * n + 2) + [(-RHO_LIMITE, RHO_LIMITE)] + [(None, None)] * nc
    res = minimize(objetivo, p0, jac=True, method="L-BFGS-B", bounds=limites)
    # L-BFGS-B a veces para con ABNORMAL_TERMINATION_IN_LNSRCH ya en el óptimo: se acepta si el gradiente es pequeño
    cerca_del_optimo = np.all(np.isfinite(res.x)) and np.max(np.abs(res.jac)) <= TOLERANCIA_GRADIENTE
    if not np.all(np.isfinite(res.x)) or (not res.success and not cerca_del_optimo):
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
        nivel={COMPETICION_BASE: 0.0, **{c: float(p[2 * n + 3 + i]) for i, c in enumerate(otras)}},
    )


def _fuerza(modelo: ModeloDC, equipo: str, competicion: str) -> tuple[float, float]:
    if equipo in modelo.ataque:
        return modelo.ataque[equipo], modelo.defensa[equipo]
    return PRIOR_INFERIOR if competicion == "Copa" else (0.0, 0.0)


def lambdas(modelo: ModeloDC, local: str, visitante: str, competicion: str = COMPETICION_BASE,
            neutral: bool = False) -> tuple[float, float]:
    at_l, de_l = _fuerza(modelo, local, competicion)
    at_v, de_v = _fuerza(modelo, visitante, competicion)
    base = modelo.media + modelo.nivel.get(competicion, 0.0)
    lh = np.exp(base + (0.0 if neutral else modelo.ventaja_local) + at_l + de_v)
    la = np.exp(base + at_v + de_l)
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
