import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from frp import avisos

AHORA = datetime(2026, 12, 8, 17, 0, tzinfo=timezone.utc)


def _partido(id_, minutos, estado="prevista", mejor="2-1", ausentes=None):
    inicio = (AHORA + timedelta(minutes=minutos)).strftime("%Y-%m-%dT%H:%M:%SZ")
    lado = {"formacion": "4-3-3", "titulares": [], "ausentes": ausentes or {"ataque": [], "defensa": []}, "bajas": []}
    return {"id": id_, "inicio_utc": inicio, "local": "Villarreal", "visitante": "Sabah FK",
            "prob": {"1": 0.8176, "X": 0.1141, "2": 0.0683},
            "mejor": {"marcador": mejor, "puntos_esperados": 2.11, "mas_probable": mejor},
            "alineacion": {"estado": estado, "local": lado, "visitante": dict(lado)}}


def test_pendientes_solo_en_la_hora_previa_y_sin_avisar():
    datos = {"champions": {"partidos": [_partido(1, 45), _partido(2, 90), _partido(3, -5), _partido(4, 30)]}}
    pend = avisos.pendientes(datos, {"champions:4"}, AHORA)
    assert [(c, p["id"]) for c, p in pend] == [("champions", 1)]


def test_pendientes_incluye_el_limite_de_una_hora():
    datos = {"laliga": {"partidos": [_partido(7, 60)]}}
    assert len(avisos.pendientes(datos, set(), AHORA)) == 1


def test_texto_aviso_sin_cambios():
    t = avisos.texto_aviso("champions", _partido(1, 45, "confirmada", "3-1"), _partido(1, 45, "prevista", "3-1"))
    assert "Villarreal – Sabah FK" in t
    assert "18:45" in t  # hora de Madrid
    assert "3-1 (sin cambios)" in t
    assert "82%" in t


def test_texto_aviso_con_cambio_y_ausentes():
    nuevo = _partido(1, 45, "confirmada", "2-1", ausentes={"ataque": ["G. Moreno"], "defensa": ["J. Foyth"]})
    t = avisos.texto_aviso("champions", nuevo, _partido(1, 45, "prevista", "3-1"))
    assert "2-1 (antes 3-1)" in t
    assert "G. Moreno" in t and "J. Foyth" in t


def test_enviar_telegram_no_filtra_el_token():
    def responder(peticion):
        return httpx.Response(401, json={"ok": False})
    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    with pytest.raises(RuntimeError) as e:
        avisos.enviar_telegram("123:SECRETO", "42", "hola", cliente=cliente)
    assert "SECRETO" not in str(e.value) and "401" in str(e.value)


def _preparar(tmp_path, monkeypatch, estado_despues):
    web = tmp_path / "site"
    web.mkdir()
    (web / "champions.json").write_text(json.dumps({"partidos": [_partido(1, 45, "prevista", "3-1")]}))
    ruta_avisos = tmp_path / "avisos.json"

    def predecir():
        (web / "champions.json").write_text(json.dumps({"partidos": [_partido(1, 45, estado_despues, "2-1")]}))
        return 0
    enviados = []
    monkeypatch.setattr(avisos, "enviar_telegram", lambda token, chat, texto, cliente=None: enviados.append(texto))
    return web, ruta_avisos, predecir, enviados


def test_avisar_confirmada_envia_y_no_repite(tmp_path, monkeypatch):
    web, ruta, predecir, enviados = _preparar(tmp_path, monkeypatch, "confirmada")
    kw = dict(web=web, ruta_avisos=ruta, predecir=predecir, ahora=AHORA, token="t", chat="c")
    assert avisos.avisar(**kw) == 0
    assert len(enviados) == 1 and "2-1 (antes 3-1)" in enviados[0]
    assert "champions:1" in json.loads(ruta.read_text())
    llamadas = []
    kw["predecir"] = lambda: llamadas.append(1) or 0
    assert avisos.avisar(**kw) == 0
    assert llamadas == [] and len(enviados) == 1  # ya avisado: ni se recalcula ni se repite


def test_avisar_prevista_no_envia_y_sigue_pendiente(tmp_path, monkeypatch):
    web, ruta, predecir, enviados = _preparar(tmp_path, monkeypatch, "prevista")
    assert avisos.avisar(web=web, ruta_avisos=ruta, predecir=predecir, ahora=AHORA, token="t", chat="c") == 0
    assert enviados == []
    assert not ruta.exists() or "champions:1" not in json.loads(ruta.read_text())


def test_avisar_sin_telegram_no_marca_como_avisado(tmp_path, monkeypatch):
    web, ruta, predecir, enviados = _preparar(tmp_path, monkeypatch, "confirmada")
    assert avisos.avisar(web=web, ruta_avisos=ruta, predecir=predecir, ahora=AHORA, token=None, chat=None) == 1
    assert not ruta.exists() or "champions:1" not in json.loads(ruta.read_text())


def test_cli_avisar_usa_predecir_y_claves(monkeypatch):
    from frp import cli
    vistos = {}
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "c")
    monkeypatch.setattr(avisos, "avisar", lambda predecir, ahora, token, chat: vistos.update(
        predecir=predecir, token=token, chat=chat) or 0)
    assert cli.main(["avisar"]) == 0
    assert vistos == {"predecir": cli.cmd_predecir, "token": "t", "chat": "c"}
