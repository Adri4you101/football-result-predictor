"""Predicción de la jornada en el JSON que lee la web."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from frp.datos.fdorg import Partido
from frp.kicktipp import mejor_pronostico
from frp.modelo.dixon_coles import ModeloDC, lambdas, matriz
from frp.modelo.mercado import mezclar, prob_1x2, prob_implicitas

ULTIMOS_PARTIDOS_PERFIL = 10


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _marcador(i: int, j: int) -> str:
    return f"{i}-{j}"


def _top3(m: np.ndarray) -> list[dict]:
    orden = np.argsort(m, axis=None)[::-1][:3]
    return [{"marcador": _marcador(*np.unravel_index(k, m.shape)), "p": round(float(m.flat[k]), 4)} for k in orden]


def _ultimos5(historico: pd.DataFrame, equipo: str) -> str:
    jugados = historico[(historico["local"] == equipo) | (historico["visitante"] == equipo)].tail(5)
    letras = []
    for f in jugados.itertuples():
        propios, ajenos = ((f.goles_local, f.goles_visitante) if f.local == equipo
                           else (f.goles_visitante, f.goles_local))
        letras.append("V" if propios > ajenos else "E" if propios == ajenos else "D")
    return "".join(letras)


def _perfil(historico: pd.DataFrame, equipo: str, en_casa: bool) -> dict:
    col, gf, gc, sufijo = (("local", "goles_local", "goles_visitante", "casa") if en_casa
                           else ("visitante", "goles_visitante", "goles_local", "fuera"))
    recientes = historico[historico[col] == equipo].tail(ULTIMOS_PARTIDOS_PERFIL)
    media = lambda s: round(float(s.mean()), 2) if len(s) else None  # noqa: E731
    return {f"gf_{sufijo}": media(recientes[gf]), f"gc_{sufijo}": media(recientes[gc]),
            "ultimos5": _ultimos5(historico, equipo)}


def _entrada(id_, inicio_utc, local, visitante, jornada, m90, lh, la, rho, cuotas, peso_modelo, hist,
             prorroga=None, eliminatoria=None, evalua="90") -> dict:
    from frp.modelo.eliminatoria import matriz_final
    m = mezclar(m90, prob_implicitas(*cuotas) if cuotas else None, peso_modelo)  # cuotas = 1X2 a 90'
    if prorroga:
        m = matriz_final(m, *prorroga)
    (bi, bj), ep = mejor_pronostico(m, max_goles=9 if prorroga else 5)
    mi, mj = np.unravel_index(np.argmax(m), m.shape)
    p1, px, _ = prob_1x2(m)
    return {
        "id": id_,
        "inicio_utc": _iso(inicio_utc),
        "local": local,
        "visitante": visitante,
        "jornada": jornada,
        "prob": {"1": round(p1, 4), "X": round(px, 4), "2": round(1 - round(p1, 4) - round(px, 4), 4)},
        "top3": _top3(m),
        "mejor": {"marcador": _marcador(bi, bj), "puntos_esperados": round(ep, 2),
                  "mas_probable": _marcador(int(mi), int(mj))},
        "lambda": {"local": round(lh, 3), "visitante": round(la, 3)},
        "rho": round(rho, 4),
        "peso_modelo": peso_modelo,
        "cuotas": {"1": cuotas[0], "X": cuotas[1], "2": cuotas[2]} if cuotas else None,
        "perfil": {"local": _perfil(hist, local, True), "visitante": _perfil(hist, visitante, False)},
        "eliminatoria": eliminatoria,
        "evalua": evalua,
    }


def predecir(modelo: ModeloDC, partidos: list[Partido], cuotas: dict, peso_modelo: float,
             historico: pd.DataFrame, ahora: datetime | None = None) -> dict:
    ahora = ahora or datetime.now(timezone.utc)
    hist = historico.sort_values("fecha", kind="stable")
    salida = []
    for p in partidos:
        lh, la = lambdas(modelo, p.local, p.visitante)
        salida.append(_entrada(p.id, p.inicio_utc, p.local, p.visitante, p.jornada, matriz(lh, la, modelo.rho),
                               lh, la, modelo.rho, cuotas.get((p.local, p.visitante)), peso_modelo, hist))
    return {"actualizado": _iso(ahora), "competicion": "LaLiga", "partidos": salida}


def _tipo(p) -> str:
    if p.ronda in ("league-phase", "group-stage"):
        return "liga"
    if p.ronda == "final":
        return "final"
    return {1: "ida", 2: "vuelta"}.get(p.pierna, "unico")


def predecir_espn(modelo: ModeloDC, proximos: list, todos: list, peso_modelo: float, historico: pd.DataFrame,
                  competicion: str, ahora: datetime | None = None) -> dict:
    """Champions / Copa: Kicktipp puntúa tras prórroga y penaltis (los goles de la tanda suman)."""
    from frp.evaluacion import matriz_partido
    ahora = ahora or datetime.now(timezone.utc)
    hist = historico.sort_values("fecha", kind="stable")
    salida = []
    for p in proximos:
        m90, prorroga, ida, aviso = matriz_partido(modelo, p, todos)
        lh, la = (prorroga[0], prorroga[1]) if prorroga else lambdas(modelo, p.local, p.visitante, p.competicion, p.neutral)
        eliminatoria = {"tipo": _tipo(p), "ida": f"{ida[0]}-{ida[1]}" if ida else None, "aviso": aviso}
        salida.append(_entrada(p.id, p.inicio_utc, p.local, p.visitante, None, m90, lh, la, modelo.rho, p.cuotas,
                               peso_modelo, hist, prorroga, eliminatoria, "penaltis"))
    return {"actualizado": _iso(ahora), "competicion": competicion, "partidos": salida}


def escribir_json_atomico(datos: dict, ruta: Path) -> None:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1))
        os.replace(tmp, ruta)
    finally:
        tmp.unlink(missing_ok=True)
