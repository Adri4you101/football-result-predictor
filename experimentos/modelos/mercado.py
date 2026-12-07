"""Modelos que solo usan las cuotas previas (las medias `Avg` de co.uk, también en fixtures.csv).

- 1X2 sobre una forma: reescala por bloques (local/empate/visitante) una matriz de forma, como
  frp.modelo.mercado.mezclar con peso 0.
- 1X2 + más/menos 2,5: busca (λ local, λ visitante, ρ) de un Dixon-Coles que reproduce exactamente
  P(1), P(2) y P(más de 2,5) del mercado. Así el mercado decide también cuántos goles se esperan.
"""
import math

import numpy as np
from scipy.optimize import least_squares

from experimentos.modelos.comun import matriz_poisson
from frp.modelo.mercado import mezclar, prob_1x2, prob_implicitas


def _valida(c) -> bool:
    return c is not None and not (isinstance(c, float) and math.isnan(c)) and c > 1.0


def prob_mas25(c_mas, c_menos) -> float | None:
    if not (_valida(c_mas) and _valida(c_menos)):
        return None
    a, b = 1 / c_mas, 1 / c_menos
    return a / (a + b)


def p1x2(fila):
    return prob_implicitas(fila.cuota_1, fila.cuota_x, fila.cuota_2)


def matriz_1x2(forma: np.ndarray, fila) -> np.ndarray:
    """Probabilidades 1X2 del mercado repartidas con la forma de `forma`."""
    return mezclar(forma, p1x2(fila), 0.0)


_I, _J = np.indices((11, 11))
_MAS = (_I + _J) > 2


def _resumen(m):
    return np.array([m[_I > _J].sum(), m[_I < _J].sum(), m[_MAS].sum()])


def matriz_goles(fila, inicial=(1.5, 1.1)) -> np.ndarray | None:
    """Dixon-Coles cuyo (P1, P2, P>2,5) coincide con el del mercado. None si faltan cuotas."""
    p = p1x2(fila)
    pm = prob_mas25(fila.cuota_mas25, fila.cuota_menos25)
    if p is None or pm is None:
        return None
    objetivo = np.array([p[0], p[2], pm])

    def resid(x):
        return _resumen(matriz_poisson(math.exp(x[0]), math.exp(x[1]), x[2])) - objetivo

    r = least_squares(resid, x0=[math.log(inicial[0]), math.log(inicial[1]), 0.0],
                      bounds=([-3, -3, -0.25], [2, 2, 0.25]), xtol=1e-10, ftol=1e-10)
    return matriz_poisson(math.exp(r.x[0]), math.exp(r.x[1]), r.x[2])


def mezcla_lineal(a: np.ndarray, b: np.ndarray | None, peso_a: float) -> np.ndarray:
    """Pool lineal de dos matrices completas (si falta b, se queda a)."""
    if b is None:
        return a
    m = peso_a * a + (1 - peso_a) * b
    return m / m.sum()


__all__ = ["matriz_1x2", "matriz_goles", "mezcla_lineal", "mezclar", "prob_1x2", "p1x2"]
