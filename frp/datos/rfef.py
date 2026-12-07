"""Primera RFEF grupo 1 (TheSportsDB, clave pública de pruebas): para el 1X2 del CP Cacereño en la porra del bar.

El plan gratuito recorta casi todo, pero `eventsround` devuelve la jornada completa. Límite ~30 peticiones/minuto:
se espera `pausa` segundos entre peticiones. Las horas (`strTimestamp`) van en UTC.
"""
import json
import math
import os
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import httpx
import pandas as pd

URL = "https://www.thesportsdb.com/api/v1/json/123/eventsround.php"
LIGA = 5086
COMPETICION = "RFEF1"
DIAS_REFRESCO = 10
DIAS_ADELANTO = 14  # jornadas futuras: solo se refrescan las de las próximas 2 semanas
DIAS_REINTENTO_VACIA = 7  # una jornada vacía (calendario aún no publicado) se vuelve a pedir a la semana
_CAMPOS = ["idEvent", "strTimestamp", "strHomeTeam", "strAwayTeam", "intHomeScore", "intAwayScore", "intRound",
           "strStatus"]


@dataclass(frozen=True)
class PartidoRfef:
    id: str
    inicio_utc: datetime
    local: str
    visitante: str
    goles_local: int | None
    goles_visitante: int | None
    jornada: int | None

    @property
    def terminado(self) -> bool:
        return self.goles_local is not None and self.goles_visitante is not None


def _int(v) -> int | None:
    return None if v in (None, "") else int(v)


def _inicio(e: dict) -> datetime:
    return datetime.fromisoformat(e["strTimestamp"]).replace(tzinfo=timezone.utc)


def _hay_que_pedir(eventos: list | None, hoy: date, consultada: str | None = None) -> bool:
    if eventos is None:
        return True  # jornada nunca consultada
    if not eventos:  # vacía: puede que el calendario aún no esté publicado
        return consultada is None or (hoy - date.fromisoformat(consultada)).days >= DIAS_REINTENTO_VACIA
    for e in eventos:
        dia = _inicio(e).date()
        if hoy - timedelta(days=DIAS_REFRESCO) <= dia <= hoy + timedelta(days=DIAS_ADELANTO):
            return True  # recientes (pueden corregirse) o próximos (horarios)
        if _int(e.get("intHomeScore")) is None and dia < hoy:
            return True  # ya jugado y aún sin resultado
    return False


def _pedir(cliente: httpx.Client, params: dict, espera_429: float, intentos: int = 4) -> httpx.Response:
    for k in range(intentos):
        resp = cliente.get(URL, params=params)
        if resp.status_code != 429:
            return resp
        if k < intentos - 1:
            time.sleep(espera_429 * (k + 1))  # límite de peticiones: esperar y reintentar
    return resp


def descargar_rfef(temporada: str, carpeta: Path, cliente: httpx.Client, rondas=range(1, 61), pausa: float = 2.5,
                   hoy: date | None = None, espera_429: float = 30.0) -> Path:
    hoy = hoy or datetime.now(timezone.utc).date()
    ruta = Path(carpeta) / f"{temporada}.json"
    datos = json.loads(ruta.read_text()) if ruta.exists() else {"rondas": {}}
    datos.setdefault("consultas", {})
    pedidas = 0
    try:
        for r in rondas:
            if not _hay_que_pedir(datos["rondas"].get(str(r)), hoy, datos["consultas"].get(str(r))):
                continue
            if pedidas:
                time.sleep(pausa)
            resp = _pedir(cliente, {"id": LIGA, "r": r, "s": temporada}, espera_429)
            pedidas += 1
            if resp.status_code != 200:
                raise RuntimeError(f"TheSportsDB jornada {r}: HTTP {resp.status_code}")
            eventos = resp.json().get("events") or []
            datos["rondas"][str(r)] = [{k: e.get(k) for k in _CAMPOS} for e in eventos]
            datos["consultas"][str(r)] = hoy.isoformat()
    finally:  # lo ya descargado se guarda aunque se corte a medias
        ruta.parent.mkdir(parents=True, exist_ok=True)
        tmp = ruta.with_suffix(".tmp")
        tmp.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")))
        os.replace(tmp, ruta)
    return ruta


def cargar_rfef(carpeta: Path) -> list[PartidoRfef]:
    partidos: dict[str, PartidoRfef] = {}
    for ruta in sorted(Path(carpeta).glob("*.json")):
        for r, eventos in json.loads(ruta.read_text())["rondas"].items():
            for e in eventos:
                if not e.get("strTimestamp"):
                    continue  # sin fecha: no se puede situar en un fin de semana
                partidos[e["idEvent"]] = PartidoRfef(
                    id=str(e["idEvent"]), inicio_utc=_inicio(e), local=e["strHomeTeam"].strip(),
                    visitante=e["strAwayTeam"].strip(), goles_local=_int(e.get("intHomeScore")),
                    goles_visitante=_int(e.get("intAwayScore")), jornada=_int(e.get("intRound")))
    return sorted(partidos.values(), key=lambda p: (p.inicio_utc, p.id))


def a_dataframe(partidos: list[PartidoRfef]) -> pd.DataFrame:
    filas = [{"fecha": p.inicio_utc.date(), "local": p.local, "visitante": p.visitante,
              "goles_local": p.goles_local, "goles_visitante": p.goles_visitante,
              "cuota_1": math.nan, "cuota_x": math.nan, "cuota_2": math.nan,
              "competicion": COMPETICION, "neutral": False} for p in partidos if p.terminado]
    return pd.DataFrame(filas)
