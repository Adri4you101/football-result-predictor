from datetime import timedelta

import numpy as np
import pandas as pd
import pytest

from frp.modelo.dixon_coles import ajustar, lambdas, matriz

from sinteticos import simular as _simular


def test_recupera_parametros_sinteticos():
    df = _simular()
    m = ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1), xi=0.0)
    assert m.ataque["Fuerte"] > m.ataque["Debil"]
    assert m.defensa["Fuerte"] < m.defensa["Debil"]
    assert 0.1 < m.ventaja_local < 0.5


def test_matriz_suma_uno():
    assert matriz(1.4, 1.1, -0.05).sum() == pytest.approx(1.0)


def test_rho_negativo_sube_empates_bajos():
    a, b = matriz(1.3, 1.0, -0.1), matriz(1.3, 1.0, 0.0)
    assert a[0, 0] > b[0, 0] and a[1, 1] > b[1, 1]


def test_equipo_sin_historial_es_finito_y_medio():
    df = _simular()
    m = ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1), xi=0.0)
    lh, la = lambdas(m, "Ascendido", "Otro ascendido")
    assert np.isfinite(lh) and np.isfinite(la)
    assert lh == pytest.approx(df.goles_local.mean(), rel=0.2)
    assert la == pytest.approx(df.goles_visitante.mean(), rel=0.2)


def test_ignora_futuro():
    df = _simular()
    ref = df.fecha.max() + timedelta(days=1)
    futuro = pd.DataFrame([(ref + timedelta(days=5), "Debil", "Fuerte", 9, 9, np.nan, np.nan, np.nan)],
                          columns=df.columns)
    m1 = ajustar(df, fecha_ref=ref)
    m2 = ajustar(pd.concat([df, futuro], ignore_index=True), fecha_ref=ref)
    assert m1.ataque == pytest.approx(m2.ataque)
    assert m1.rho == pytest.approx(m2.rho)
