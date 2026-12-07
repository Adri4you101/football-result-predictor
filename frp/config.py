"""Lectura de claves desde el entorno o un fichero .env local. Nunca imprime valores."""
import os
from pathlib import Path


def _leer_env_file(ruta: Path) -> dict[str, str]:
    valores: dict[str, str] = {}
    if not ruta.is_file():
        return valores
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        k, v = linea.split("=", 1)
        valores[k.strip()] = v.strip().strip('"').strip("'")
    return valores


def clave(nombre: str) -> str | None:
    valor = os.environ.get(nombre) or _leer_env_file(Path.cwd() / ".env").get(nombre)
    return valor or None
