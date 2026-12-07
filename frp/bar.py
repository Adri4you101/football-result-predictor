"""Porra del bar: exacto del Real Madrid + exacto del Barça + 1X2 del CP Cacereño, solo sábado y domingo.

Hay que acertar los tres a la vez o no hay premio, así que cada pronóstico es el MÁS PROBABLE de su partido (no el de
más puntos esperados como en Kicktipp), y se muestra la probabilidad de acertar los tres (partidos independientes).
"""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

MADRID = ZoneInfo("Europe/Madrid")
EQUIPOS_EXACTO = ("Real Madrid", "Barcelona")
CACERENO = "Cacereño"


def fin_de_semana(ahora: datetime) -> tuple[date, date]:
    """(sábado, domingo) de este fin de semana si ya es sábado/domingo en Madrid; si no, del siguiente."""
    hoy = ahora.astimezone(MADRID).date()
    if hoy.weekday() == 5:
        return hoy, hoy + timedelta(days=1)
    if hoy.weekday() == 6:
        return hoy - timedelta(days=1), hoy
    sabado = hoy + timedelta(days=5 - hoy.weekday())
    return sabado, sabado + timedelta(days=1)


def partido_en_finde(partidos, equipo: str, finde: tuple[date, date]):
    for p in sorted(partidos, key=lambda p: p.inicio_utc):
        if equipo in (p.local, p.visitante) and p.inicio_utc.astimezone(MADRID).date() in finde:
            return p
    return None


def apuesta_exacto(m: np.ndarray) -> tuple[str, float]:
    i, j = np.unravel_index(np.argmax(m), m.shape)
    return f"{i}-{j}", float(m[i, j])


def apuesta_1x2(prob: tuple[float, float, float]) -> tuple[str, float]:
    k = int(np.argmax(prob))
    return ("1", "X", "2")[k], float(prob[k])


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def info_partido(p) -> dict | None:
    return None if p is None else {"local": p.local, "visitante": p.visitante, "inicio_utc": _iso(p.inicio_utc)}


def prediccion_bar(apuestas: list[dict], finde: tuple[date, date], ahora: datetime) -> dict:
    probs = [a.get("prob") for a in apuestas]
    conjunta = float(np.prod(probs)) if all(p is not None for p in probs) else None
    return {"actualizado": _iso(ahora), "finde": {"sabado": finde[0].isoformat(), "domingo": finde[1].isoformat()},
            "apuestas": apuestas, "prob_conjunta": None if conjunta is None else round(conjunta, 5)}
