"""Results tab: each logged pick (data/model_log.csv, frozen at kick-off) against what happened.

For every finished match: the Kicktipp result (at 90' in the Copa, after extra time and penalties in Champions League
knockouts), the points, the match stats and a verdict that separates bad luck from a real miss. Stats: co.uk's CSVs
for LaLiga and the Premier League (shots, on target, corners, xG), ESPN's free match summary for the Champions League
and the Copa (shots, on target, corners, possession), kept compactly in `data/raw/espn/summary_stats.json`.
Never BSD's (its licence doesn't allow showing them). Writes `site/data/results.json`.
"""
import json
import math
from datetime import date, datetime, timedelta, timezone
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


def read_mine(path: Path) -> list[dict]:
    """Adrián's picks (private CSV: competition, matchday, home, away, result, prediction, points, note).
    Only what's needed is kept; the note never leaves this function. Missing file → []."""
    import csv
    path = Path(path)
    if not path.exists():
        return []
    out = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            comp, pick = (r.get("competition") or "").strip(), (r.get("prediction") or "").strip()
            if not comp or not pick:
                continue
            home, away = r["home"].strip(), r["away"].strip()
            if comp == "LaLiga":
                try:
                    home, away = normalize(home), normalize(away)
                except UnknownTeam:
                    continue
            md = (r.get("matchday") or "").strip()
            out.append({"competition": comp, "matchday": int(md) if md.isdigit() else None, "home": home,
                        "away": away, "pick": pick})
    return out


def read_doubles(path: Path) -> set[tuple[str, str]]:
    """Double-points matches of the pool ("Home – Away", as the website writes them) from the private
    pool_pairs.json; missing file → none."""
    try:
        names = json.loads(Path(path).read_text()).get("double_points", [])
    except (OSError, ValueError):
        return set()
    return {tuple(n.split(" – ", 1)) for n in names if " – " in n}


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def _summary(pts: list[tuple[int, int]]) -> dict:
    """(points, points before the double-points multiplier) per match."""
    total = sum(p for p, _ in pts)
    return {"matches": len(pts), "points": total, "per_match": round(total / len(pts), 2) if pts else None,
            "hits": sum(b > 0 for _, b in pts), "exact": sum(b == 6 for _, b in pts)}


