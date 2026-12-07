"""Ligas extranjeras de football-data.co.uk para valorar mejor a los rivales de Champions."""
from pathlib import Path

import pandas as pd

from frp.datos.couk import URL, cargar_partidos, descargar
from frp.equipos_europa import nombre_europeo

LIGAS_EUROPA = ["E0", "D1", "I1", "F1", "N1", "P1", "B1", "T1", "SC0", "G1"]
TEMPORADAS_EUROPA = ["2324", "2425", "2526", "2627"]


def descargar_europa(destino: Path = Path("data/raw/europa"), temporadas=TEMPORADAS_EUROPA, ligas=LIGAS_EUROPA,
                     cliente=None) -> list[str]:
    """La temporada actual y la anterior se vuelven a bajar siempre; las cerradas solo si faltan.
    Cada liga va por separado: devuelve la lista de las que fallaron (se conserva su fichero anterior)."""
    fallos = []
    for liga in ligas:
        for t in temporadas:
            ruta = Path(destino) / f"{liga}_{t}.csv"
            if t in temporadas[-2:] or not ruta.exists():  # actual y anterior siempre (cambio de temporada)
                try:
                    descargar(URL.format(temporada=t, liga=liga), ruta, cliente=cliente)
                except Exception as e:
                    fallos.append(f"{liga}_{t}")
                    print(f"Liga {liga} {t}: ERROR {type(e).__name__}: {e}")
    return fallos


def cargar_europa(rutas: list[Path]) -> pd.DataFrame:
    partes = []
    for ruta in rutas:
        try:
            df = cargar_partidos([ruta], normalizador=nombre_europeo)
        except Exception as e:  # un fichero roto no debe tumbar Champions y Copa
            print(f"Aviso: se ignora {Path(ruta).stem} ({type(e).__name__})")
            continue
        partes.append(df.assign(competicion=Path(ruta).stem.split("_")[0], neutral=False))
    return pd.concat(partes, ignore_index=True) if partes else pd.DataFrame()
