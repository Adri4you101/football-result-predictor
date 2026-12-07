import json
from datetime import date
from pathlib import Path

import httpx

from frp.datos.espn import a_dataframe, cargar, descargar_rango, resultado_kicktipp

FIX = Path(__file__).parent / "fixtures"


def _cliente(respuestas, llamadas):
    def responder(req):
        dia = req.url.params["dates"]
        llamadas.append(dia)
        return httpx.Response(200, json=respuestas.get(dia, {"events": []}))
    return httpx.Client(transport=httpx.MockTransport(responder))


def test_cache_no_repite_dias_antiguos(tmp_path):
    llamadas = []
    c = _cliente({}, llamadas)
    descargar_rango("Champions", date(2026, 11, 20), date(2026, 11, 22), tmp_path, c, hoy=date(2026, 12, 7))
    assert len(llamadas) == 3
    descargar_rango("Champions", date(2026, 11, 20), date(2026, 11, 22), tmp_path, c, hoy=date(2026, 12, 7))
    assert len(llamadas) == 3  # más de 7 días: ya están en caché
    descargar_rango("Champions", date(2026, 12, 5), date(2026, 12, 6), tmp_path, c, hoy=date(2026, 12, 7))
    descargar_rango("Champions", date(2026, 12, 5), date(2026, 12, 6), tmp_path, c, hoy=date(2026, 12, 7))
    assert len(llamadas) == 7  # recientes: se refrescan


def test_refresco_conserva_cuotas_previas(tmp_path):
    antes = json.loads((FIX / "espn_ucl_liga.json").read_text())
    despues = json.loads(json.dumps(antes))
    for e in despues["events"]:
        e["competitions"][0].pop("odds", None)
        e["competitions"][0]["status"]["type"]["name"] = "STATUS_FULL_TIME"
    descargar_rango("Champions", date(2026, 12, 9), date(2026, 12, 9), tmp_path, _cliente({"20261209": antes}, []),
                    hoy=date(2026, 12, 8))
    descargar_rango("Champions", date(2026, 12, 9), date(2026, 12, 9), tmp_path, _cliente({"20261209": despues}, []),
                    hoy=date(2026, 12, 10))
    ps = cargar(tmp_path / "Champions")
    assert ps[0].estado == "FT" and ps[0].cuotas is not None


def test_dataframe_excluye_prorrogas(tmp_path):
    for nombre, dia in [("espn_copa_pen.json", "20260113")]:
        descargar_rango("Copa", date(2026, 1, 13), date(2026, 1, 13), tmp_path,
                        _cliente({dia: json.loads((FIX / nombre).read_text())}, []), hoy=date(2026, 12, 7))
    ps = cargar(tmp_path / "Copa")
    assert len(ps) == 2
    df = a_dataframe(ps)
    assert len(df) == 0  # los dos acabaron en prórroga o penaltis
    assert {"competicion", "neutral", "ronda", "pierna", "cuota_1"} <= set(df.columns)
    rs = {p.local: resultado_kicktipp(p) for p in ps}
    assert rs["Real Sociedad"] == (6, 5)  # 2-2 y 4-3 en penaltis
    assert rs["Cultural Leonesa"] == (3, 4)
