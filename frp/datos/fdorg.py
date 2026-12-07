"""Calendario de football-data.org y cuotas de próximos partidos (fixtures.csv de co.uk)."""
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import zlib
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

from frp.datos.couk import descargar, extraer_cuotas, extraer_cuotas_goles, leer_csv_couk
from frp.equipos import normalizar

URL_PARTIDOS = "https://api.football-data.org/v4/competitions/{comp}/matches"
URL_FIXTURES = "https://www.football-data.co.uk/fixtures.csv"
ESTADOS_PENDIENTES = {"SCHEDULED", "TIMED"}


@dataclass(frozen=True)
class Partido:
    id: int
    inicio_utc: datetime
    local: str
    visitante: str
    jornada: int | None


def proximos_partidos(token: str, dias: int = 10, cliente: httpx.Client | None = None,
                      competicion: str = "PD", hoy: date | None = None) -> list[Partido]:
    hoy = hoy or datetime.now(timezone.utc).date()
    params = {"dateFrom": hoy.isoformat(), "dateTo": (hoy + timedelta(days=dias)).isoformat()}
    propio = cliente is None
    c = cliente or httpx.Client(timeout=30)
    try:
        r = c.get(URL_PARTIDOS.format(comp=competicion), params=params, headers={"X-Auth-Token": token})
    except httpx.HTTPError as e:  # sin URL ni cabeceras en el mensaje
        raise RuntimeError(f"football-data.org: error de red ({type(e).__name__})") from None
    finally:
        if propio:
            c.close()
    if r.status_code != 200:
        raise RuntimeError(f"football-data.org: HTTP {r.status_code}")
    partidos = []
    for m in r.json()["matches"]:
        if m["status"] not in ESTADOS_PENDIENTES:
            continue
        partidos.append(Partido(
            id=int(m["id"]),
            inicio_utc=datetime.fromisoformat(m["utcDate"].replace("Z", "+00:00")),
            local=normalizar(m["homeTeam"]["name"]),
            visitante=normalizar(m["awayTeam"]["name"]),
            jornada=m.get("matchday"),
        ))
    return sorted(partidos, key=lambda p: (p.inicio_utc, p.id))


def descargar_fixtures(destino: Path = Path("data/raw/fixtures.csv")) -> Path:
    return descargar(URL_FIXTURES, destino)


def cuotas_proximas(ruta_fixtures_csv: Path, liga: str = "SP1") -> dict[tuple[str, str], tuple[float, float, float]]:
    df = leer_csv_couk(Path(ruta_fixtures_csv).read_bytes())
    df = df[df["Div"] == liga]
    cuotas = extraer_cuotas(df)
    salida = {}
    for idx, fila in df.iterrows():
        c = cuotas.loc[idx]
        if c.isna().any() or (c <= 1.0).any():  # cuota ≤ 1 = imposible: se ignora (igual que la web)
            continue
        salida[(normalizar(fila["HomeTeam"]), normalizar(fila["AwayTeam"]))] = tuple(float(x) for x in c)
    return salida


def partidos_de_fixtures(ruta_fixtures_csv: Path, liga: str = "SP1") -> list[Partido]:
    """Calendario de respaldo (sin clave): fixtures.csv de co.uk, con horas del Reino Unido."""
    df = leer_csv_couk(Path(ruta_fixtures_csv).read_bytes())
    df = df[df["Div"] == liga]
    londres = ZoneInfo("Europe/London")
    partidos = []
    for f in df.itertuples():
        try:
            local_dt = datetime.strptime(f"{f.Date} {f.Time}", "%d/%m/%Y %H:%M").replace(tzinfo=londres)
        except (TypeError, ValueError):
            print(f"Aviso: {f.HomeTeam}-{f.AwayTeam} sin fecha/hora válida en fixtures.csv; se salta")
            continue
        local, visitante = normalizar(f.HomeTeam), normalizar(f.AwayTeam)
        clave = f"{f.Date}|{local}|{visitante}".encode()
        partidos.append(Partido(zlib.crc32(clave), local_dt.astimezone(timezone.utc), local, visitante, None))
    return sorted(partidos, key=lambda p: (p.inicio_utc, p.id))


def cuotas_goles_proximas(ruta_fixtures_csv: Path, liga: str = "SP1") -> dict[tuple[str, str], tuple[float, float]]:
    """(cuota más de 2,5, cuota menos de 2,5) de los próximos partidos."""
    df = leer_csv_couk(Path(ruta_fixtures_csv).read_bytes())
    df = df[df["Div"] == liga]
    cuotas = extraer_cuotas_goles(df)
    return {(normalizar(f["HomeTeam"]), normalizar(f["AwayTeam"])): tuple(float(x) for x in cuotas.loc[idx])
            for idx, f in df.iterrows() if not cuotas.loc[idx].isna().any()}
