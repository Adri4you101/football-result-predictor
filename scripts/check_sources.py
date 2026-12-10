"""Manual probe (phase 0): what each free source really covers.

Usage: .venv/bin/python scripts/check_sources.py
Reads the keys from .env / the environment. Never prints keys or URLs with keys.
"""
import io

import httpx
import pandas as pd

from frp.config import secret

T = 20.0


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def api_football(key: str) -> None:
    h = {"x-apisports-key": key}
    base = "https://v3.football.api-sports.io"
    with httpx.Client(headers=h, timeout=T) as c:
        st = c.get(f"{base}/status").json().get("response", {})
        print("plan:", st.get("subscription", {}).get("plan"), "| requests today:", st.get("requests"))
        for league, name in [(140, "LaLiga"), (143, "Copa del Rey"), (2, "Champions"), (435, "Primera RFEF")]:
            r = c.get(f"{base}/leagues", params={"id": league}).json()
            if r.get("errors"):
                print(name, "errors:", r["errors"])
                continue
            seasons = r["response"][0]["seasons"] if r["response"] else []
            print(f"{name}: seasons {[s['year'] for s in seasons][-4:]}, "
                  f"current={[s['year'] for s in seasons if s.get('current')]}, "
                  f"lineups={[s['coverage']['fixtures']['lineups'] for s in seasons][-4:]}")
        current = 2026
        r = c.get(f"{base}/fixtures", params={"league": 140, "season": current, "last": 3}).json()
        if r.get("errors"):
            print("current season fixtures -> errors:", r["errors"])
            return
        ids = [f["fixture"]["id"] for f in r["response"]]
        print("latest current LaLiga ids:", ids)
        if ids:
            r = c.get(f"{base}/fixtures", params={"ids": "-".join(map(str, ids))}).json()
            print("lineups in grouped call:", [len(f.get("lineups", [])) for f in r["response"]])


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
        print(f"competition {comp}: HTTP {r.status_code}")


def couk() -> None:
    for url in ("https://www.football-data.co.uk/mmz4281/2627/SP1.csv", "https://www.football-data.co.uk/fixtures.csv"):
        r = httpx.get(url, timeout=T, follow_redirects=True)
        print(url.rsplit("/", 2)[-2:], "HTTP", r.status_code)
        if r.status_code == 200:
            df = pd.read_csv(io.StringIO(r.content.decode("latin-1")))
            if "Div" in df:
                df = df[df["Div"] == "SP1"]
            odds = [c for c in ("PSCH", "PSH", "AvgH", "B365H") if c in df.columns]
            print(f"  SP1 rows: {len(df)}, odds columns: {odds}, last date: {df['Date'].iloc[-1] if len(df) else '-'}")


def odds_api(key: str) -> None:
    try:
        r = httpx.get("https://api.the-odds-api.com/v4/sports/soccer_spain_la_liga/odds",
                      params={"regions": "eu", "markets": "h2h", "apiKey": key}, timeout=T)
    except httpx.HTTPError as e:
        print("network error:", type(e).__name__)
        return
    print("HTTP", r.status_code, "| credits remaining:", r.headers.get("x-requests-remaining"))
    if r.status_code == 200:
        print("matches with odds:", len(r.json()))


def main() -> None:
    sources = [
        ("API-Football", "API_FOOTBALL_KEY", api_football),
        ("football-data.org", "FOOTBALL_DATA_ORG_TOKEN", football_data_org),
        ("The Odds API", "ODDS_API_KEY", odds_api),
    ]
    for name, var, fn in sources:
        section(name)
        k = secret(var)
        if not k:
            print(f"no key ({var}) -> skipped")
            continue
        try:
            fn(k)
        except httpx.HTTPError as e:
            print("network error:", type(e).__name__)
    section("football-data.co.uk")
    couk()


if __name__ == "__main__":
    main()
