"""Reglas de puntos de la porra de Kicktipp y elección del mejor pronóstico.

Victoria: 2 tendencia, 3 diferencia de goles, 6 exacto.
Empate:   3 tendencia, 6 exacto.
"""
import numpy as np

Marcador = tuple[int, int]


def _signo(m: Marcador) -> int:
    return (m[0] > m[1]) - (m[0] < m[1])


def puntos(pred: Marcador, real: Marcador) -> int:
    if pred == real:
        return 6
    if _signo(pred) != _signo(real):
        return 0
    if _signo(real) == 0:
        return 3
    if pred[0] - pred[1] == real[0] - real[1]:
        return 3
    return 2


def _tabla_puntos(pred: Marcador, n: int) -> np.ndarray:
    t = np.empty((n, n))
    for i in range(n):
        for j in range(n):
            t[i, j] = puntos(pred, (i, j))
    return t


def puntos_esperados(pred: Marcador, matriz: np.ndarray) -> float:
    return float((_tabla_puntos(pred, matriz.shape[0]) * matriz).sum())


def mejor_pronostico(matriz: np.ndarray, max_goles: int = 5) -> tuple[Marcador, float]:
    """Máximos puntos esperados. Desempate: mayor probabilidad, menos goles totales, menos goles del local."""
    candidatos = []
    for i in range(max_goles + 1):
        for j in range(max_goles + 1):
            ep = round(puntos_esperados((i, j), matriz), 9)
            candidatos.append((-ep, -round(float(matriz[i, j]), 12), i + j, i, (i, j), ep))
    mejor = min(candidatos)
    return mejor[4], mejor[5]
