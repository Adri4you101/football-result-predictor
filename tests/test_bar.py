from datetime import date, datetime, timezone

import numpy as np
import pytest

from frp.bar import apuesta_1x2, apuesta_exacto, fin_de_semana, partido_en_finde, prediccion_bar
from frp.datos.fdorg import Partido


def _utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


@pytest.mark.parametrize("ahora,esperado", [
    (_utc(2026, 12, 8, 10), (date(2026, 12, 12), date(2026, 12, 13))),   # martes -> el próximo finde
    (_utc(2026, 12, 12, 10), (date(2026, 12, 12), date(2026, 12, 13))),  # sábado -> este finde
    (_utc(2026, 12, 13, 22, 30), (date(2026, 12, 12), date(2026, 12, 13))),  # domingo 23:30 en Madrid -> este
    (_utc(2026, 12, 13, 23, 30), (date(2026, 12, 19), date(2026, 12, 20))),  # ya es lunes en Madrid
])
def test_fin_de_semana(ahora, esperado):
    assert fin_de_semana(ahora) == esperado


def test_partido_en_finde_solo_sabado_y_domingo():
    ps = [Partido(1, _utc(2026, 12, 11, 20), "Real Madrid", "Sevilla", 16),   # viernes: no cuenta
          Partido(2, _utc(2026, 12, 13, 20), "Betis", "Barcelona", 16)]
    finde = (date(2026, 12, 12), date(2026, 12, 13))
    assert partido_en_finde(ps, "Real Madrid", finde) is None
    assert partido_en_finde(ps, "Barcelona", finde).id == 2


def test_apuesta_exacto_es_el_mas_probable_no_el_de_mas_puntos():
    m = np.zeros((11, 11))
    m[1, 1] = 0.20
    for i, j in [(1, 0), (2, 1), (2, 0), (3, 1), (3, 0)]:
        m[i, j] = 0.16
    assert apuesta_exacto(m) == ("1-1", pytest.approx(0.20))


def test_apuesta_1x2():
    assert apuesta_1x2((0.3, 0.25, 0.45)) == ("2", pytest.approx(0.45))


def test_prediccion_bar_probabilidad_conjunta():
    madrid = {"equipo": "Real Madrid", "partido": None, "tipo": "exacto", "pronostico": "2-0", "prob": 0.15}
    barca = {"equipo": "Barcelona", "partido": None, "tipo": "exacto", "pronostico": "2-1", "prob": 0.12}
    cac = {"equipo": "Cacereño", "partido": None, "tipo": "1X2", "pronostico": "1", "prob": 0.5}
    d = prediccion_bar([madrid, barca, cac], (date(2026, 12, 12), date(2026, 12, 13)), _utc(2026, 12, 8, 6))
    assert d["prob_conjunta"] == pytest.approx(0.15 * 0.12 * 0.5)
    assert d["finde"] == {"sabado": "2026-12-12", "domingo": "2026-12-13"}
    sin = dict(madrid, prob=None, pronostico=None, aviso="No juega este fin de semana")
    assert prediccion_bar([sin, barca, cac], (date(2026, 12, 12), date(2026, 12, 13)), _utc(2026, 12, 8, 6))["prob_conjunta"] is None


def test_construir_bar_con_modelos():
    from datetime import timedelta

    from sinteticos import simular

    from frp.bar import construir_bar
    from frp.datos.rfef import PartidoRfef
    from frp.modelo.dixon_coles import ajustar
    df = simular()
    m = ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1))
    laliga = [Partido(1, _utc(2026, 12, 12, 20), "Fuerte", "Real Madrid", 16),
              Partido(2, _utc(2026, 12, 13, 15), "Barcelona", "Debil", 16)]
    rfef = [PartidoRfef("9", _utc(2026, 12, 13, 11), "B", "Cacereño", None, None, 16)]
    d = construir_bar(laliga, m, {(("Barcelona", "Debil")): (1.3, 5.5, 9.0)}, 0.5, rfef, m, _utc(2026, 12, 8, 6))
    madrid, barca, cac = d["apuestas"]
    assert madrid["equipo"] == "Real Madrid" and madrid["tipo"] == "exacto" and madrid["partido"]["local"] == "Fuerte"
    assert barca["prob"] > 0 and cac["tipo"] == "1X2" and cac["pronostico"] in ("1", "X", "2")
    assert set(cac["prob_1x2"]) == {"1", "X", "2"}
    assert d["prob_conjunta"] == pytest.approx(madrid["prob"] * barca["prob"] * cac["prob"], rel=1e-3)


def test_cacereno_ya_jugado_y_aviso_honesto():
    from datetime import timedelta

    from sinteticos import simular

    from frp.bar import construir_bar
    from frp.datos.rfef import PartidoRfef
    from frp.modelo.dixon_coles import ajustar
    df = simular()
    m = ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1))
    rfef = [PartidoRfef("9", _utc(2026, 12, 12, 11), "B", "Cacereño", 1, 2, 16)]
    d = construir_bar([], m, {}, 0.5, rfef, m, _utc(2026, 12, 13, 6))  # domingo: el sábado ya se jugó
    madrid, _, cac = d["apuestas"]
    assert cac["aviso"] == "Ya jugado: B 1-2 Cacereño" and cac["pronostico"] is None
    assert "sin partido pendiente" in madrid["aviso"].lower()


def test_bar_sin_datos_rfef_mantiene_madrid_y_barca():
    from datetime import timedelta

    from sinteticos import simular

    from frp.bar import construir_bar
    from frp.modelo.dixon_coles import ajustar
    df = simular()
    m = ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1))
    laliga = [Partido(1, _utc(2026, 12, 12, 20), "Fuerte", "Real Madrid", 16)]
    d = construir_bar(laliga, m, {}, 0.5, [], None, _utc(2026, 12, 8, 6))
    assert d["apuestas"][0]["pronostico"] is not None
    assert "sin datos" in d["apuestas"][2]["aviso"].lower()
