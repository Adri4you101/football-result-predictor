"""JSON no oficiales del scoreboard de ESPN: Champions y Copa del Rey (partidos, resultados, cuotas)."""
import json
import math
import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import httpx
import pandas as pd

from frp.equipos import EquipoDesconocido, normalizar

URL = "https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/scoreboard"
LIGAS = {"Champions": "uefa.champions", "Copa": "esp.copa_del_rey"}
_ESTADOS = {"STATUS_FULL_TIME": "FT", "STATUS_FINAL_AET": "AET", "STATUS_FINAL_PEN": "PEN"}


@dataclass(frozen=True)
class PartidoEspn:
    id: str
    competicion: str
    inicio_utc: datetime
    local: str
    visitante: str
    ronda: str
    pierna: int | None
    neutral: bool
    estado: str  # SCHEDULED, FT, AET, PEN u otro estado ESPN sin prefijo
    goles_local: int | None
    goles_visitante: int | None
    penaltis_local: int | None
    penaltis_visitante: int | None
    cuotas: tuple[float, float, float] | None
    goles90: tuple[int, int] | None = None  # en partidos con prórroga, reconstruido con los minutos de los goles

    @property
    def terminado(self) -> bool:
        return self.estado in ("FT", "AET", "PEN")


def americana_a_decimal(ml) -> float:
    if isinstance(ml, str):
        ml = ml.strip().upper()
        if ml == "EVEN":
            return 2.0
        ml = int(ml)
    return 1 + ml / 100 if ml > 0 else 1 + 100 / abs(ml)


def nombre_equipo(nombre_espn: str) -> str:
    """Equipos españoles al nombre canónico; extranjeros y de categorías inferiores, tal cual."""
    try:
        return normalizar(nombre_espn)
    except EquipoDesconocido:
        return nombre_espn.strip()


def _cuotas(comp: dict) -> tuple[float, float, float] | None:
    odds = comp.get("odds") or []
    ml = (odds[0] or {}).get("moneyline") if odds else None
    if not ml:
        return None
    valores = []
    for lado in ("home", "draw", "away"):
        bloque = ml.get(lado) or {}
        texto = (bloque.get("close") or {}).get("odds") or (bloque.get("open") or {}).get("odds")
        if not texto:
            return None
        try:
            valores.append(round(americana_a_decimal(texto), 3))
        except ValueError:
            return None
    return tuple(valores)


def _pierna(comp: dict) -> int | None:
    for nota in comp.get("notes") or []:
        texto = (nota.get("headline") or "").lower()
        if texto.startswith("1st leg"):
            return 1
        if texto.startswith("2nd leg"):
            return 2
    return None


def _int(v) -> int | None:
    return None if v is None or v == "" else int(v)


def parsear_scoreboard(datos: dict, competicion: str) -> list[PartidoEspn]:
    salida = []
    for e in datos.get("events", []):
        comp = e["competitions"][0]
        lados = {c["homeAway"]: c for c in comp["competitors"]}
        h, a = lados["home"], lados["away"]
        nombre_estado = comp["status"]["type"]["name"]
        estado = _ESTADOS.get(nombre_estado, nombre_estado.removeprefix("STATUS_"))
        jugado = estado in ("FT", "AET", "PEN")
        salida.append(PartidoEspn(
            id=str(e["id"]),
            competicion=competicion,
            inicio_utc=datetime.fromisoformat(e["date"].replace("Z", "+00:00")),
            local=nombre_equipo(h["team"]["displayName"]),
            visitante=nombre_equipo(a["team"]["displayName"]),
            ronda=(e.get("season") or {}).get("slug") or "",
            pierna=_pierna(comp),
            neutral=bool(comp.get("neutralSite")),
            estado=estado,
            goles_local=_int(h.get("score")) if jugado else None,
            goles_visitante=_int(a.get("score")) if jugado else None,
            penaltis_local=_int(h.get("shootoutScore")),
            penaltis_visitante=_int(a.get("shootoutScore")),
            cuotas=_cuotas(comp),
            goles90=tuple(comp["goles90"]) if comp.get("goles90") else None,
        ))
    return salida


