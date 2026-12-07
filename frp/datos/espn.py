"""JSON no oficiales del scoreboard de ESPN: Champions y Copa del Rey (partidos, resultados, cuotas)."""
from dataclasses import dataclass
from datetime import date, datetime

import httpx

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
