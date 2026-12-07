"""Ligas extranjeras de football-data.co.uk para valorar mejor a los rivales de Champions."""
from pathlib import Path

import pandas as pd

from frp.datos.couk import URL, cargar_partidos, descargar
from frp.equipos_europa import nombre_europeo

LIGAS_EUROPA = ["E0", "D1", "I1", "F1", "N1", "P1", "B1", "T1", "SC0", "G1"]
TEMPORADAS_EUROPA = ["2324", "2425", "2526", "2627"]


def descargar_europa(destino: Path = Path("data/raw/europa"), temporadas=TEMPORADAS_EUROPA) -> list[Path]:
    """La temporada actual (la última) se vuelve a bajar siempre; las cerradas solo si faltan."""
    rutas = []
    for liga in LIGAS_EUROPA:
        for t in temporadas:
            ruta = Path(destino) / f"{liga}_{t}.csv"
            if t == temporadas[-1] or not ruta.exists():
                descargar(URL.format(temporada=t, liga=liga), ruta)
            rutas.append(ruta)
    return rutas


def cargar_europa(rutas: list[Path]) -> pd.DataFrame:
    partes = []
    for ruta in rutas:
        df = cargar_partidos([ruta], normalizador=nombre_europeo)
        liga = Path(ruta).stem.split("_")[0]
        partes.append(df.assign(competicion=liga, neutral=False))
    return pd.concat(partes, ignore_index=True) if partes else pd.DataFrame()
