"""Sonda manual (fase 0): qué cubre de verdad cada fuente gratuita.

Uso: .venv/bin/python scripts/comprobar_fuentes.py
Lee las claves de .env / entorno. Nunca imprime claves ni URLs con claves.
"""
import io

import httpx
import pandas as pd

from frp.config import clave

T = 20.0


def seccion(titulo: str) -> None:
    print(f"\n=== {titulo} ===")


def api_football(key: str) -> None:
    h = {"x-apisports-key": key}
    base = "https://v3.football.api-sports.io"
    with httpx.Client(headers=h, timeout=T) as c:
        st = c.get(f"{base}/status").json().get("response", {})
        print("plan:", st.get("subscription", {}).get("plan"), "| peticiones hoy:", st.get("requests"))
        for liga, nombre in [(140, "LaLiga"), (143, "Copa del Rey"), (2, "Champions"), (435, "Primera RFEF")]:
            r = c.get(f"{base}/leagues", params={"id": liga}).json()
            if r.get("errors"):
                print(nombre, "errores:", r["errors"])
                continue
            temporadas = r["response"][0]["seasons"] if r["response"] else []
            print(f"{nombre}: temporadas {[s['year'] for s in temporadas][-4:]}, "
                  f"actual={[s['year'] for s in temporadas if s.get('current')]}, "
                  f"lineups={[s['coverage']['fixtures']['lineups'] for s in temporadas][-4:]}")
        actual = 2026
        r = c.get(f"{base}/fixtures", params={"league": 140, "season": actual, "last": 3}).json()
        if r.get("errors"):
            print("fixtures temporada actual -> errores:", r["errors"])
            return
        ids = [f["fixture"]["id"] for f in r["response"]]
        print("últimos ids LaLiga actual:", ids)
        if ids:
            r = c.get(f"{base}/fixtures", params={"ids": "-".join(map(str, ids))}).json()
            print("alineaciones en llamada agrupada:", [len(f.get("lineups", [])) for f in r["response"]])


def football_data_org(token: str) -> None:
    r = httpx.get("https://api.football-data.org/v4/competitions/PD/matches",
                  params={"status": "SCHEDULED"}, headers={"X-Auth-Token": token}, timeout=T)
    print("HTTP", r.status_code)
    if r.status_code == 200:
        m = r.json()["matches"][:3]
        for p in m:
            print(p["utcDate"], p["homeTeam"]["name"], "-", p["awayTeam"]["name"])
    for comp in ("CL", "CDR"):
        r = httpx.get(f"https://api.football-data.org/v4/competitions/{comp}", headers={"X-Auth-Token": token}, timeout=T)
        print(f"competición {comp}: HTTP {r.status_code}")


def couk() -> None:
    for url in ("https://www.football-data.co.uk/mmz4281/2627/SP1.csv", "https://www.football-data.co.uk/fixtures.csv"):
        r = httpx.get(url, timeout=T, follow_redirects=True)
        print(url.rsplit("/", 2)[-2:], "HTTP", r.status_code)
        if r.status_code == 200:
            df = pd.read_csv(io.StringIO(r.content.decode("latin-1")))
            if "Div" in df:
                df = df[df["Div"] == "SP1"]
            odds = [c for c in ("PSCH", "PSH", "AvgH", "B365H") if c in df.columns]
            print(f"  filas SP1: {len(df)}, columnas de cuotas: {odds}, última fecha: {df['Date'].iloc[-1] if len(df) else '-'}")


def odds_api(key: str) -> None:
    try:
        r = httpx.get("https://api.the-odds-api.com/v4/sports/soccer_spain_la_liga/odds",
                      params={"regions": "eu", "markets": "h2h", "apiKey": key}, timeout=T)
    except httpx.HTTPError as e:
        print("error de red:", type(e).__name__)
        return
    print("HTTP", r.status_code, "| créditos restantes:", r.headers.get("x-requests-remaining"))
    if r.status_code == 200:
        print("partidos con cuotas:", len(r.json()))


def main() -> None:
    fuentes = [
        ("API-Football", "API_FOOTBALL_KEY", api_football),
        ("football-data.org", "FOOTBALL_DATA_ORG_TOKEN", football_data_org),
        ("The Odds API", "ODDS_API_KEY", odds_api),
    ]
    for nombre, var, fn in fuentes:
        seccion(nombre)
        k = clave(var)
        if not k:
            print(f"sin clave ({var}) -> se salta")
            continue
        try:
            fn(k)
        except httpx.HTTPError as e:
            print("error de red:", type(e).__name__)
    seccion("football-data.co.uk")
    couk()


if __name__ == "__main__":
    main()
