"""Dixon-Coles de producción (frp.modelo.dixon_coles), envuelto con la interfaz de la comparativa."""
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

from frp.modelo import dixon_coles as dc


@dataclass
class DixonColes:
    modelo: dc.ModeloDC

    def lambdas(self, local: str, visitante: str) -> tuple[float, float]:
        return dc.lambdas(self.modelo, local, visitante)

    def matriz(self, fila) -> np.ndarray:
        return dc.matriz(*self.lambdas(fila.local, fila.visitante), self.modelo.rho)


def ajustar(partidos: pd.DataFrame, fecha_ref: date, xi: float = 0.0019, ridge: float = 2.0) -> DixonColes:
    return DixonColes(dc.ajustar(partidos, fecha_ref=fecha_ref, xi=xi, ridge=ridge))
