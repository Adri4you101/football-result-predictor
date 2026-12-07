import math

import numpy as np
import pytest

from frp.modelo.dixon_coles import matriz
from frp.modelo.mercado import mezclar, prob_1x2, prob_implicitas


def test_implicitas_suman_uno():
    p = prob_implicitas(2.0, 3.5, 4.0)
    assert sum(p) == pytest.approx(1.0)
    assert p[0] > p[1] > p[2]


def test_implicitas_none_si_falta():
    assert prob_implicitas(2.0, None, 4.0) is None
    assert prob_implicitas(2.0, math.nan, 4.0) is None


def test_mezclar_peso_cero_es_mercado():
    m = matriz(1.5, 1.0, -0.05)
    pm = (0.3, 0.3, 0.4)
    assert prob_1x2(mezclar(m, pm, 0.0)) == pytest.approx(pm)


def test_mezclar_peso_uno_es_identidad():
    m = matriz(1.5, 1.0, -0.05)
    assert np.allclose(mezclar(m, (0.3, 0.3, 0.4), 1.0), m)
    assert np.allclose(mezclar(m, None, 0.5), m)


def test_mezclar_conserva_proporciones_en_region():
    m = matriz(1.5, 1.0, -0.05)
    r = mezclar(m, (0.2, 0.3, 0.5), 0.5)
    assert r[2, 1] / r[1, 0] == pytest.approx(m[2, 1] / m[1, 0])
    assert r.sum() == pytest.approx(1.0)


def test_prob_mas25_sin_margen():
    from frp.modelo.mercado import prob_mas25
    assert prob_mas25(1.9, 1.9) == pytest.approx(0.5)
    assert prob_mas25(1.9, None) is None


def test_matriz_mercado_goles_reproduce_las_cuotas():
    from frp.modelo.mercado import matriz_mercado_goles, prob_mas25
    p = prob_implicitas(2.0, 3.6, 3.9)
    pm = prob_mas25(1.85, 2.0)
    m = matriz_mercado_goles(p, pm)
    p1, _, p2 = prob_1x2(m)
    i, j = np.indices(m.shape)
    assert p1 == pytest.approx(p[0], abs=1e-4) and p2 == pytest.approx(p[2], abs=1e-4)
    assert m[(i + j) > 2].sum() == pytest.approx(pm, abs=1e-4)
    assert matriz_mercado_goles(None, pm) is None and matriz_mercado_goles(p, None) is None


def test_nivel_empate():
    from frp.modelo.mercado import nivel_empate
    assert [nivel_empate(x) for x in (0.10, 0.229, 0.23, 0.279, 0.28, 0.4)] == \
        ["bajo", "bajo", "medio", "medio", "alto", "alto"]
