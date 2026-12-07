import json
from datetime import datetime, timezone
from pathlib import Path

import httpx

from frp.datos.fdorg import cuotas_proximas, proximos_partidos

FIX = Path(__file__).parent / "fixtures"


def test_proximos_filtra_aplazados_y_normaliza():
    vistos = {}

    def responder(req: httpx.Request) -> httpx.Response:
        vistos["token"] = req.headers.get("X-Auth-Token")
        vistos["params"] = dict(req.url.params)
        return httpx.Response(200, json=json.loads((FIX / "fdorg_matches.json").read_text()))

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    partidos = proximos_partidos("tok", dias=10, cliente=cliente)
    assert [p.id for p in partidos] == [501, 502]
    p = partidos[0]
    assert (p.local, p.visitante, p.jornada) == ("Barcelona", "Atlético de Madrid", 16)
    assert p.inicio_utc == datetime(2026, 12, 12, 20, 0, tzinfo=timezone.utc)
    assert vistos["token"] == "tok"
    assert "dateFrom" in vistos["params"] and "dateTo" in vistos["params"]


def test_cuotas_proximas_solo_sp1():
    c = cuotas_proximas(FIX / "fixtures_mini.csv")
    assert c == {("Barcelona", "Atlético de Madrid"): (1.72, 4.1, 4.4), ("Sevilla", "Betis"): (2.4, 3.2, 3.0)}


def test_partidos_de_fixtures_hora_uk_a_utc():
    from frp.datos.fdorg import partidos_de_fixtures
    ps = {(p.local, p.visitante): p for p in partidos_de_fixtures(FIX / "fixtures_mini.csv")}
    assert set(ps) == {("Barcelona", "Atlético de Madrid"), ("Real Sociedad", "Real Madrid"), ("Sevilla", "Betis")}
    assert ps[("Barcelona", "Atlético de Madrid")].inicio_utc == datetime(2026, 12, 12, 21, 0, tzinfo=timezone.utc)
    assert ps[("Sevilla", "Betis")].inicio_utc == datetime(2026, 8, 15, 19, 0, tzinfo=timezone.utc)  # BST
    a, b = partidos_de_fixtures(FIX / "fixtures_mini.csv"), partidos_de_fixtures(FIX / "fixtures_mini.csv")
    assert [p.id for p in a] == [p.id for p in b]  # id estable


def test_cuotas_goles_proximas():
    from frp.datos.fdorg import cuotas_goles_proximas
    assert cuotas_goles_proximas(FIX / "fixtures_mini.csv") == {("Barcelona", "Atlético de Madrid"): (1.70, 2.15)}


def test_cuotas_proximas_descarta_cuotas_imposibles():
    c = cuotas_proximas(FIX / "fixtures_mini.csv")
    assert ("Getafe", "Elche") not in c  # cuota 1,0 = imposible (sin margen): se ignora como en la web


def test_partidos_de_fixtures_salta_filas_sin_hora(capsys):
    from frp.datos.fdorg import partidos_de_fixtures
    ps = partidos_de_fixtures(FIX / "fixtures_mini.csv")
    assert ("Getafe", "Elche") not in {(p.local, p.visitante) for p in ps}
    assert "Getafe" in capsys.readouterr().out