def build(log_rows, couk: dict, espn: dict[str, EspnMatch], stats_for, mine=(), now: datetime | None = None,
          season_start: date | None = None, doubles: set = frozenset()) -> dict:
    """One entry per finished match of the season with a model pick (the log) and/or a pick of Adrián's. His picks
    are published only for matches found finished in our sources and kicked off before `now`."""
    now = now or datetime.now(timezone.utc)
    season_start = season_start or date(now.year if now.month >= 7 else now.year - 1, 7, 1)
    entries: dict[tuple, dict] = {}

    def entry(comp, home, away, start_utc, actual, stats, id_, espn_match=None):
        key = (comp, home, away)
        if key not in entries:
            entries[key] = {"id": id_, "competition": comp, "start_utc": start_utc, "home": home, "away": away,
                            "mine": None, "mine_points": None, "pick": None, "points": None, "verdict": None,
                            "p": None, "result": f"{actual[0]}-{actual[1]}", "stats": stats, "_actual": actual,
                            "_espn": espn_match, "_matchday": None, "double": (home, away) in doubles,
                            "_mine_base": None, "_model_base": None}
        return entries[key]

    for row in log_rows:
        if _start(row["start_utc"]).date() < season_start:
            continue
        got = _actual(row, couk, espn, stats_for)
        if got is None:
            continue
        actual, stats = got
        e = entry(row["competition"], row["home"], row["away"], row["start_utc"], actual, stats, row["id"],
                  espn.get(row["id"]))
        pick = tuple(int(x) for x in row["pick"].split("-"))
        base = points(pick, actual)
        e.update(pick=row["pick"], points=base * (2 if e["double"] else 1), _model_base=base,
                 verdict=verdict(pick, actual, stats),
                 p=[float(row[k]) for k in ("p1", "px", "p2")])
        if str(row.get("round", "")).isdigit():
            e["_matchday"] = int(row["round"])

    finished = {(m.competition, m.home, m.away): m for m in espn.values()
                if m.finished and m.start_utc.date() >= season_start and m.start_utc < now}
    for r in mine:
        comp, home, away = r["competition"], r["home"], r["away"]
        if comp in ESPN_LEAGUES:
            m = finished.get((comp, home, away))
            score = kicktipp_result(m) if m else None
            if not score:
                continue  # guard: not a finished match in our sources
            e = entry(comp, home, away, _iso(m.start_utc), tuple(score), stats_for(m.id, comp), m.id, m)
        else:
            played = [c for c in couk.get((home, away), []) if season_start <= c["date"] < now.date()]
            if not played:
                continue  # guard: not played (or not in the source yet)
            c = played[-1]
            e = entry(comp, home, away, f"{c['date'].isoformat()}T12:00:00Z", c["score"], c["stats"] or None,
                      f"{comp}-{home}-{away}")
        pick = tuple(int(x) for x in r["pick"].split("-"))
        base = points(pick, e["_actual"])
        e.update(mine=r["pick"], mine_points=base * (2 if e["double"] else 1), _mine_base=base)
        if r["matchday"] is not None and comp not in ESPN_LEAGUES:
            e["_matchday"] = r["matchday"]

    # Champions League league phase: matchday = rank of the ISO week among the season's league-phase weeks
    weeks = sorted({_monday(m.start_utc.date()) for m in espn.values()
                    if m.competition == "Champions" and m.round == "league-phase" and m.start_utc.date() >= season_start})
    rounds: dict[str, dict] = {}
    for e in sorted(entries.values(), key=lambda e: (e["start_utc"], e["competition"], e["home"])):
        m = e.pop("_espn")
        day = _start(e["start_utc"]).date()
        number = e.pop("_matchday")
        if e["competition"] == "Champions" and m is not None and m.round == "league-phase":
            number = weeks.index(_monday(m.start_utc.date())) + 1
        if number is not None:
            key = f"{e['competition']} · {number}"
        else:
            key = f"{e['competition']} · {_monday(day).isoformat()}"
        e.pop("_actual")
        r = rounds.setdefault(key, {"key": key, "competition": e["competition"], "round": number,
                                    "date": e["start_utc"][:10], "matches": []})
        r["matches"].append(e)
    ordered = sorted(rounds.values(), key=lambda r: max(m["start_utc"] for m in r["matches"]), reverse=True)
    for r in ordered:
        r["model_points"] = sum(m["points"] or 0 for m in r["matches"])
        r["mine_points"] = sum(m["mine_points"] or 0 for m in r["matches"])
        r["points"] = r["model_points"]
    ms = [m for r in ordered for m in r["matches"]]
    model = _summary([(m["points"], m.pop("_model_base")) for m in ms if m["points"] is not None])
    mine_pts = [(m["mine_points"], m.pop("_mine_base")) for m in ms if m["mine_points"] is not None]
    for m in ms:  # the keys left by matches without that pick
        m.pop("_model_base", None)
        m.pop("_mine_base", None)
    both = [m for m in ms if m["points"] is not None and m["mine_points"] is not None]
    season = {**model, "model": model, "mine": _summary(mine_pts),
              "both": {"matches": len(both), "mine_points": sum(m["mine_points"] for m in both),
                       "model_points": sum(m["points"] for m in both)}}
    return {"rounds": ordered, "season": season}

LOG = Path("data/model_log.csv")
RAW = Path("data/raw")
ESPN = RAW / "espn"
CACHE = ESPN / "summary_stats.json"
PAIRS = Path("data/private/pool_pairs.json")  # its double_points list: those matches count twice
MINE = Path("data/private/my_predictions.csv")  # private repo checkout (gitignored); absent → model picks only


def update(out: Path, now: datetime, log_path: Path = LOG, raw: Path = RAW, espn_dir: Path = ESPN,
           cache_path: Path = CACHE, fetch=_fetch, mine_path: Path = MINE, pairs_path: Path = PAIRS) -> int:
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
    data = build(read_log(log_path).values(), couk, espn, lambda event_id, comp: espn_stats(event_id, comp, cache, fetch),
                 mine=read_mine(mine_path), now=now, doubles=read_doubles(pairs_path))
    if cache != before:
        write_json_atomic(dict(sorted(cache.items())), Path(cache_path))
    write_json_atomic({"updated": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **data}, Path(out))
    return len([m for r in data["rounds"] for m in r["matches"]])
