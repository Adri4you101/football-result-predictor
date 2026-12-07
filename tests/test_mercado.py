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
