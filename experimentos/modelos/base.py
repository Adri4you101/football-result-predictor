"""Línea base: Poisson independiente con los goles medios de local y de visitante de la liga."""
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

from experimentos.modelos.comun import anteriores, matriz_poisson, pesos_temporales


@dataclass
class TasaMedia:
    media_local: float
    media_visitante: float

    def lambdas(self, local: str, visitante: str) -> tuple[float, float]:
        return self.media_local, self.media_visitante

    def matriz(self, fila) -> np.ndarray:
        return matriz_poisson(self.media_local, self.media_visitante)


def ajustar(partidos: pd.DataFrame, fecha_ref: date, xi: float = 0.0019) -> TasaMedia:
    df = anteriores(partidos, fecha_ref)
    w = pesos_temporales(df["fecha"], fecha_ref, xi)
    return TasaMedia(float(np.average(df["goles_local"], weights=w)),
                     float(np.average(df["goles_visitante"], weights=w)))