def pedir_dia(liga_espn: str, dia: date, cliente: httpx.Client) -> dict:
    try:
        r = cliente.get(URL.format(liga=liga_espn), params={"dates": dia.strftime("%Y%m%d")})
    except httpx.HTTPError as e:
        raise RuntimeError(f"ESPN {liga_espn} {dia}: error de red ({type(e).__name__})") from None
    if r.status_code != 200:
        raise RuntimeError(f"ESPN {liga_espn} {dia}: HTTP {r.status_code}")
    return r.json()


def partidos_dia(competicion: str, dia: date, cliente: httpx.Client) -> list[PartidoEspn]:
    return parsear_scoreboard(pedir_dia(LIGAS[competicion], dia, cliente), competicion)


# ---------------------------------------------------------------- caché e histórico
DIAS_REFRESCO = 7
COLUMNAS_DF = ["fecha", "local", "visitante", "goles_local", "goles_visitante", "cuota_1", "cuota_x", "cuota_2",
               "competicion", "neutral", "ronda", "pierna"]


def _minuto(texto: str) -> int:
    """"45'+3'" -> 45, "112'" -> 112."""
    return int(texto.split("'")[0])


def _goles_90(c: dict) -> list[int] | None:
    """Marcador a los 90' (con descuento) a partir de los goles con minuto. ESPN apunta los goles en propia
    puerta al equipo beneficiado (comprobado: la suma coincide con el marcador en 30 partidos)."""
    detalles = c.get("details")
    if not detalles:
        return None
    ids = {x["homeAway"]: x["team"].get("id") for x in c["competitors"]}
    goles = {"home": 0, "away": 0}
    for d in detalles:
        if not d.get("scoringPlay") or d.get("shootout"):
            continue
        try:
            if _minuto(d["clock"]["displayValue"]) > 90:
                continue
        except (KeyError, ValueError):
            return None
        lado = "home" if d.get("team", {}).get("id") == ids["home"] else "away"
        goles[lado] += 1
    return [goles["home"], goles["away"]]


def _recortar(datos: dict) -> dict:
    """Solo lo que usamos: el JSON completo de ESPN pesa ~100 KB por día."""
    eventos = []
    for e in datos.get("events", []):
        c = e["competitions"][0]
        comp = {
            "neutralSite": c.get("neutralSite"),
            "status": {"type": {"name": c["status"]["type"]["name"]}},
            "notes": [{"headline": n.get("headline")} for n in c.get("notes") or []],
            "competitors": [{"homeAway": x["homeAway"], "score": x.get("score"),
                             **({"shootoutScore": x["shootoutScore"]} if "shootoutScore" in x else {}),
                             "team": {"id": x["team"].get("id"), "displayName": x["team"]["displayName"]}} for x in c["competitors"]],
        }
        ml = ((c.get("odds") or [{}])[0] or {}).get("moneyline")
        if ml:
            comp["odds"] = [{"moneyline": {k: {p: {"odds": ml[k][p]["odds"]} for p in ("open", "close")
                                               if ((ml[k] or {}).get(p) or {}).get("odds")}
                                           for k in ("home", "away", "draw") if ml.get(k)}}]
        if c["status"]["type"]["name"] in ("STATUS_FINAL_AET", "STATUS_FINAL_PEN"):
            g90 = _goles_90(c)
            if g90 is not None:
                comp["goles90"] = g90
        eventos.append({"id": e["id"], "date": e["date"], "season": {"slug": (e.get("season") or {}).get("slug")},
                        "competitions": [comp]})
    return {"events": eventos}


def _conservar_cuotas(nuevo: dict, anterior: dict) -> dict:
    """ESPN borra las cuotas al jugarse el partido: se conservan las que ya teníamos."""
    viejas = {e["id"]: e["competitions"][0]["odds"] for e in anterior.get("events", []) if e["competitions"][0].get("odds")}
    for e in nuevo["events"]:
        if not e["competitions"][0].get("odds") and e["id"] in viejas:
            e["competitions"][0]["odds"] = viejas[e["id"]]
    return nuevo


