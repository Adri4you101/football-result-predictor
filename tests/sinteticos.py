"""Partidos simulados con parámetros conocidos, para tests."""
from datetime import date, timedelta

import numpy as np
import pandas as pd

EQUIPOS = ["Fuerte", "B", "C", "D", "E", "Debil"]
ATAQUE = [0.45, 0.2, 0.0, 0.0, -0.2, -0.45]
DEFENSA = [-0.4, -0.2, 0.0, 0.05, 0.2, 0.35]  # positivo = encaja más


def simular(seed=42, temporadas=3, inicio=date(2023, 8, 1)):
    rng = np.random.default_rng(seed)
    filas, dia = [], inicio
    for _ in range(temporadas):
        for i, h in enumerate(EQUIPOS):
            for j, a in enumerate(EQUIPOS):
                if i == j:
                    continue
                lh = np.exp(0.1 + 0.3 + ATAQUE[i] + DEFENSA[j])
                la = np.exp(0.1 + ATAQUE[j] + DEFENSA[i])
                filas.append((dia, h, a, int(rng.poisson(lh)), int(rng.poisson(la))))
                dia += timedelta(days=3)
    df = pd.DataFrame(filas, columns=["fecha", "local", "visitante", "goles_local", "goles_visitante"])
    for c in ("cuota_1", "cuota_x", "cuota_2"):
        df[c] = np.nan
    return df
