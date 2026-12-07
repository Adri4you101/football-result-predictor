import json
from datetime import date, datetime, timezone
from pathlib import Path

import httpx

from frp.datos.rfef import a_dataframe, cargar_rfef, descargar_rfef

FIX = Path(__file__).parent / "fixtures"
RONDAS = {"15": json.loads((FIX / "rfef_r15.json").read_text()), "16": json.loads((FIX / "rfef_r16.json").read_text())}


def _cliente(llamadas):
    def responder(req):
        r = req.url.params["r"]
        llamadas.append(r)
        return httpx.Response(200, json=RONDAS.get(r, {"events": None}))
    return httpx.Client(transport=httpx.MockTransport(responder))


def test_descarga_y_carga(tmp_path):
    llamadas = []
    descargar_rfef("2026-2027", tmp_path, _cliente(llamadas), rondas=range(14, 18), pausa=0, hoy=date(2026, 12, 8))
    assert llamadas == ["14", "15", "16", "17"]
    ps = cargar_rfef(tmp_path)
    caceres = [p for p in ps if "Cacereño" in (p.local, p.visitante)]
    jugado, pendiente = caceres
    assert (jugado.local, jugado.visitante, jugado.goles_local, jugado.goles_visitante) == ("Cacereño", "Real Unión", 0, 2)
    assert jugado.inicio_utc == datetime(2026, 12, 6, 17, 15, tzinfo=timezone.utc) and jugado.jornada == 15
    assert pendiente.goles_local is None and pendiente.terminado is False
    df = a_dataframe(ps)
    assert len(df) == 3 and set(df.competicion) == {"RFEF1"}


def test_refresco_selectivo(tmp_path):
    llamadas = []
    c = _cliente(llamadas)
    descargar_rfef("2026-2027", tmp_path, c, rondas=range(14, 18), pausa=0, hoy=date(2026, 12, 8))
    llamadas.clear()
    descargar_rfef("2026-2027", tmp_path, c, rondas=range(14, 18), pausa=0, hoy=date(2026, 12, 8))
    # 14 y 17 vacías ya consultadas: no se repiten; 15 (jugada hace < 10 días) y 16 (pendiente) sí
    assert llamadas == ["15", "16"]
    llamadas.clear()
    descargar_rfef("2026-2027", tmp_path, c, rondas=range(14, 18), pausa=0, hoy=date(2026, 12, 30))
    # la 15 ya es antigua y está completa; las vacías (14, 17) se vuelven a pedir cada semana; la 16 sigue sin resultado
    assert llamadas == ["14", "16", "17"]


def test_reintenta_si_hay_limite(tmp_path):
    respuestas = [httpx.Response(429), httpx.Response(200, json=RONDAS["15"])]
    c = httpx.Client(transport=httpx.MockTransport(lambda req: respuestas.pop(0)))
    descargar_rfef("2026-2027", tmp_path, c, rondas=[15], pausa=0, espera_429=0, hoy=date(2026, 12, 8))
    assert len(cargar_rfef(tmp_path)) == 3


def test_jornadas_lejanas_no_se_refrescan(tmp_path):
    llamadas = []
    c = _cliente(llamadas)
    descargar_rfef("2026-2027", tmp_path, c, rondas=[16], pausa=0, hoy=date(2026, 11, 1))
    llamadas.clear()
    descargar_rfef("2026-2027", tmp_path, c, rondas=[16], pausa=0, hoy=date(2026, 11, 1))
    assert llamadas == []  # la jornada 16 (13-dic) queda a más de 2 semanas: no hace falta volver a pedirla


def test_jornada_vacia_se_vuelve_a_pedir_a_la_semana(tmp_path):
    llamadas = []
    c = _cliente(llamadas)
    descargar_rfef("2027-2028", tmp_path, c, rondas=[1], pausa=0, hoy=date(2027, 7, 1))  # aún sin calendario
    descargar_rfef("2027-2028", tmp_path, c, rondas=[1], pausa=0, hoy=date(2027, 7, 3))
    assert llamadas == ["1"]  # vacía hace 2 días: no se repite todavía
    descargar_rfef("2027-2028", tmp_path, c, rondas=[1], pausa=0, hoy=date(2027, 7, 8))
    assert llamadas == ["1", "1"]  # a la semana se vuelve a consultar


def test_sin_espera_tras_el_ultimo_intento(tmp_path, monkeypatch):
    import frp.datos.rfef as rfef
    esperas = []
    monkeypatch.setattr(rfef.time, "sleep", lambda s: esperas.append(s))
    c = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(429)))
    import pytest
    with pytest.raises(RuntimeError):
        descargar_rfef("2026-2027", tmp_path, c, rondas=[15], pausa=0, espera_429=10, hoy=date(2026, 12, 8))
    assert esperas == [10, 20, 30]  # 4 intentos, 3 esperas
