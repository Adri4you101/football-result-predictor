import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from frp.sources.espn import american_to_decimal, parse_scoreboard, team_name

FIX = Path(__file__).parent / "fixtures"


def _load(name, competition):
    return parse_scoreboard(json.loads((FIX / name).read_text()), competition)


def test_parses_league_phase():
    ps = _load("espn_ucl_league.json", "Champions")
    p = ps[0]
    assert (p.home, p.away, p.competition) == ("Betis", "Como", "Champions")
    assert p.start_utc == datetime(2026, 12, 9, 17, 45, tzinfo=timezone.utc)
    assert (p.round, p.leg, p.neutral, p.status) == ("league-phase", None, False, "SCHEDULED")
    assert p.odds == pytest.approx((2.70, 3.80, 2.45))  # +170 / +280 / +145
    assert ps[2].home == "Arsenal" and ps[2].away == "Real Madrid"


def test_parses_second_leg_with_extra_time():
    p = _load("espn_ucl_second_leg_aet.json", "Champions")[0]
    assert (p.home, p.away, p.home_goals, p.away_goals) == ("Juventus", "Galatasaray", 3, 2)
    assert (p.leg, p.status, p.odds) == (2, "AET", None)


def test_parses_penalties():
    ps = {(p.home, p.away): p for p in _load("espn_copa_pen.json", "Copa")}
    p = ps[("Real Sociedad", "Osasuna")]
    assert (p.home_goals, p.away_goals, p.home_penalties, p.away_penalties, p.status) == (2, 2, 4, 3, "PEN")
    assert p.leg is None and p.round == "round-of-16"
    assert ps[("Cultural Leonesa", "Athletic Club")].status == "AET"


@pytest.mark.parametrize("ml,dec", [(150, 2.5), (-200, 1.5), ("+170", 2.7), ("-105", 1 + 100 / 105), ("EVEN", 2.0)])
def test_american_to_decimal(ml, dec):
    assert american_to_decimal(ml) == pytest.approx(dec)


# The 29 names ESPN uses for LaLiga teams 2023/24-2026/27 (taken from its esp.1 scoreboard).
ESPN_LALIGA_NAMES = ['Alavés', 'Almería', 'Athletic Club', 'Atlético Madrid', 'Barcelona', 'Celta Vigo', 'Cádiz', 'Deportivo', 'Elche', 'Espanyol', 'Getafe', 'Girona', 'Granada', 'Las Palmas', 'Leganés', 'Levante', 'Mallorca', 'Málaga', 'Osasuna', 'Racing Santander', 'Rayo Vallecano', 'Real Betis', 'Real Madrid', 'Real Oviedo', 'Real Sociedad', 'Real Valladolid', 'Sevilla', 'Valencia', 'Villarreal']


@pytest.mark.parametrize("espn", ESPN_LALIGA_NAMES)
def test_spanish_espn_names(espn):
    from frp.teams import ALIASES, _key
    assert _key(espn) in ALIASES, f"{espn} would be treated as a different team"
    assert team_name(espn) == ALIASES[_key(espn)]


def test_specific_canonical_espn_names():
    assert team_name("Atlético Madrid") == "Atlético de Madrid"
    assert team_name("Real Betis") == "Betis"
    assert team_name("Deportivo") == "Deportivo de La Coruña"


def test_foreign_team_stays_the_same():
    assert team_name("Paris Saint-Germain") == "Paris Saint-Germain"


def test_finals_are_neutral_even_if_espn_says_otherwise():
    data = json.loads((FIX / "espn_copa_pen.json").read_text())
    e = data["events"][0]
    e["season"]["slug"] = "final"
    e["competitions"][0]["neutralSite"] = False  # ESPN marks the 2025/26 Copa and Champions League finals like this
    p = parse_scoreboard(data, "Copa")[0]
    assert p.round == "final" and p.neutral is True
