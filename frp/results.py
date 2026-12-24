"""Results tab: each logged pick (data/model_log.csv, frozen at kick-off) against what happened.

For every finished match: the Kicktipp result (at 90' in the Copa, after extra time and penalties in Champions League
knockouts), the points, the match stats and a verdict that separates bad luck from a real miss. Stats: co.uk's CSVs
for LaLiga and the Premier League (shots, on target, corners, xG), ESPN's free match summary for the Champions League
and the Copa (shots, on target, corners, possession), kept compactly in `data/raw/espn/summary_stats.json`.
Never BSD's (its licence doesn't allow showing them). Writes `site/data/results.json`.
"""
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

from frp.kicktipp import points
from frp.sources.couk import _date, read_couk_csv
from frp.sources.espn import EspnMatch, kicktipp_result
from frp.teams import UnknownTeam, normalize

# A miss is "unlucky" when the stat favoured our side by at least this much, "wrong" when it favoured the actual
# result's side; anything in between is "tight". xG first; shots on target when there is no xG.
XG_MARGIN = 0.5
ON_TARGET_MARGIN = 3
PAIR_DAYS = 3  # a co.uk row belongs to a logged match if their dates are this close
ESPN_LEAGUES = {"Champions": "uefa.champions", "Copa": "esp.copa_del_rey"}
SUMMARY_URL = "https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/summary?event={id}"
ESPN_STATS = {"totalShots": "shots", "shotsOnTarget": "on_target", "wonCorners": "corners", "possessionPct": "possession"}
COUK_STATS = {"xg": ("HxG", "AxG"), "shots": ("HS", "AS"), "on_target": ("HST", "AST"), "corners": ("HC", "AC")}


def _sign(s: tuple[int, int]) -> int:
    return (s[0] > s[1]) - (s[0] < s[1])


def verdict(pick: tuple[int, int], actual: tuple[int, int], stats: dict | None) -> str:
    pts = points(pick, actual)
    if pts:
        return "exact" if pts == 6 else "hit"
    stats = stats or {}
    if "xg" in stats:
        d, margin = stats["xg"][0] - stats["xg"][1], XG_MARGIN
    elif "on_target" in stats:
        d, margin = stats["on_target"][0] - stats["on_target"][1], ON_TARGET_MARGIN
    else:
        return "miss"
    sp, sa = _sign(pick), _sign(actual)
    if sp == 0:
        if abs(d) < margin:
            return "unlucky"
    elif d * sp >= margin:
        return "unlucky"
    if sa != 0 and d * sa >= margin:
        return "wrong"
    return "tight"


def _num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) else x


def couk_results(paths, normalizer=normalize) -> dict[tuple[str, str], list[dict]]:
    """(home, away) → played matches with date, score and stats (only the stats the row has)."""
    out: dict[tuple[str, str], list[dict]] = {}
    for path in paths:
        df = read_couk_csv(Path(path).read_bytes())
        for r in df.to_dict("records"):
            hg, ag = _num(r.get("FTHG")), _num(r.get("FTAG"))
            if hg is None or ag is None or not isinstance(r.get("HomeTeam"), str):
                continue
            try:
                home, away = normalizer(r["HomeTeam"]), normalizer(r["AwayTeam"])
            except UnknownTeam:
                continue
            stats = {}
            for key, (h, a) in COUK_STATS.items():
                vh, va = _num(r.get(h)), _num(r.get(a))
                if vh is not None and va is not None:
                    stats[key] = [vh, va] if key == "xg" else [int(vh), int(va)]
            out.setdefault((home, away), []).append(
                {"date": _date(str(r["Date"])), "score": (int(hg), int(ag)), "stats": stats})
    return out


def _fetch(url: str) -> dict:
    import httpx
    r = httpx.get(url, timeout=20)
    r.raise_for_status()
    return r.json()


def espn_stats(event_id: str, competition: str, cache: dict, fetch=_fetch) -> dict | None:
    """Shots, on target, corners and possession [home, away] from ESPN's match summary; cached once complete."""
    if event_id in cache:
        return cache[event_id]
    league = ESPN_LEAGUES.get(competition)
    if not league:
        return None
    try:
        teams = fetch(SUMMARY_URL.format(league=league, id=event_id))["boxscore"]["teams"]
    except Exception:
        return None
    sides = {}
    for t in teams:
        values = {ESPN_STATS[s["name"]]: _num(s.get("displayValue")) for s in t.get("statistics", [])
                  if s.get("name") in ESPN_STATS}
        sides[t.get("homeAway")] = values
    if set(sides) != {"home", "away"}:
        return None
    stats = {}
    for key in ESPN_STATS.values():
        h, a = sides["home"].get(key), sides["away"].get(key)
        if h is not None and a is not None:
            stats[key] = [h, a] if key == "possession" else [int(h), int(a)]
    if not stats:
        return None
    cache[event_id] = stats
    return stats


