"""Once habitual de cada equipo y titulares ausentes, a partir de las alineaciones de BSD.

Equipos y jugadores se identifican por su id de BSD (no por nombre). "Habitual" = titular en al menos el 60% de sus
últimos 10 partidos con alineación confirmada, siempre ANTERIORES al partido que se predice (sin datos del futuro).
"""
from datetime import datetime

N_PARTIDOS = 10
MIN_PARTIDOS = 5  # con menos, "habitual" no significa nada
UMBRAL_HABITUAL = 0.6
ATAQUE, DEFENSA = {"M", "F"}, {"G", "D"}


def _fecha(e: dict) -> datetime:
    return datetime.fromisoformat(e["event_date"].replace("Z", "+00:00"))


def registros(eventos: list[dict], alineaciones: dict) -> list[dict]:
    """Un registro por equipo y partido con alineación confirmada: fecha, equipo, titulares (id → nombre, posición)."""
    salida = []
    for e in eventos:
        a = alineaciones.get(e["id"])
        if not a or a.get("lineup_status") != "confirmed":
            continue
        for lado in ("home", "away"):
            bloque = (a.get("lineups") or {}).get(lado) or {}
            jugadores = bloque.get("players") or []
            if len(jugadores) < 11:
                continue
            salida.append({"fecha": _fecha(e), "evento": e["id"], "equipo": bloque.get("team_id"),
                           "titulares": {j["id"]: (j.get("short_name") or j.get("name"), j.get("position"))
                                         for j in jugadores}})
    return sorted(salida, key=lambda r: r["fecha"])


def once_habitual(regs: list[dict], equipo: int, antes: datetime, n: int = N_PARTIDOS,
                  umbral: float = UMBRAL_HABITUAL) -> dict[int, dict]:
    previos = [r for r in regs if r["equipo"] == equipo and r["fecha"] < antes][-n:]
    if len(previos) < MIN_PARTIDOS:
        return {}
    conteo: dict[int, list] = {}
    for r in previos:
        for jid, (nombre, pos) in r["titulares"].items():
            c = conteo.setdefault(jid, [0, nombre, pos])
            c[0] += 1
    habituales = sorted(((veces, jid, nombre, pos) for jid, (veces, nombre, pos) in conteo.items()
                         if veces / len(previos) >= umbral), reverse=True)[:11]  # como mucho un once
    return {jid: {"nombre": nombre, "posicion": pos, "frac": veces / len(previos)}
            for veces, jid, nombre, pos in habituales}


def ausencias(habitual: dict[int, dict], xi: set[int]) -> dict[str, list[str]]:
    """Titulares habituales que no están en el once, separados en ataque (medios y delanteros) y defensa."""
    faltan = [v for jid, v in habitual.items() if jid not in xi]
    return {"ataque": [v["nombre"] for v in faltan if v["posicion"] in ATAQUE],
            "defensa": [v["nombre"] for v in faltan if v["posicion"] in DEFENSA]}


_MOTIVOS = {"injured": "lesión", "suspended": "sanción", "doubtful": "duda", "ill": "enfermedad"}


def _baja(j: dict) -> dict:
    estado = _MOTIVOS.get((j.get("status") or "").lower(), j.get("status") or "baja")
    motivo = j.get("reason")
    if motivo == "national_team":
        return {"nombre": j.get("short_name") or j.get("name"), "motivo": "con su selección"}
    return {"nombre": j.get("short_name") or j.get("name"),
            "motivo": f"{estado} ({motivo})" if motivo and motivo != "red_card_suspension" else
            ("sanción por roja" if motivo == "red_card_suspension" else estado)}


def resumen_alineacion(alineacion: dict, regs: list[dict], antes: datetime) -> dict:
    """Lo que enseña la web: once previsto/confirmado, titulares habituales que faltan y bajas (con motivo)."""
    estado = {"confirmed": "confirmada", "predicted": "prevista"}.get(alineacion.get("lineup_status"), "sin datos")
    lineups = alineacion.get("lineups") or {}
    if not any(((lineups.get(l) or {}).get("players")) for l in ("home", "away")):
        estado = "sin datos"
    salida = {"estado": estado}
    for lado, clave in (("home", "local"), ("away", "visitante")):
        b = (alineacion.get("lineups") or {}).get(lado) or {}
        jugadores = b.get("players") or []
        hab = once_habitual(regs, b.get("team_id"), antes=antes) if jugadores else {}
        salida[clave] = {
            "formacion": b.get("formation"),
            "titulares": [j.get("short_name") or j.get("name") for j in jugadores],
            "ausentes": ausencias(hab, {j["id"] for j in jugadores}) if hab else {"ataque": [], "defensa": []},
            "bajas": [_baja(j) for j in ((alineacion.get("unavailable_players") or {}).get(lado) or [])],
        }
    return salida
