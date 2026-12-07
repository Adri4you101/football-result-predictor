import numpy as np
import pytest

from frp.kicktipp import mejor_pronostico, puntos, puntos_esperados


@pytest.mark.parametrize(
    "pred,real,esperado",
    [
        ((2, 1), (2, 1), 6),
        ((2, 1), (3, 2), 3),
        ((2, 1), (1, 0), 3),
        ((2, 1), (2, 0), 2),
        ((2, 1), (1, 2), 0),
        ((1, 1), (1, 1), 6),
        ((1, 1), (0, 0), 3),
        ((1, 1), (1, 0), 0),
        ((0, 2), (1, 3), 3),
    ],
)
def test_puntos_tabla(pred, real, esperado):
    assert puntos(pred, real) == esperado


def _matriz_ejemplo():
    m = np.zeros((11, 11))
    m[1, 1] = 0.20
    for i, j in [(1, 0), (2, 1), (2, 0), (3, 1), (3, 0)]:
        m[i, j] = 0.16
    return m


def test_mejor_no_es_el_mas_probable():
    m = _matriz_ejemplo()
    pred, ep = mejor_pronostico(m)
    assert pred == (1, 0)  # empate a 2,40 con (2,1),(2,0),(3,1): gana el de menos goles
    assert ep == pytest.approx(2.40)
    assert puntos_esperados((1, 1), m) == pytest.approx(1.20)