def _start(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _actual(row: dict, couk: dict, espn: dict[str, EspnMatch], stats_for) -> tuple[tuple[int, int], dict | None] | None:
    if row["competition"] in ESPN_LEAGUES:
        m = espn.get(row["id"])
        if m is None or not m.finished:
            return None
        score = kicktipp_result(m)
        return (tuple(score), stats_for(row["id"], row["competition"])) if score else None
    kickoff = _start(row["start_utc"]).date()
    near = [c for c in couk.get((row["home"], row["away"]), []) if abs((c["date"] - kickoff).days) <= PAIR_DAYS]
    if not near:
        return None
    c = min(near, key=lambda c: abs((c["date"] - kickoff).days))
    return c["score"], (c["stats"] or None)


def _round_key(row: dict) -> tuple[str, int | None]:
    if row["competition"] not in ESPN_LEAGUES and str(row.get("round", "")).isdigit():
        return f"{row['competition']} · {int(row['round'])}", int(row["round"])
    d = _start(row["start_utc"]).date()
    return f"{row['competition']} · {(d - timedelta(days=d.weekday())).isoformat()}", None


def build(log_rows, couk: dict, espn: dict[str, EspnMatch], stats_for) -> dict:
    rounds: dict[str, dict] = {}
    for row in sorted(log_rows, key=lambda r: (r["start_utc"], r["competition"], r["id"])):
        got = _actual(row, couk, espn, stats_for)
        if got is None:
            continue
        actual, stats = got
        pick = tuple(int(x) for x in row["pick"].split("-"))
        key, number = _round_key(row)
        r = rounds.setdefault(key, {"key": key, "competition": row["competition"], "round": number,
                                    "date": row["start_utc"][:10], "points": 0, "matches": []})
        pts = points(pick, actual)
        r["points"] += pts
        r["matches"].append({"id": row["id"], "competition": row["competition"], "start_utc": row["start_utc"],
                             "home": row["home"], "away": row["away"], "pick": row["pick"],
                             "result": f"{actual[0]}-{actual[1]}", "points": pts,
                             "verdict": verdict(pick, actual, stats),
                             "p": [float(row[k]) for k in ("p1", "px", "p2")], "stats": stats})
    ordered = sorted(rounds.values(), key=lambda r: max(m["start_utc"] for m in r["matches"]), reverse=True)
    matches = [m for r in ordered for m in r["matches"]]
    total = sum(m["points"] for m in matches)
    season = {"matches": len(matches), "points": total,
              "per_match": round(total / len(matches), 2) if matches else None,
              "hits": sum(m["points"] > 0 for m in matches), "exact": sum(m["points"] == 6 for m in matches)}
    return {"rounds": ordered, "season": season}


LOG = Path("data/model_log.csv")
RAW = Path("data/raw")
ESPN = RAW / "espn"
CACHE = ESPN / "summary_stats.json"


def update(out: Path, now: datetime, log_path: Path = LOG, raw: Path = RAW, espn_dir: Path = ESPN,
           cache_path: Path = CACHE, fetch=_fetch) -> int:
    """Rebuilds `out` (site/data/results.json) from the log; returns how many matches it holds."""
    from frp.picklog import read_log
    from frp.prediction import write_json_atomic
    from frp.sources.espn import load
    couk = couk_results(sorted(Path(raw).glob("SP1_*.csv")))
    couk.update(couk_results(sorted((Path(raw) / "europe").glob("E0_*.csv")), normalizer=str.strip))
    espn = {m.id: m for comp in ESPN_LEAGUES if (Path(espn_dir) / comp).exists() for m in load(Path(espn_dir) / comp)}
    try:
        cache = json.loads(Path(cache_path).read_text())
    except (OSError, ValueError):
        cache = {}
    before = dict(cache)
    data = build(read_log(log_path).values(), couk, espn, lambda event_id, comp: espn_stats(event_id, comp, cache, fetch))
    if cache != before:
        write_json_atomic(dict(sorted(cache.items())), Path(cache_path))
    write_json_atomic({"updated": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **data}, Path(out))
    return data["season"]["matches"]
