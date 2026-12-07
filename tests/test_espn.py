import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from frp.datos.espn import americana_a_decimal, nombre_equipo, parsear_scoreboard

FIX = Path(__file__).parent / "fixtures"


def _cargar(nombre, competicion):
    return parsear_scoreboard(json.loads((FIX / nombre).read_text()), competicion)


def test_parsea_fase_liga():
    ps = _cargar("espn_ucl_liga.json", "Champions")
    p = ps[0]
    assert (p.local, p.visitante, p.competicion) == ("Betis", "Como", "Champions")
    assert p.inicio_utc == datetime(2026, 12, 9, 17, 45, tzinfo=timezone.utc)
    assert (p.ronda, p.pierna, p.neutral, p.estado) == ("league-phase", None, False, "SCHEDULED")
    assert p.cuotas == pytest.approx((2.70, 3.80, 2.45))  # +170 / +280 / +145
    assert ps[2].local == "Arsenal" and ps[2].visitante == "Real Madrid"


def test_parsea_vuelta_con_prorroga():
    p = _cargar("espn_ucl_vuelta_aet.json", "Champions")[0]
    assert (p.local, p.visitante, p.goles_local, p.goles_visitante) == ("Juventus", "Galatasaray", 3, 2)
    assert (p.pierna, p.estado, p.cuotas) == (2, "AET", None)


def test_parsea_penaltis():
    ps = {(p.local, p.visitante): p for p in _cargar("espn_copa_pen.json", "Copa")}
    p = ps[("Real Sociedad", "Osasuna")]
    assert (p.goles_local, p.goles_visitante, p.penaltis_local, p.penaltis_visitante, p.estado) == (2, 2, 4, 3, "PEN")
    assert p.pierna is None and p.ronda == "round-of-16"
    assert ps[("Cultural Leonesa", "Athletic Club")].estado == "AET"


@pytest.mark.parametrize("ml,dec", [(150, 2.5), (-200, 1.5), ("+170", 2.7), ("-105", 1 + 100 / 105), ("EVEN", 2.0)])
def test_americana_a_decimal(ml, dec):
    assert americana_a_decimal(ml) == pytest.approx(dec)


# Los 29 nombres que usa ESPN para los equipos de LaLiga 2023/24-2026/27 (sacados de su scoreboard esp.1).
NOMBRES_ESPN_LALIGA = ['Alavés', 'Almería', 'Athletic Club', 'Atlético Madrid', 'Barcelona', 'Celta Vigo', 'Cádiz', 'Deportivo', 'Elche', 'Espanyol', 'Getafe', 'Girona', 'Granada', 'Las Palmas', 'Leganés', 'Levante', 'Mallorca', 'Málaga', 'Osasuna', 'Racing Santander', 'Rayo Vallecano', 'Real Betis', 'Real Madrid', 'Real Oviedo', 'Real Sociedad', 'Real Valladolid', 'Sevilla', 'Valencia', 'Villarreal']


@pytest.mark.parametrize("espn", NOMBRES_ESPN_LALIGA)
def test_nombres_espanoles_espn(espn):
    from frp.equipos import ALIAS, _clave
    assert _clave(espn) in ALIAS, f"{espn} se trataría como un equipo distinto"
    assert nombre_equipo(espn) == ALIAS[_clave(espn)]


def test_nombres_espn_canonicos_concretos():
    assert nombre_equipo("Atlético Madrid") == "Atlético de Madrid"
    assert nombre_equipo("Real Betis") == "Betis"
    assert nombre_equipo("Deportivo") == "Deportivo de La Coruña"


def test_extranjero_se_queda_igual():
    assert nombre_equipo("Paris Saint-Germain") == "Paris Saint-Germain"
