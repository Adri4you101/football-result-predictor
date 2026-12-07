"""Comprobaciones rápidas de los modelos de la comparativa (gradientes analíticos y matrices).

Ejecutar desde la raíz: PYTHONPATH=. .venv/bin/python -m pytest experimentos/modelos/tests
"""
from datetime import date

import numpy as np
import pytest
from scipy.optimize import approx_fprime

from experimentos.modelos import binomial_negativa, bivariante, comun, mercado, sarimax
from frp.modelo.mercado import prob_1x2


@pytest.fixture(scope="module")
def partidos():
    return comun.cargar()


@pytest.mark.parametrize("modulo", [bivariante, binomial_negativa])
def test_gradiente_analitico(modulo, partidos):
    modulo.ajustar(partidos, date(2024, 1, 8))
    f, tam = modulo.ajustar.ultimo_objetivo
    rng = np.random.default_rng(1)
    for _ in range(3):
        p = rng.normal(0, 0.2, size=tam)
        p[-1] = np.log(0.1)
        num = approx_fprime(p, lambda q: f(q)[0], 1e-6)
        assert np.allclose(f(p)[1], num, rtol=1e-3, atol=1e-2)


@pytest.mark.parametrize("modulo", [bivariante, binomial_negativa, sarimax])
def test_matriz_suma_uno_y_sin_fuga(modulo, partidos):
    corte = date(2025, 1, 6)
    m = modulo.ajustar(partidos, corte)
    futuro = partidos[partidos["fecha"] >= corte].copy()
    futuro["goles_local"] = 9  # resultados absurdos posteriores al corte: no pueden cambiar nada
    import pandas as pd
    m2 = modulo.ajustar(pd.concat([partidos[partidos["fecha"] < corte], futuro]), corte)
    fila = partidos[partidos["fecha"] >= corte].iloc[0]
    assert m.matriz(fila).sum() == pytest.approx(1.0)
    assert np.allclose(m.matriz(fila), m2.matriz(fila))


def test_mercado_goles_reproduce_cuotas(partidos):
    fila = partidos.iloc[100]
    m = mercado.matriz_goles(fila)
    p = mercado.p1x2(fila)
    assert prob_1x2(m)[0] == pytest.approx(p[0], abs=1e-6)
    assert prob_1x2(m)[2] == pytest.approx(p[2], abs=1e-6)
    i, j = np.indices(m.shape)
    assert m[(i + j) > 2].sum() == pytest.approx(mercado.prob_mas25(fila.cuota_mas25, fila.cuota_menos25), abs=1e-6)


def test_pronostico_vectorizado_igual_que_frp():
    from experimentos.modelos.comparar import pronosticos
    from frp.kicktipp import mejor_pronostico
    rng = np.random.default_rng(0)
    ms = np.array([comun.matriz_poisson(*rng.uniform(0.3, 3, 2), rng.uniform(-0.2, 0.2)) for _ in range(200)]
                  + [comun.matriz_poisson(1.2, 1.2)])
    picks = pronosticos(ms)
    assert all(tuple(int(v) for v in picks[k]) == mejor_pronostico(ms[k])[0] for k in range(len(ms)))


def test_rps():
    assert comun.rps((1, 0, 0), (2, 0)) == 0
    assert comun.rps((0, 0, 1), (2, 0)) == pytest.approx(1.0)
