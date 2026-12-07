"""SARIMAX sobre las series de goles de cada equipo (statsmodels).

Por equipo, dos series en orden cronológico de sus partidos de liga anteriores (las últimas
VENTANA): goles a favor y goles en contra, con la variable exógena «juega en casa». Modelo
ARX(1) con constante (SARIMAX(1,0,0), sin componente estacional: una temporada de 38 partidos no
tiene estacionalidad útil y con tan pocos datos un ARMA mayor no converge de forma estable).

λ local = media(previsión de goles a favor del local en casa, previsión de goles en contra del
visitante fuera); λ visitante, al revés. Goles independientes (Poisson). Equipos con menos de
MIN_PARTIDOS partidos (recién ascendidos) usan los goles medios de la liga.
"""
import warnings
from dataclasses import dataclass, field
from datetime import date

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

from experimentos.modelos import base
from experimentos.modelos.comun import anteriores, matriz_poisson

VENTANA = 76  # dos temporadas
MIN_PARTIDOS = 15
LIMITES = (0.2, 4.0)


def _prevision(serie: np.ndarray, casa: np.ndarray) -> tuple[float, float]:
    """Previsión a un paso si el siguiente partido es en casa y si es fuera."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = SARIMAX(serie, exog=casa.reshape(-1, 1), order=(1, 0, 0), trend="c").fit(disp=False)
        en_casa = float(res.forecast(1, exog=np.array([[1.0]]))[0])
        fuera = float(res.forecast(1, exog=np.array([[0.0]]))[0])
    return en_casa, fuera


@dataclass
class Sarimax:
    media_local: float
    media_visitante: float
    # equipo -> (a favor en casa, a favor fuera, en contra en casa, en contra fuera)
    previsiones: dict[str, tuple[float, float, float, float]] = field(default_factory=dict)

    def lambdas(self, local: str, visitante: str) -> tuple[float, float]:
        ml, mv = self.media_local, self.media_visitante
        pl = self.previsiones.get(local, (ml, mv, mv, ml))
        pv = self.previsiones.get(visitante, (ml, mv, mv, ml))
        lh = np.clip((pl[0] + pv[3]) / 2, *LIMITES)
        la = np.clip((pv[1] + pl[2]) / 2, *LIMITES)
        return float(lh), float(la)

    def matriz(self, fila) -> np.ndarray:
        return matriz_poisson(*self.lambdas(fila.local, fila.visitante))


def ajustar(partidos: pd.DataFrame, fecha_ref: date, equipos: set[str] | None = None) -> Sarimax:
    """`equipos`: solo ajusta esos (los que juegan la semana); por defecto, todos los del último año."""
    df = anteriores(partidos, fecha_ref)
    tasa = base.ajustar(partidos, fecha_ref)
    modelo = Sarimax(tasa.media_local, tasa.media_visitante)
    if equipos is None:
        reciente = df[pd.to_datetime(df["fecha"]) >= pd.Timestamp(fecha_ref) - pd.Timedelta(days=365)]
        equipos = set(reciente["local"]) | set(reciente["visitante"])
    for e in sorted(equipos):
        en_casa = df[df["local"] == e]
        fuera = df[df["visitante"] == e]
        serie = pd.concat([
            pd.DataFrame({"fecha": en_casa["fecha"], "gf": en_casa["goles_local"], "gc": en_casa["goles_visitante"], "casa": 1.0}),
            pd.DataFrame({"fecha": fuera["fecha"], "gf": fuera["goles_visitante"], "gc": fuera["goles_local"], "casa": 0.0}),
        ]).sort_values("fecha", kind="stable").tail(VENTANA)
        if len(serie) < MIN_PARTIDOS:
            continue
        casa = serie["casa"].to_numpy()
        gf = _prevision(serie["gf"].to_numpy(dtype=float), casa)
        gc = _prevision(serie["gc"].to_numpy(dtype=float), casa)
        modelo.previsiones[e] = (gf[0], gf[1], gc[0], gc[1])
    return modelo
