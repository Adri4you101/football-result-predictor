"""Piezas comunes de la comparativa: carga de datos con cuotas de goles, matrices y métricas."""
import math
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import poisson

from frp.datos.couk import _fecha, extraer_cuotas, leer_csv_couk
from frp.equipos import normalizar
from frp.kicktipp import puntos

RAIZ = Path(__file__).resolve().parents[2]
MAX_GOLES = 10  # matrices 11x11, como frp.modelo.dixon_coles.matriz


def cargar(rutas: list[Path] | None = None) -> pd.DataFrame:
    """Como frp.datos.couk.cargar_partidos, más las cuotas medias de más/menos de 2,5 goles (Avg>2.5)."""
    rutas = rutas or sorted((RAIZ / "data/raw").glob("SP1_*.csv"))
    partes = []
    for ruta in rutas:
        df = leer_csv_couk(Path(ruta).read_bytes()).dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
        if df.empty:
            continue
        p = pd.DataFrame({
            "fecha": df["Date"].map(_fecha),
            "local": df["HomeTeam"].map(normalizar),
            "visitante": df["AwayTeam"].map(normalizar),
            "goles_local": df["FTHG"].astype(int),
            "goles_visitante": df["FTAG"].astype(int),
        })
        ou = pd.DataFrame(index=df.index)
        for col, nombres in (("cuota_mas25", ("Avg>2.5", "B365>2.5")), ("cuota_menos25", ("Avg<2.5", "B365<2.5"))):
            serie = pd.Series(np.nan, index=df.index)
            for n in nombres:
                if n in df:
                    serie = serie.fillna(pd.to_numeric(df[n], errors="coerce"))
            ou[col] = serie
        partes.append(pd.concat([p, extraer_cuotas(df), ou], axis=1))
    return pd.concat(partes, ignore_index=True).sort_values("fecha", kind="stable").reset_index(drop=True)


def lunes(d: date) -> date:
    return d - timedelta(days=d.weekday())


def temporada(d: date) -> str:
    """'2025/26' para un partido de julio de 2025 a junio de 2026."""
    a = d.year if d.month >= 7 else d.year - 1
    return f"{a}/{str(a + 1)[2:]}"


def matriz_poisson(lh: float, la: float, rho: float = 0.0) -> np.ndarray:
    g = np.arange(MAX_GOLES + 1)
    m = np.outer(poisson.pmf(g, lh), poisson.pmf(g, la))
    if rho:
        m[0, 0] *= 1 - lh * la * rho
        m[0, 1] *= 1 + lh * rho
        m[1, 0] *= 1 + la * rho
        m[1, 1] *= 1 - rho
        m = np.clip(m, 0, None)
    return m / m.sum()


def pesos_temporales(fechas: pd.Series, fecha_ref: date, xi: float) -> np.ndarray:
    dias = (pd.Timestamp(fecha_ref) - pd.to_datetime(fechas)).dt.days.to_numpy(dtype=float)
    return np.exp(-xi * dias)


def anteriores(partidos: pd.DataFrame, fecha_ref: date) -> pd.DataFrame:
    """Solo partidos jugados antes de fecha_ref (el lunes de la semana a predecir)."""
    return partidos[pd.to_datetime(partidos["fecha"]) < pd.Timestamp(fecha_ref)]


# --- métricas -------------------------------------------------------------

def signo(m) -> int:
    return int(m[0] > m[1]) - int(m[0] < m[1])


def indice_1x2(m) -> int:
    return {1: 0, 0: 1, -1: 2}[signo(m)]


def rps(p1x2, real) -> float:
    """Ranked probability score de 3 categorías ordenadas (1, X, 2). Menor es mejor."""
    o = np.zeros(3)
    o[indice_1x2(real)] = 1.0
    return float(((np.cumsum(p1x2)[:2] - np.cumsum(o)[:2]) ** 2).sum() / 2)


def log_loss(p1x2, real) -> float:
    return -math.log(max(p1x2[indice_1x2(real)], 1e-12))


def puntos_por_partido(picks, reales) -> np.ndarray:
    return np.array([puntos((int(p[0]), int(p[1])), (int(r[0]), int(r[1]))) for p, r in zip(picks, reales)], dtype=float)


def bootstrap_ic(valores: np.ndarray, n: int = 5000, semilla: int = 0, nivel: float = 0.95):
    """Intervalo percentil de la media remuestreando partidos."""
    rng = np.random.default_rng(semilla)
    idx = rng.integers(0, len(valores), size=(n, len(valores)))
    medias = valores[idx].mean(axis=1)
    a = (1 - nivel) / 2
    return float(np.quantile(medias, a)), float(np.quantile(medias, 1 - a))
