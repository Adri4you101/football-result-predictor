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
    assert c == {("Barcelona", "Atlético de Madrid"): (1.72, 4.1, 4.4)}
