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


def _espn(id_, dia, local, visit, gl, gv, ronda="round-of-16", pierna=None, estado="FT", pl=None, pv=None):
    from datetime import datetime, timezone

    from frp.datos.espn import PartidoEspn
    return PartidoEspn(id_, "Champions", datetime.combine(dia, datetime.min.time(), tzinfo=timezone.utc).replace(hour=20),
                       local, visit, ronda, pierna, False, estado, gl, gv, pl, pv, None)


def test_eliminatorias_usa_ida_y_puntua_tras_penaltis():
    from frp.evaluacion import predicciones_espn
    df = simular()
    fin = df.fecha.max()
    ida = _espn("1", fin + timedelta(days=10), "Fuerte", "Debil", 2, 0, pierna=1)
    vuelta = _espn("2", fin + timedelta(days=17), "Debil", "Fuerte", 2, 0, pierna=2, estado="PEN", pl=3, pv=4)
    preds = predicciones_espn(df, [ida, vuelta], desde=fin + timedelta(days=1))
    assert [p.real for p in preds] == [(2, 0), (5, 4)]  # 2-0 + tanda 3-4
    from frp.evaluacion import matriz_evaluada
    m_vuelta = matriz_evaluada(preds[1], 1.0)
    assert m_vuelta[2, 0] == 0  # el local de la vuelta igualaba el global con 2-0: va a prórroga
    assert np.trace(matriz_evaluada(preds[0], 1.0)) > 0  # en la ida sí puede haber empate
    assert preds[0].prorroga is None


def test_mezcla_antes_de_prorroga():
    from frp.evaluacion import Prediccion, matriz_evaluada
    from frp.modelo.dixon_coles import matriz
    p = Prediccion(None, "A", "B", matriz(1.3, 1.2, -0.05), (0.3, 0.4, 0.3), (1, 0), (1.3, 1.2, 0))
    m = matriz_evaluada(p, 0.0)
    assert np.trace(m) == pytest.approx(0.0, abs=1e-8)  # partido único: sin empates tras penaltis


def test_config_formato_antiguo(tmp_path):
    import json

    from frp.config import config_modelo
    ruta = tmp_path / "config.json"
    ruta.write_text(json.dumps({"peso_modelo": 0.4, "xi": 0.002}))
    c = config_modelo(ruta)
    assert c["LaLiga"] == {"peso_modelo": 0.4, "xi": 0.002}
    assert c["Champions"]["peso_modelo"] == 0.4 and c["Copa"]["peso_modelo"] == 0.4
    assert config_modelo(tmp_path / "no_existe.json")["LaLiga"]["peso_modelo"] == 0.5


def test_buscar_ida_coge_la_de_esta_eliminatoria():
    from datetime import date

    from frp.evaluacion import buscar_ida
    vieja = _espn("v", date(2024, 3, 5), "Real Madrid", "Manchester City", 3, 3, ronda="quarterfinals", pierna=1)
    otra_ronda = _espn("o", date(2026, 2, 17), "Real Madrid", "Manchester City", 1, 1, ronda="knockout-round-playoffs", pierna=1)
    buena = _espn("b", date(2026, 3, 10), "Real Madrid", "Manchester City", 3, 0, ronda="round-of-16", pierna=1)
    vuelta = _espn("x", date(2026, 3, 17), "Manchester City", "Real Madrid", None, None, ronda="round-of-16", pierna=2)
    assert buscar_ida([vieja, otra_ronda, buena, vuelta], vuelta) == (3, 0)
    assert buscar_ida([vieja, vuelta], vuelta) is None


def test_evaluar_en_prueba_solo_partidos_con_cuotas_de_goles():
    from frp.evaluacion import Prediccion, evaluar_en_prueba
    from frp.modelo.dixon_coles import matriz
    base = matriz(1.4, 1.1, -0.05)
    con = Prediccion(None, "A", "B", base, (0.45, 0.27, 0.28), (1, 0), p_mas25=0.5)
    sin = Prediccion(None, "C", "D", base, (0.45, 0.27, 0.28), (2, 2))
    prueba, produccion = evaluar_en_prueba([con, sin], peso_modelo=0.5)
    assert prueba.n == 1 and produccion.n == 1  # misma muestra para comparar en pareja


def test_champions_liga_con_menos_empates():
    from frp.evaluacion import matriz_partido
    from frp.modelo.dixon_coles import ajustar
    df = simular()
    modelo = ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1))
    liga = _espn("l", df.fecha.max() + timedelta(days=5), "B", "C", None, None, ronda="league-phase", estado="SCHEDULED")
    ida = _espn("i", df.fecha.max() + timedelta(days=5), "B", "C", None, None, ronda="round-of-16", pierna=1, estado="SCHEDULED")
    m_liga, _, _, _ = matriz_partido(modelo, liga, [])
    m_ida, _, _, _ = matriz_partido(modelo, ida, [])
    from frp.modelo.eliminatoria import FACTOR_EMPATE_LIGA_CHAMPIONS as f
    assert np.trace(m_liga) == pytest.approx(f * np.trace(m_ida) / (1 - (1 - f) * np.trace(m_ida)))
