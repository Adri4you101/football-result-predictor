"""Histórico de football-data.co.uk: resultados y cuotas."""
import io
import os
from datetime import date, datetime
from pathlib import Path

import httpx
import pandas as pd

from frp.equipos import normalizar

URL = "https://www.football-data.co.uk/mmz4281/{temporada}/{liga}.csv"
TEMPORADAS = ["2324", "2425", "2526", "2627"]
COLUMNAS = ["fecha", "local", "visitante", "goles_local", "goles_visitante", "cuota_1", "cuota_x", "cuota_2",
            "cuota_mas25", "cuota_menos25"]
# Solo cuotas previas que también existen en producción (fixtures.csv trae Avg y B365; nunca cierre de Pinnacle)
_PREFERENCIA_CUOTAS = ["Avg", "B365"]


def leer_csv_couk(contenido: bytes) -> pd.DataFrame:
    """Los CSV de co.uk empiezan con BOM UTF-8 y el resto es latin-1."""
    if contenido.startswith(b"\xef\xbb\xbf"):
        contenido = contenido[3:]
    return pd.read_csv(io.StringIO(contenido.decode("latin-1")))


def descargar(url: str, destino: Path, cliente: httpx.Client | None = None) -> Path:
    """Descarga un CSV de co.uk; solo sustituye el fichero si lo recibido es un CSV con partidos."""
    r = cliente.get(url) if cliente else httpx.get(url, timeout=30, follow_redirects=True)
    r.raise_for_status()
    try:
        df = leer_csv_couk(r.content)
    except Exception as e:
        raise ValueError(f"{url}: no es un CSV válido ({type(e).__name__})") from None
    if not {"HomeTeam", "AwayTeam"} <= set(df.columns):
        raise ValueError(f"{url}: CSV sin columnas de partidos")
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".tmp")
    tmp.write_bytes(r.content)
    os.replace(tmp, destino)
    return destino


def descargar_temporadas(temporadas: list[str] = TEMPORADAS, destino: Path = Path("data/raw"),
                         liga: str = "SP1", cliente: httpx.Client | None = None) -> list[Path]:
    """La temporada actual y la anterior se bajan siempre (al cambiar de temporada a la anterior aún le pueden
    faltar las últimas jornadas); las demás solo si faltan."""
    rutas = []
    for t in temporadas:
        ruta = Path(destino) / f"{liga}_{t}.csv"
        if t in temporadas[-2:] or not ruta.exists():
            try:
                descargar(URL.format(temporada=t, liga=liga), ruta, cliente=cliente)
            except Exception as e:
                if t == temporadas[-1]:
                    raise  # la temporada actual es imprescindible
                print(f"Aviso: no se pudo refrescar {liga} {t} ({type(e).__name__}); se usa la copia guardada")
        rutas.append(ruta)
    return rutas


def _fecha(texto: str) -> date:
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(texto.strip(), fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Fecha no reconocida: {texto!r}")


def extraer_cuotas(df: pd.DataFrame) -> pd.DataFrame:
    salida = pd.DataFrame(index=df.index, columns=["cuota_1", "cuota_x", "cuota_2"], dtype=float)
    for pref in _PREFERENCIA_CUOTAS:
        cols = [f"{pref}H", f"{pref}D", f"{pref}A"]
        if not all(c in df.columns for c in cols):
            continue
        bloque = df[cols].apply(pd.to_numeric, errors="coerce")
        faltan = salida.isna().any(axis=1) & bloque.notna().all(axis=1)
        salida.loc[faltan] = bloque.loc[faltan].to_numpy()
    return salida


def extraer_cuotas_goles(df: pd.DataFrame) -> pd.DataFrame:
    """Cuotas de más/menos 2,5 goles (media previa; si falta, Bet365)."""
    salida = pd.DataFrame(index=df.index, columns=["cuota_mas25", "cuota_menos25"], dtype=float)
    for pref in ("Avg", "B365"):
        cols = [f"{pref}>2.5", f"{pref}<2.5"]
        if not all(c in df.columns for c in cols):
            continue
        bloque = df[cols].apply(pd.to_numeric, errors="coerce")
        faltan = salida.isna().any(axis=1) & bloque.notna().all(axis=1)
        salida.loc[faltan] = bloque.loc[faltan].to_numpy()
    return salida


def cargar_partidos(rutas: list[Path], normalizador=normalizar) -> pd.DataFrame:
    partes = []
    for ruta in rutas:
        df = leer_csv_couk(Path(ruta).read_bytes())
        df = df.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
        if df.empty:
            continue
        p = pd.DataFrame({
            "fecha": df["Date"].map(_fecha),
            "local": df["HomeTeam"].map(normalizador),
            "visitante": df["AwayTeam"].map(normalizador),
            "goles_local": df["FTHG"].astype(int),
            "goles_visitante": df["FTAG"].astype(int),
        })
        partes.append(pd.concat([p, extraer_cuotas(df), extraer_cuotas_goles(df)], axis=1))
    if not partes:
        return pd.DataFrame(columns=COLUMNAS)
    return pd.concat(partes, ignore_index=True)[COLUMNAS].sort_values("fecha", kind="stable").reset_index(drop=True)
