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


def _evento_crudo(estado="STATUS_FINAL_AET", odds=None):
    det = lambda minuto, equipo, tipo="Goal", sp=True, so=False: {  # noqa: E731
        "type": {"text": tipo}, "clock": {"displayValue": minuto}, "team": {"id": equipo},
        "scoringPlay": sp, "shootout": so}
    comp = {
        "neutralSite": False, "status": {"type": {"name": estado}}, "notes": [],
        "competitors": [{"homeAway": "home", "score": "3", "team": {"id": "1", "displayName": "Cultural Leonesa"}},
                        {"homeAway": "away", "score": "4", "team": {"id": "2", "displayName": "Athletic Club"}}],
        "details": [det("16'", "1"), det("26'", "2"), det("27'", "1"), det("38'", "2"), det("41'", "1", "Penalty - Scored"),
                    det("45'+3'", "2", "Own Goal"), det("56'", "2", "Red Card", sp=False), det("90'+4'", "1", "Yellow Card", sp=False),
                    det("112'", "2")],
    }
    if odds is not None:
        comp["odds"] = odds
    return {"events": [{"id": "9", "date": "2026-01-13T20:00Z", "season": {"slug": "round-of-16"}, "competitions": [comp]}]}


def test_goles_a_90_en_prorroga():
    from frp.datos.espn import _recortar, parsear_scoreboard
    p = parsear_scoreboard(_recortar(_evento_crudo()), "Copa")[0]
    assert (p.goles_local, p.goles_visitante) == (3, 4)
    assert p.goles90 == (3, 3)
    df = a_dataframe([p])
    assert len(df) == 1 and (df.goles_local[0], df.goles_visitante[0]) == (3, 3)


def test_recortar_tolera_cuotas_incompletas():
    from frp.datos.espn import _recortar, parsear_scoreboard
    odds = [{"moneyline": {"home": {"open": {}, "close": {"odds": "+150"}}, "away": {"close": {"odds": "+200"}},
                           "draw": {"open": {"line": "x"}}}}]
    p = parsear_scoreboard(_recortar(_evento_crudo("STATUS_FULL_TIME", odds)), "Copa")[0]
    assert p.cuotas is None  # falta el empate: sin cuotas, pero sin romper


def test_indice_de_dias_vacios_se_guarda_aunque_falle(tmp_path):
    import pytest

    llamadas = []

    def responder(req):
        llamadas.append(req.url.params["dates"])
        if len(llamadas) == 3:
            return httpx.Response(503, json={})
        return httpx.Response(200, json={"events": []})
    c = httpx.Client(transport=httpx.MockTransport(responder))
    with pytest.raises(RuntimeError):
        descargar_rango("Champions", date(2026, 11, 1), date(2026, 11, 5), tmp_path, c, hoy=date(2026, 12, 7))
    vacios = (tmp_path / "Champions" / "_dias_sin_partidos.txt").read_text().split()
    assert vacios == ["20261101", "20261102"]
