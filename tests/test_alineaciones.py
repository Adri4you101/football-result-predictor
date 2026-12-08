from datetime import datetime, timedelta, timezone

from frp.alineaciones import ausencias, once_habitual, registros

T0 = datetime(2026, 9, 1, 20, tzinfo=timezone.utc)
PLANTILLA = [(1, "Portero", "G"), (2, "Central A", "D"), (3, "Central B", "D"), (4, "Lateral", "D"), (5, "Lateral 2", "D"),
             (6, "Medio A", "M"), (7, "Medio B", "M"), (8, "Medio C", "M"), (9, "Extremo", "F"), (10, "Delantero", "F"),
             (11, "Mediapunta", "M"), (12, "Suplente", "F")]


def _alineacion(ev_id, xi_local, equipo=100, rival=200):
    jug = lambda ids: [{"id": i, "name": n, "position": p} for i, n, p in PLANTILLA if i in ids]  # noqa: E731
    return {"event_id": ev_id, "lineup_status": "confirmed", "lineups": {
        "home": {"team_id": equipo, "team_name": "Local", "players": jug(xi_local)},
        "away": {"team_id": rival, "team_name": "Rival", "players": jug(set(range(1, 12)))}},
        "unavailable_players": {"home": [], "away": []}}


def _datos(n=6):
    eventos, alineaciones = [], {}
    for k in range(n):
        xi = set(range(1, 12)) if k % 3 else (set(range(1, 11)) | {12})  # el 11 descansa 1 de cada 3
        eventos.append({"id": k, "event_date": (T0 + timedelta(days=7 * k)).isoformat(), "home_team_id": 100,
                        "away_team_id": 200})
        alineaciones[k] = _alineacion(k, xi)
    return eventos, alineaciones


def test_once_habitual_umbral():
    regs = registros(*_datos())
    hab = once_habitual(regs, 100, antes=T0 + timedelta(days=100))
    assert set(hab) == set(range(1, 12))  # el 11 juega 4 de 6 (67% ≥ 60%); el 12, 2 de 6 no
    assert hab[1]["posicion"] == "G" and abs(hab[11]["frac"] - 4 / 6) < 1e-9


def test_once_habitual_solo_partidos_anteriores():
    regs = registros(*_datos())
    assert once_habitual(regs, 100, antes=T0) == {}  # sin partidos previos


def test_ausencias_por_linea():
    regs = registros(*_datos())
    hab = once_habitual(regs, 100, antes=T0 + timedelta(days=100))
    a = ausencias(hab, xi={1, 2, 3, 4, 6, 7, 8, 11, 12})  # faltan el lateral 2 (D), el extremo y el delantero (F)
    assert a["defensa"] == ["Lateral 2"] and sorted(a["ataque"]) == ["Delantero", "Extremo"]


def test_resumen_alineacion_para_la_web():
    from frp.alineaciones import resumen_alineacion
    regs = registros(*_datos())
    a = _alineacion(99, {1, 2, 3, 4, 6, 7, 8, 11, 12}, equipo=100, rival=200)
    a["lineup_status"] = "predicted"
    a["lineups"]["home"]["formation"] = "4-3-3"
    a["unavailable_players"] = {"home": [{"name": "Extremo", "short_name": "Extremo", "status": "injured",
                                          "reason": "Muscle Injury"}], "away": []}
    r = resumen_alineacion(a, regs, antes=T0 + timedelta(days=100))
    assert r["estado"] == "prevista"
    loc = r["local"]
    assert loc["formacion"] == "4-3-3" and len(loc["titulares"]) == 9
    assert sorted(loc["ausentes"]["ataque"]) == ["Delantero", "Extremo"] and loc["ausentes"]["defensa"] == ["Lateral 2"]
    assert loc["bajas"] == [{"nombre": "Extremo", "motivo": "lesión (Muscle Injury)"}]
    assert r["visitante"]["ausentes"] == {"ataque": [], "defensa": []}  # sin historial del rival: nada que comparar


def test_baja_por_seleccion():
    from frp.alineaciones import _baja
    assert _baja({"name": "X", "status": "injured", "reason": "national_team"})["motivo"] == "con su selección"


def test_once_habitual_exige_5_partidos_y_maximo_11():
    regs = registros(*_datos(4))
    assert once_habitual(regs, 100, antes=T0 + timedelta(days=100)) == {}  # solo 4 partidos previos
    regs = registros(*_datos(6))
    for r in regs:  # forzar 13 "habituales": todos titulares siempre
        r["titulares"].update({50: ("Extra 1", "M"), 51: ("Extra 2", "D")})
    assert len(once_habitual(regs, 100, antes=T0 + timedelta(days=100))) == 11
