"""Avisos a Telegram cuando sale el once confirmado (fase 3).

Cada 10 minutos (GitHub Actions) se mira si algún partido empieza en menos de una hora y aún no se ha avisado.
`python -m frp.avisos` solo hace esa comprobación (sin dependencias, para que el run vacío dure segundos) y
escribe `hay=true|false` en $GITHUB_OUTPUT. Si hay alguno, `python -m frp avisar` recalcula todo; cuando el once
ya es confirmado, manda un mensaje y lo apunta en data/avisos.json para no volver a consultarlo.

El token y el chat van en TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID (.env o secretos), nunca en el repo ni en logs.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

WEB = Path("site/data")
AVISOS = Path("data/avisos.json")
COMPETICIONES = {"laliga": "LaLiga", "champions": "Champions", "copa": "Copa"}
ANTES = timedelta(minutes=60)
MADRID = ZoneInfo("Europe/Madrid")
URL_WEB = "https://adri4you101.github.io/football-result-predictor/"


def _inicio(p: dict) -> datetime:
    return datetime.fromisoformat(p["inicio_utc"].replace("Z", "+00:00"))


def _clave(comp: str, p: dict) -> str:
    return f"{comp}:{p['id']}"


def leer_datos(web: Path = WEB) -> dict[str, dict]:
    salida = {}
    for comp in COMPETICIONES:
        ruta = web / f"{comp}.json"
        if ruta.exists():
            salida[comp] = json.loads(ruta.read_text())
    return salida


def leer_avisados(ruta: Path = AVISOS) -> dict[str, str]:
    return json.loads(ruta.read_text()) if ruta.exists() else {}


def pendientes(datos: dict[str, dict], avisados, ahora: datetime, antes: timedelta = ANTES) -> list[tuple[str, dict]]:
    """Partidos que empiezan en (ahora, ahora + antes] y de los que aún no se ha avisado del once confirmado."""
    return [(comp, p) for comp, d in datos.items() for p in d.get("partidos", [])
            if ahora < _inicio(p) <= ahora + antes and _clave(comp, p) not in avisados]


def _ausentes(alineacion: dict, lado: str) -> list[str]:
    a = (alineacion.get(lado) or {}).get("ausentes") or {}
    return list(a.get("ataque", [])) + list(a.get("defensa", []))


def texto_aviso(comp: str, nuevo: dict, previo: dict | None) -> str:
    hora = _inicio(nuevo).astimezone(MADRID).strftime("%H:%M")
    mejor = nuevo["mejor"]["marcador"]
    antes = (previo or {}).get("mejor", {}).get("marcador")
    cambio = "sin cambios" if antes in (None, mejor) else f"antes {antes}"
    p = nuevo["prob"]
    lineas = [f"⚽ Once confirmado · {COMPETICIONES[comp]} {hora}",
              f"{nuevo['local']} – {nuevo['visitante']}",
              f"Pon {mejor} ({cambio}) · {p['1']:.0%} / {p['X']:.0%} / {p['2']:.0%}"]
    ali = nuevo.get("alineacion") or {}
    for lado, equipo in (("local", nuevo["local"]), ("visitante", nuevo["visitante"])):
        faltan = _ausentes(ali, lado)
        if faltan:
            lineas.append(f"Sin titulares habituales en {equipo}: {', '.join(faltan)}")
    return "\n".join(lineas)


def enviar_telegram(token: str, chat: str, texto: str, cliente=None) -> None:
    """Envía el mensaje. Los errores nunca llevan la URL (contiene el token)."""
    import httpx
    cliente = cliente or httpx.Client(timeout=20)
    try:
        r = cliente.post(f"https://api.telegram.org/bot{token}/sendMessage",
                         json={"chat_id": chat, "text": texto, "disable_web_page_preview": True})
    except httpx.HTTPError as e:
        raise RuntimeError(f"Telegram: fallo de red ({type(e).__name__})") from None
    if r.status_code != 200:
        raise RuntimeError(f"Telegram: error HTTP {r.status_code}")


def _escribir(avisados: dict, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp")
    tmp.write_text(json.dumps(dict(sorted(avisados.items())), indent=1))
    os.replace(tmp, ruta)


def avisar(predecir, ahora: datetime, token: str | None, chat: str | None,
           web: Path = WEB, ruta_avisos: Path = AVISOS) -> int:
    """Si hay partidos pendientes: recalcula (`predecir`) y avisa de los que ya tienen el once confirmado."""
    avisados = leer_avisados(ruta_avisos)
    antes = leer_datos(web)
    pend = pendientes(antes, avisados, ahora)
    if not pend:
        print("Avisos: ningún partido pendiente en la próxima hora")
        return 0
    fallo = predecir()
    despues = leer_datos(web)
    mensajes, claves = [], []
    for comp, previo in pend:
        nuevo = next((p for p in despues.get(comp, {}).get("partidos", []) if p["id"] == previo["id"]), None)
        if nuevo and (nuevo.get("alineacion") or {}).get("estado") == "confirmada":
            mensajes.append(texto_aviso(comp, nuevo, previo))
            claves.append((_clave(comp, nuevo), nuevo["inicio_utc"]))
    print(f"Avisos: {len(pend)} pendientes, {len(mensajes)} con once confirmado")
    if not mensajes:
        return 1 if fallo else 0
    if not (token and chat):
        print("Avisos: faltan TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID; no se marca nada como avisado")
        print("\n\n".join(mensajes))
        return 1
    enviar_telegram(token, chat, "\n\n".join(mensajes) + f"\n\n{URL_WEB}")
    limite = ahora - timedelta(days=3)  # no acumular partidos viejos
    avisados = {k: v for k, v in avisados.items() if datetime.fromisoformat(v.replace("Z", "+00:00")) > limite}
    avisados.update(claves)
    _escribir(avisados, ruta_avisos)
    return 1 if fallo else 0


def main() -> int:
    hay = bool(pendientes(leer_datos(), leer_avisados(), datetime.now(timezone.utc)))
    print(f"hay={'true' if hay else 'false'}")
    salida = os.environ.get("GITHUB_OUTPUT")
    if salida:
        with open(salida, "a") as f:
            f.write(f"hay={'true' if hay else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
