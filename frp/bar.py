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


def construir_bar(partidos_laliga, modelo_laliga, cuotas: dict, peso_modelo: float, partidos_rfef, modelo_rfef,
                  ahora: datetime, acierto_rfef: dict | None = None) -> dict:
    """Las tres apuestas del fin de semana. Madrid y Barça: matriz de LaLiga mezclada con las cuotas (como la web);
    Cacereño: Dixon-Coles de la Primera RFEF grupo 1 (sin cuotas)."""
    from frp.modelo.dixon_coles import lambdas, matriz
    from frp.modelo.mercado import mezclar, prob_1x2, prob_implicitas

    finde = fin_de_semana(ahora)
    apuestas = []
    for equipo in EQUIPOS_EXACTO:
        p = partido_en_finde(partidos_laliga, equipo, finde)
        if p is None:
            apuestas.append({"equipo": equipo, "partido": None, "tipo": "exacto", "pronostico": None, "prob": None,
                             "aviso": "No juega en LaLiga este sábado ni domingo"})
            continue
        c = cuotas.get((p.local, p.visitante))
        m = mezclar(matriz(*lambdas(modelo_laliga, p.local, p.visitante), modelo_laliga.rho),
                    prob_implicitas(*c) if c else None, peso_modelo)
        pron, prob = apuesta_exacto(m)
        apuestas.append({"equipo": equipo, "partido": info_partido(p), "tipo": "exacto", "pronostico": pron,
                         "prob": round(prob, 4)})
    p = partido_en_finde([x for x in partidos_rfef if not x.terminado], CACERENO, finde)
    if p is None:
        apuestas.append({"equipo": CACERENO, "partido": None, "tipo": "1X2", "pronostico": None, "prob": None,
                         "aviso": "No juega este sábado ni domingo"})
    else:
        probs = prob_1x2(matriz(*lambdas(modelo_rfef, p.local, p.visitante), modelo_rfef.rho))
        pron, prob = apuesta_1x2(probs)
        apuestas.append({"equipo": CACERENO, "partido": info_partido(p), "tipo": "1X2", "pronostico": pron,
                         "prob": round(prob, 4),
                         "prob_1x2": {k: round(v, 4) for k, v in zip(("1", "X", "2"), probs)},
                         "acierto_historico": acierto_rfef})
    return prediccion_bar(apuestas, finde, ahora)
