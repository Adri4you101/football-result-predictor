from datetime import date, datetime, timezone

from frp.datos.bsd import emparejar, parecido

T = datetime(2026, 12, 9, 20, 0, tzinfo=timezone.utc)


def _ev(id_, local, visitante, cuando=T):
    return {"id": id_, "home_team": local, "away_team": visitante, "event_date": cuando.isoformat()}


def test_parecido_nombres_de_bsd():
    assert parecido("FC Bayern München", "Bayern Munich") > 0.6
    assert parecido("LOSC Lille", "Lille") > 0.6
    assert parecido("Real Racing Club", "Racing de Santander") > 0.6  # vía alias español
    from frp.datos.bsd import UMBRAL_PARECIDO
    assert parecido("SSC Napoli", "Internazionale") < UMBRAL_PARECIDO


def test_emparejar_por_hora_y_nombre():
    eventos = [_ev(1, "SSC Napoli", "Club Brugge KV"), _ev(2, "FC Bayern München", "SK Slavia Praha"),
               _ev(3, "Inter", "Liverpool FC"), _ev(4, "LOSC Lille", "Club Brugge KV", T.replace(day=16))]
    partidos = [("Bayern Munich", "Slavia Prague", T), ("Napoli", "Club Brugge", T),
                ("Lille", "Club Brugge", T), ("Internazionale", "Liverpool", T)]
    r = emparejar(partidos, eventos)
    assert r[("Bayern Munich", "Slavia Prague")]["id"] == 2
    assert r[("Napoli", "Club Brugge")]["id"] == 1
    assert r[("Internazionale", "Liverpool")]["id"] == 3
    assert ("Lille", "Club Brugge") not in r  # otro día: no se empareja con nada


class _Falso:
    def __init__(self):
        self.pedidas = []

    def eventos(self, competicion, desde, hasta, estado=None):
        return [_ev(7, "FC Barcelona", "Manchester City")]

    def alineacion(self, evento_id, cache=None):
        self.pedidas.append(("alineacion", evento_id))
        return {"event_id": evento_id, "lineup_status": "predicted",
                "lineups": {"home": {"team_id": 1, "formation": "4-3-3", "players": [{"id": 1, "name": "X", "position": "G"}]},
                            "away": {"team_id": 2, "formation": "4-2-3-1", "players": [{"id": 2, "name": "Y", "position": "G"}]}},
                "unavailable_players": {"home": [], "away": []}}

    def cuotas(self, evento_id):
        self.pedidas.append(("cuotas", evento_id))
        return {"home_win": 2.1, "draw": 3.6, "away_win": 3.3, "over_25_goals": 1.6, "under_25_goals": 2.3}


def test_contexto_bsd():
    from frp.datos.bsd import contexto_bsd
    falso = _Falso()
    ctx = contexto_bsd(falso, "Champions", [("Barcelona", "Manchester City", T), ("Arsenal", "Real Madrid", T)], regs=[])
    c = ctx[("Barcelona", "Manchester City")]
    assert c["cuotas"] == (2.1, 3.6, 3.3) and c["cuotas_goles"] == (1.6, 2.3)
    assert c["alineacion"]["estado"] == "prevista" and c["alineacion"]["local"]["formacion"] == "4-3-3"
    assert ("Arsenal", "Real Madrid") not in ctx


def test_contexto_bsd_un_fallo_no_tumba_el_resto():
    from frp.datos.bsd import contexto_bsd

    class Medio(_Falso):
        def eventos(self, competicion, desde, hasta, estado=None):
            return [_ev(7, "FC Barcelona", "Manchester City"), _ev(8, "Arsenal", "Real Madrid")]

        def cuotas(self, evento_id):
            if evento_id == 7:
                raise RuntimeError("BSD events/7/odds/: HTTP 429")
            return super().cuotas(evento_id)
    ctx = contexto_bsd(Medio(), "Champions", [("Barcelona", "Manchester City", T), ("Arsenal", "Real Madrid", T)], regs=[])
    assert ctx[("Barcelona", "Manchester City")]["cuotas"] is None
    assert ctx[("Barcelona", "Manchester City")]["alineacion"]["estado"] == "prevista"
    assert ctx[("Arsenal", "Real Madrid")]["cuotas"] == (2.1, 3.6, 3.3)


def test_no_manda_la_clave_fuera_de_bsd():
    import httpx
    import pytest

    from frp.datos.bsd import ClienteBsd
    vistas = []

    def responder(req):
        vistas.append((req.url.host, req.headers.get("Authorization")))
        return httpx.Response(200, json={"results": [], "next": "https://otro.example.com/api/v2/events/?page=2"})
    c = ClienteBsd("secreta", cliente=httpx.Client(transport=httpx.MockTransport(responder)))
    with pytest.raises(RuntimeError, match="paginación fuera de BSD"):
        c.eventos("LaLiga", date(2026, 12, 1), date(2026, 12, 2))
    assert all(host == "sports.bzzoiro.com" for host, _ in vistas)


def test_actualizar_bsd_rellena_la_temporada_la_primera_vez(tmp_path, monkeypatch):
    import frp.cli as cli
    monkeypatch.setattr(cli, "BSD", tmp_path)
    desdes = []

    class F(_Falso):
        def eventos(self, competicion, desde, hasta, estado=None):
            desdes.append(desde)
            return []
    cli._actualizar_bsd(F(), date(2026, 12, 8))
    assert desdes[0] == date(2026, 7, 1)
    desdes.clear()
    cli._actualizar_bsd(F(), date(2026, 12, 8))
    assert desdes[0] == date(2026, 11, 24)
