import numpy as np
import pytest

from frp.modelo.dixon_coles import matriz
from frp.modelo.eliminatoria import diferencia_prorroga, matriz_final


def _empates(m):
    return float(np.trace(m))


def test_fase_liga_identidad():
    m90 = matriz(1.5, 1.1, -0.05)
    out = matriz_final(m90, 1.5, 1.1, None)
    assert out.shape == (16, 16)
    assert np.allclose(out[:11, :11], m90) and out.sum() == pytest.approx(1.0)


def test_partido_unico_sin_empates():
    m90 = matriz(1.3, 1.2, -0.05)
    out = matriz_final(m90, 1.3, 1.2, 0)
    assert _empates(out) == pytest.approx(0.0, abs=1e-8)  # solo el borde 15-15 por truncado
    assert out.sum() == pytest.approx(1.0)
    # una victoria a 90' conserva su masa y además recibe la de prórrogas (0-0 + 2-0 en la prórroga)
    assert out[2, 0] > m90[2, 0]


def test_ejemplo_kicktipp():
    m90 = np.zeros((11, 11))
    m90[2, 2] = 1.0
    out = matriz_final(m90, 1.2, 1.2, 0)
    assert out[8, 7] > 0 and out[7, 8] > 0  # 2-2, prórroga 0-0, tanda 6-5
    assert out[2, 2] == 0 and out[3, 2] > 0  # gol en la prórroga
    assert out[:2, :].sum() == 0 and out[:, :2].sum() == 0  # nunca baja de 2-2


def test_vuelta_con_ida_2_0():
    # ida: el visitante de hoy ganó 2-0 en su casa -> el local de hoy necesita ganar por 2 para forzar la prórroga
    d = diferencia_prorroga("round-of-16", 2, (2, 0))
    assert d == 2
    m90 = matriz(1.6, 1.0, -0.05)
    out = matriz_final(m90, 1.6, 1.0, d)
    assert out[2, 0] == 0 and out[3, 1] < m90[3, 1]  # i - j == 2 va a la prórroga
    assert out[1, 1] == pytest.approx(m90[1, 1])  # empate en la vuelta: eliminado a los 90', no hay prórroga


def test_diferencia_prorroga_casos():
    assert diferencia_prorroga("league-phase", None, None) is None
    assert diferencia_prorroga("group-stage", None, None) is None  # formato antiguo de Champions
    assert diferencia_prorroga("round-of-16", 1, None) is None  # ida
    assert diferencia_prorroga("round-of-16", None, None) == 0  # partido único
    assert diferencia_prorroga("quarterfinals", 2, None) is None  # vuelta sin ida conocida
    assert diferencia_prorroga("final", None, None) == 0


def test_ajustar_empates():
    from frp.modelo.eliminatoria import ajustar_empates
    m = matriz(1.4, 1.1, -0.05)
    a = ajustar_empates(m, 0.8)
    assert a.sum() == pytest.approx(1.0)
    k = (1 - np.trace(m)) / (1 - np.trace(m) + 0.8 * np.trace(m))
    assert np.trace(a) == pytest.approx(0.8 * np.trace(m) / (1 - np.trace(m) + 0.8 * np.trace(m)))
    assert a[2, 0] / a[0, 1] == pytest.approx(m[2, 0] / m[0, 1])
    assert a[2, 0] == pytest.approx(m[2, 0] * k / (1 - np.trace(m)))
