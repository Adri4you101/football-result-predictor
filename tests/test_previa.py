from datetime import date, timedelta

import pandas as pd
import pytest

from frp.previa import clasificacion, datos_destacados, forma, generar_previa, h2h, racha

D0 = date(2026, 8, 20)


def _p(k, local, visitante, gl, gv, htl=0, htv=0, tl=10, tv=10, tpl=4, tpv=4, cl=5, cv=5):
    return dict(fecha=D0 + timedelta(days=7 * k), temporada="2627", local=local, visitante=visitante,
                goles_local=gl, goles_visitante=gv, ht_local=htl, ht_visitante=htv, tiros_local=tl, tiros_visitante=tv,
                apuerta_local=tpl, apuerta_visitante=tpv, corners_local=cl, corners_visitante=cv)


@pytest.fixture
def temporada():
    filas = [
        _p(0, "A", "B", 2, 0), _p(0, "C", "D", 1, 1),
        _p(1, "B", "C", 0, 1), _p(1, "D", "A", 3, 3, htl=0, htv=1),
        _p(2, "A", "C", 1, 0), _p(2, "B", "D", 0, 0),
        _p(3, "C", "A", 2, 2), _p(3, "D", "B", 0, 1),
    ]
    return pd.DataFrame(filas)


def test_clasificacion(temporada):
    t = clasificacion(temporada).set_index("equipo")
    assert t.loc["A", "pts"] == 8 and t.loc["A", "pos"] == 1 and t.loc["A", "pj"] == 4
    assert t.loc["B", "pts"] == 4 and t.loc["D", "pts"] == 3


def test_forma_y_rachas(temporada):
    assert forma(temporada, "A") == "VEVE"
    assert forma(temporada, "B") == "DDEV"
    assert racha(temporada, "B", "sin_perder") == 2
    assert racha(temporada, "D", "sin_ganar") == 4
    assert racha(temporada, "A", "sin_perder") == 4
    assert racha(temporada, "A", "victorias", donde="casa") == 2
    assert racha(temporada, "C", "sin_ganar", donde="casa") == 2  # E en la 0 y en la 3
    assert racha(temporada, "C", "sin_ganar", donde="fuera") == 1  # ganó en casa del B y luego perdió en la del A


def test_h2h(temporada):
    hs = h2h(temporada, "A", "C")
    assert [(x["local"], x["goles_local"], x["goles_visitante"]) for x in hs] == [("C", 2, 2), ("A", 1, 0)]


def test_datos_destacados_elige_lo_raro(temporada):
    datos = datos_destacados(temporada, "D", "casa")
    assert datos and all(isinstance(d, str) for d in datos)
    assert any("goles" in d for d in datos)  # D en casa: 3,0 goles/partido entre ambos, muy por encima de la liga


def test_generar_previa(temporada):
    p = generar_previa("A", "D", temporada, temporada, (0.5, 0.3, 0.2))
    assert set(p) == {"titular", "forma", "h2h", "datos", "probabilidad"}
    assert "A" in p["titular"] and "D" in p["titular"]
    assert len(p["forma"]) == 2 and "50%" in p["probabilidad"]
    assert "1º" in p["forma"][0] or "líder" in p["forma"][0]


def test_h2h_texto(temporada):
    from frp.previa import _texto_h2h
    t = _texto_h2h(temporada, "A", "C")
    assert "el A ganó 1, el C 0 y hubo 1 empate." in t and "C 2-2 A" in t


def test_textos_con_plurales_y_nombre_del_equipo(temporada):
    p = generar_previa("B", "D", temporada, temporada, (0.4, 0.3, 0.3))
    assert "1 victoria," in p["forma"][0] and "1 empate y" in p["forma"][0] and "2 derrotas" in p["forma"][0]
    assert all(d.startswith(("El B", "El D", "En los partidos del")) for d in p["datos"])
