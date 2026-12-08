"""BSD / Bzzoiro (sports.bzzoiro.com, API v2): alineaciones previstas y confirmadas, bajas y cuotas.

Licencia: se permite guardar para uso interno y mostrar en nuestra app; no redistribuir los datos en bruto.
Plan gratis: 7.500 peticiones/día. La clave va en BZZOIRO_API_KEY (.env / secreto de Actions), nunca en el repo.
"""
import difflib
import json
import os
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

import httpx

from frp.equipos import EquipoDesconocido, normalizar

BASE = "https://sports.bzzoiro.com/api/v2/"
LIGAS = {"LaLiga": 3, "Champions": 7, "Copa": 41}
MARGEN_HORA = timedelta(hours=3)
UMBRAL_PARECIDO = 0.55
_RUIDO = {"fc", "cf", "sc", "ac", "ssc", "losc", "rc", "sk", "club", "kv", "fk", "afc", "as", "cd", "ud", "sd", "rcd",
          "1", "de", "the"}


def _clave(nombre: str) -> str:
    try:
        nombre = normalizar(nombre)  # los españoles, por la tabla de alias
    except EquipoDesconocido:
        pass
    sin_acentos = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().lower()
    sin_acentos = sin_acentos.replace("munchen", "munich").replace("praha", "prague").replace(".", " ")
    return " ".join(t for t in sin_acentos.replace("-", " ").split() if t not in _RUIDO)


def parecido(a: str, b: str) -> float:
    ka, kb = _clave(a), _clave(b)
    if ka == kb:
        return 1.0
    if ka and kb and (ka in kb or kb in ka):
        return 0.9
    return difflib.SequenceMatcher(None, ka, kb).ratio()


def _inicio(e: dict) -> datetime:
    return datetime.fromisoformat(e["event_date"].replace("Z", "+00:00"))


def emparejar(partidos: list[tuple[str, str, datetime]], eventos: list[dict]) -> dict[tuple[str, str], dict]:
    """Empareja cada (local, visitante, inicio_utc) con el evento de BSD que empieza a la misma hora (±3 h) y cuyos
    nombres más se parecen. Así no hace falta una tabla de nombres BSD ↔ nuestros."""
    salida = {}
    for local, visitante, inicio in partidos:
        mejor, puntuacion = None, 0.0
        for e in eventos:
            if abs(_inicio(e) - inicio) > MARGEN_HORA:
                continue
            p = min(parecido(local, e["home_team"]), parecido(visitante, e["away_team"]))
            if p > puntuacion:
                mejor, puntuacion = e, p
        if mejor is not None and puntuacion >= UMBRAL_PARECIDO:
            salida[(local, visitante)] = mejor
    return salida


class ClienteBsd:
    def __init__(self, token: str, cliente: httpx.Client | None = None):
        self._c = cliente or httpx.Client(base_url=BASE, timeout=30)
        self._h = {"Authorization": f"Token {token}"}

    def _get(self, ruta: str, params: dict | None = None) -> dict:
        try:
            r = self._c.get(ruta if ruta.startswith("http") else BASE + ruta, params=params, headers=self._h)
        except httpx.HTTPError as e:  # sin URL ni cabeceras (llevan la clave)
            raise RuntimeError(f"BSD: error de red ({type(e).__name__})") from None
        if r.status_code != 200:
            raise RuntimeError(f"BSD {ruta.split('?')[0]}: HTTP {r.status_code}")
        return r.json()

    def eventos(self, competicion: str, desde, hasta, estado: str | None = None) -> list[dict]:
        params = {"league_id": LIGAS[competicion], "date_from": desde.isoformat(), "date_to": hasta.isoformat()}
        if estado:
            params["status"] = estado
        salida, ruta = [], "events/"
        while ruta:
            d = self._get(ruta, params)
            salida += d.get("results", [])
            ruta, params = d.get("next"), None
            if ruta and not ruta.startswith(BASE):  # la clave solo viaja a BSD
                raise RuntimeError("BSD: paginación fuera de BSD; se para")
        return salida

    def cuotas(self, evento_id: int) -> dict:
        return self._get(f"events/{evento_id}/odds/").get("odds") or {}

    def alineacion(self, evento_id: int, cache: Path | None = None) -> dict:
        """Alineación (prevista o confirmada) y bajas. Las confirmadas de partidos terminados se guardan en caché."""
        ruta = Path(cache) / f"{evento_id}.json" if cache else None
        if ruta and ruta.exists():
            return json.loads(ruta.read_text())
        d = self._get(f"events/{evento_id}/lineups/")
        if ruta and d.get("lineup_status") == "confirmed":
            ruta.parent.mkdir(parents=True, exist_ok=True)
            tmp = ruta.with_suffix(".tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
            os.replace(tmp, ruta)
        return d


def _cuotas_evento(cliente, evento_id: int):
    o = cliente.cuotas(evento_id) or {}
    uno = tuple(o.get(k) for k in ("home_win", "draw", "away_win"))
    goles = tuple(o.get(k) for k in ("over_25_goals", "under_25_goals"))
    valido = lambda t: all(isinstance(x, (int, float)) and x > 1.0 for x in t)  # noqa: E731
    return (tuple(float(x) for x in uno) if valido(uno) else None,
            tuple(float(x) for x in goles) if valido(goles) else None)


def contexto_bsd(cliente, competicion: str, partidos: list[tuple[str, str, datetime]], regs: list[dict],
                 ahora: datetime | None = None) -> dict[tuple[str, str], dict]:
    """Para cada partido nuestro emparejado en BSD: alineación resumida (prevista/confirmada, ausentes, bajas) y
    cuotas frescas (1X2 y más/menos 2,5). Los que no se emparejan no aparecen."""
    from frp.alineaciones import resumen_alineacion
    if not partidos:
        return {}
    inicios = [p[2] for p in partidos]
    eventos = cliente.eventos(competicion, min(inicios).date() - timedelta(days=1), max(inicios).date() + timedelta(days=1))
    salida = {}
    for (local, visitante), e in emparejar(partidos, eventos).items():
        try:  # cada partido por separado: un 429 o un 404 no deja sin datos a los demás
            cuotas, goles = _cuotas_evento(cliente, e["id"])
        except Exception as err:
            print(f"BSD {local}-{visitante}: sin cuotas ({type(err).__name__})")
            cuotas = goles = None
        try:
            alineacion = resumen_alineacion(cliente.alineacion(e["id"]), regs, antes=_inicio(e))
        except Exception as err:
            print(f"BSD {local}-{visitante}: sin alineación ({type(err).__name__})")
            alineacion = None
        salida[(local, visitante)] = {"alineacion": alineacion, "cuotas": cuotas, "cuotas_goles": goles}
    return salida
