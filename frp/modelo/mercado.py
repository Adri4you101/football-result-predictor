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