def descargar_rango(competicion: str, desde: date, hasta: date, carpeta: Path, cliente: httpx.Client,
                    hoy: date | None = None) -> None:
    hoy = hoy or datetime.now(timezone.utc).date()
    destino = Path(carpeta) / competicion
    destino.mkdir(parents=True, exist_ok=True)
    indice_vacios = destino / "_dias_sin_partidos.txt"
    vacios = set(indice_vacios.read_text().split()) if indice_vacios.exists() else set()
    try:
        dia = desde
        while dia <= hasta:
            clave = f"{dia:%Y%m%d}"
            ruta = destino / f"{clave}.json"
            antiguo = dia < hoy - timedelta(days=DIAS_REFRESCO)
            if not (antiguo and (ruta.exists() or clave in vacios)):
                nuevo = _recortar(pedir_dia(LIGAS[competicion], dia, cliente))
                if ruta.exists():
                    nuevo = _conservar_cuotas(nuevo, json.loads(ruta.read_text()))
                if nuevo["events"]:
                    tmp = ruta.with_suffix(".tmp")
                    tmp.write_text(json.dumps(nuevo, ensure_ascii=False, separators=(",", ":")))
                    os.replace(tmp, ruta)
                    vacios.discard(clave)
                elif antiguo or dia < hoy:
                    vacios.add(clave)
            dia += timedelta(days=1)
    finally:  # el índice se guarda aunque la descarga se corte a medias
        indice_vacios.write_text("\n".join(sorted(vacios)) + ("\n" if vacios else ""))


def cargar(carpeta_competicion: Path) -> list[PartidoEspn]:
    carpeta = Path(carpeta_competicion)
    salida: dict[str, PartidoEspn] = {}
    for ruta in sorted(carpeta.glob("*.json")):
        for p in parsear_scoreboard(json.loads(ruta.read_text()), carpeta.name):
            salida[p.id] = p
    return sorted(salida.values(), key=lambda p: (p.inicio_utc, p.id))


def resultado_kicktipp(p: PartidoEspn) -> tuple[int, int]:
    """Resultado que puntúa Kicktipp en Champions y Copa: prórroga incluida y goles de la tanda sumados."""
    return p.goles_local + (p.penaltis_local or 0), p.goles_visitante + (p.penaltis_visitante or 0)


def a_dataframe(partidos: list[PartidoEspn]) -> pd.DataFrame:
    """Resultados a los 90' para ajustar el modelo: los FT tal cual y los AET/PEN con su marcador a 90'
    reconstruido (si no se pudo reconstruir, se descartan)."""
    filas = [{
        "fecha": p.inicio_utc.date(), "local": p.local, "visitante": p.visitante,
        "goles_local": p.goles_local, "goles_visitante": p.goles_visitante,
        "cuota_1": p.cuotas[0] if p.cuotas else math.nan, "cuota_x": p.cuotas[1] if p.cuotas else math.nan,
        "cuota_2": p.cuotas[2] if p.cuotas else math.nan,
        "competicion": p.competicion, "neutral": p.neutral, "ronda": p.ronda, "pierna": p.pierna,
    } for p in partidos if p.estado == "FT"] + [{
        "fecha": p.inicio_utc.date(), "local": p.local, "visitante": p.visitante,
        "goles_local": p.goles90[0], "goles_visitante": p.goles90[1],
        "cuota_1": p.cuotas[0] if p.cuotas else math.nan, "cuota_x": p.cuotas[1] if p.cuotas else math.nan,
        "cuota_2": p.cuotas[2] if p.cuotas else math.nan,
        "competicion": p.competicion, "neutral": p.neutral, "ronda": p.ronda, "pierna": p.pierna,
    } for p in partidos if p.estado in ("AET", "PEN") and p.goles90]
    return pd.DataFrame(filas, columns=COLUMNAS_DF)
