"""Probabilidades implícitas de las cuotas y mezcla con la matriz del modelo."""
import math

import numpy as np

Prob1X2 = tuple[float, float, float]


def prob_implicitas(c1, cx, c2) -> Prob1X2 | None:
    cuotas = (c1, cx, c2)
    if any(c is None or (isinstance(c, float) and math.isnan(c)) or c <= 1.0 for c in cuotas):
        return None
    inversas = [1.0 / c for c in cuotas]
    total = sum(inversas)  # margen de la casa repartido en proporción
    return tuple(i / total for i in inversas)


def _mascaras(n: int):
    i, j = np.indices((n, n))
    return i > j, i == j, i < j


def prob_1x2(matriz: np.ndarray) -> Prob1X2:
    return tuple(float(matriz[m].sum()) for m in _mascaras(matriz.shape[0]))


def mezclar(matriz: np.ndarray, p_mercado: Prob1X2 | None, peso_modelo: float) -> np.ndarray:
    if p_mercado is None:
        return matriz
    p_modelo = prob_1x2(matriz)
    salida = matriz.copy()
    for mascara, pm, pk in zip(_mascaras(matriz.shape[0]), p_modelo, p_mercado):
        objetivo = peso_modelo * pm + (1 - peso_modelo) * pk
        if pm > 0:
            salida[mascara] *= objetivo / pm
    return salida / salida.sum()


# ------------------------------------------------- cuotas de goles y riesgo de empate
# Niveles de riesgo de empate (P(empate) de la mezcla a 90'), de docs/investigacion/EMPATES.md:
# en LaLiga 2024/25-2026/27 los empates reales fueron 10,7% / 27,5% / 32,5%.
UMBRALES_EMPATE = (0.23, 0.28)


def nivel_empate(p_empate: float) -> str:
    bajo, alto = UMBRALES_EMPATE
    return "bajo" if p_empate < bajo else "medio" if p_empate < alto else "alto"


def prob_mas25(c_mas, c_menos) -> float | None:
    """P(más de 2,5 goles) sin el margen de la casa."""
    if any(c is None or (isinstance(c, float) and math.isnan(c)) or c <= 1.0 for c in (c_mas, c_menos)):
        return None
    a, b = 1 / c_mas, 1 / c_menos
    return a / (a + b)


def matriz_mercado_goles(p_1x2: Prob1X2 | None, p_mas25: float | None) -> np.ndarray | None:
    """Dixon-Coles cuyos P(1), P(2) y P(más de 2,5) coinciden con los del mercado (modelo «en prueba»,
    ver docs/investigacion/MODELOS.md). None si faltan cuotas."""
    from scipy.optimize import least_squares

    from frp.modelo.dixon_coles import matriz

    if p_1x2 is None or p_mas25 is None:
        return None
    i, j = np.indices((11, 11))
    objetivo = np.array([p_1x2[0], p_1x2[2], p_mas25])

    def residuo(x):
        m = matriz(math.exp(x[0]), math.exp(x[1]), x[2])
        return np.array([m[i > j].sum(), m[i < j].sum(), m[(i + j) > 2].sum()]) - objetivo

    r = least_squares(residuo, x0=[math.log(1.5), math.log(1.1), 0.0],
                      bounds=([-3, -3, -0.25], [2, 2, 0.25]), xtol=1e-10, ftol=1e-10)
    return matriz(math.exp(r.x[0]), math.exp(r.x[1]), r.x[2])
