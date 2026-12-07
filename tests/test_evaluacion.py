import math
from datetime import timedelta

import numpy as np
import pandas as pd
import pytest
from sinteticos import simular

from frp.evaluacion import backtest, predicciones, resumir


def test_resumen_cuenta_bien():
    picks = [(2, 1), (1, 1), (0, 1), (2, 0)]
    reales = [(2, 1), (0, 0), (1, 2), (0, 1)]
    probs = [(0.5, 0.25, 0.25)] * 4
    r = resumir(picks, probs, reales)
    assert r.n == 4
    assert r.acierto_1x2 == 0.75
    assert r.acierto_exacto == 0.25
    assert r.puntos_medios == pytest.approx(3.0)  # 6 + 3 + 3 + 0
    assert r.log_loss == pytest.approx(-(math.log(0.5) + 3 * math.log(0.25)) / 4)


def test_backtest_sin_fuga():
    df = simular()
    desde = df.fecha.iloc[len(df) // 2]
    p1 = predicciones(df, desde=desde)
    absurdo = pd.DataFrame([(df.fecha.max() + timedelta(days=1), "Debil", "Fuerte", 9, 0, np.nan, np.nan, np.nan)],
                           columns=df.columns)
    p2 = predicciones(pd.concat([df, absurdo], ignore_index=True), desde=desde)
    assert len(p1) > 40 and len(p2) == len(p1) + 1
    for a, b in zip(p1, p2):
        assert np.allclose(a.matriz, b.matriz)


def test_backtest_resumen_razonable():
    df = simular()
    r = backtest(df, desde=df.fecha.iloc[len(df) // 2], peso_modelo=1.0)
    assert r.n > 40 and 0.3 < r.acierto_1x2 < 0.9


def test_dividir_separa_por_fecha_sin_solapar():
    from frp.evaluacion import dividir
    df = simular()
    preds = predicciones(df, desde=df.fecha.iloc[len(df) // 2])
    corte = preds[len(preds) // 2].fecha
    antes, despues = dividir(preds, corte)
    assert len(antes) + len(despues) == len(preds)
    assert all(p.fecha < corte for p in antes) and all(p.fecha >= corte for p in despues)
    assert antes and despues
