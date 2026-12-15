"""ESPN's unofficial scoreboard JSON: Champions League and Copa del Rey (matches, results, odds)."""
import json
import math
import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import httpx
import pandas as pd

from frp.teams import UnknownTeam, normalize

URL = "https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard"
LEAGUES = {"Champions": "uefa.champions", "Copa": "esp.copa_del_rey"}
_STATUSES = {"STATUS_FULL_TIME": "FT", "STATUS_FINAL_AET": "AET", "STATUS_FINAL_PEN": "PEN"}


@dataclass(frozen=True)
class EspnMatch:
    id: str
    competition: str
    start_utc: datetime
    home: str
    away: str
    round: str
    leg: int | None
    neutral: bool
    status: str  # SCHEDULED, FT, AET, PEN or another ESPN status without prefix
    home_goals: int | None
    away_goals: int | None
    home_penalties: int | None
    away_penalties: int | None
    odds: tuple[float, float, float] | None
    goals90: tuple[int, int] | None = None  # in matches with extra time, rebuilt from the goal minutes

    @property
    def finished(self) -> bool:
        return self.status in ("FT", "AET", "PEN")


def american_to_decimal(ml) -> float:
    if isinstance(ml, str):
        ml = ml.strip().upper()
        if ml == "EVEN":
            return 2.0
        ml = int(ml)
    return 1 + ml / 100 if ml > 0 else 1 + 100 / abs(ml)


def team_name(espn_name: str) -> str:
    """Spanish teams to their canonical name; foreign and lower-division ones as they are."""
    try:
        return normalize(espn_name)
    except UnknownTeam:
        return espn_name.strip()


def _odds(comp: dict) -> tuple[float, float, float] | None:
    odds = comp.get("odds") or []
    ml = (odds[0] or {}).get("moneyline") if odds else None
    if not ml:
        return None
    values = []
    for side in ("home", "draw", "away"):
        block = ml.get(side) or {}
        text = (block.get("close") or {}).get("odds") or (block.get("open") or {}).get("odds")
        if not text:
            return None
        try:
            values.append(round(american_to_decimal(text), 3))
        except ValueError:
            return None
    return tuple(values)


def _leg(comp: dict) -> int | None:
    for note in comp.get("notes") or []:
        text = (note.get("headline") or "").lower()
        if text.startswith("1st leg"):
            return 1
        if text.startswith("2nd leg"):
            return 2
    return None


def _int(v) -> int | None:
    return None if v is None or v == "" else int(v)


def parse_scoreboard(data: dict, competition: str) -> list[EspnMatch]:
    out = []
    for e in data.get("events", []):
        comp = e["competitions"][0]
        sides = {c["homeAway"]: c for c in comp["competitors"]}
        h, a = sides["home"], sides["away"]
        status_name = comp["status"]["type"]["name"]
        status = _STATUSES.get(status_name, status_name.removeprefix("STATUS_"))
        played = status in ("FT", "AET", "PEN")
        round_ = (e.get("season") or {}).get("slug") or ""
        out.append(EspnMatch(
            id=str(e["id"]),
            competition=competition,
            start_utc=datetime.fromisoformat(e["date"].replace("Z", "+00:00")),
            home=team_name(h["team"]["displayName"]),
            away=team_name(a["team"]["displayName"]),
            round=round_,
            leg=_leg(comp),
            # finals are always at a neutral ground, but ESPN sometimes says otherwise (2025/26 Copa and UCL finals)
            neutral=bool(comp.get("neutralSite")) or round_ == "final",
            status=status,
            home_goals=_int(h.get("score")) if played else None,
            away_goals=_int(a.get("score")) if played else None,
            home_penalties=_int(h.get("shootoutScore")),
            away_penalties=_int(a.get("shootoutScore")),
            odds=_odds(comp),
            goals90=tuple(comp["goals90"]) if comp.get("goals90") else None,
        ))
    return out


def fetch_day(espn_league: str, day: date, client: httpx.Client) -> dict:
    try:
        r = client.get(URL.format(league=espn_league), params={"dates": day.strftime("%Y%m%d")})
    except httpx.HTTPError as e:
        raise RuntimeError(f"ESPN {espn_league} {day}: network error ({type(e).__name__})") from None
    if r.status_code != 200:
        raise RuntimeError(f"ESPN {espn_league} {day}: HTTP {r.status_code}")
    return r.json()


def day_matches(competition: str, day: date, client: httpx.Client) -> list[EspnMatch]:
    return parse_scoreboard(fetch_day(LEAGUES[competition], day, client), competition)


# ---------------------------------------------------------------- cache and history
REFRESH_DAYS = 7
DF_COLUMNS = ["date", "home", "away", "home_goals", "away_goals", "odds_1", "odds_x", "odds_2",
              "competition", "neutral", "round", "leg"]
EMPTY_DAYS_INDEX = "_days_without_matches.txt"


def _minute(text: str) -> int:
    """"45'+3'" -> 45, "112'" -> 112."""
    return int(text.split("'")[0])


def _goals_90(c: dict) -> list[int] | None:
    """Score at 90' (stoppage time included) from the goals with their minute. ESPN credits own goals to the
    team that benefits (checked: the sum matches the final score in 30 matches)."""
    details = c.get("details")
    if not details:
        return None
    ids = {x["homeAway"]: x["team"].get("id") for x in c["competitors"]}
    goals = {"home": 0, "away": 0}
    for d in details:
        if not d.get("scoringPlay") or d.get("shootout"):
            continue
        try:
            if _minute(d["clock"]["displayValue"]) > 90:
                continue
        except (KeyError, ValueError):
            return None
        side = "home" if d.get("team", {}).get("id") == ids["home"] else "away"
        goals[side] += 1
    return [goals["home"], goals["away"]]


def _trim(data: dict) -> dict:
    """Only what we use: ESPN's full JSON weighs ~100 KB per day."""
    events = []
    for e in data.get("events", []):
        c = e["competitions"][0]
        comp = {
            "neutralSite": c.get("neutralSite"),
            "status": {"type": {"name": c["status"]["type"]["name"]}},
            "notes": [{"headline": n.get("headline")} for n in c.get("notes") or []],
            "competitors": [{"homeAway": x["homeAway"], "score": x.get("score"),
                             **({"shootoutScore": x["shootoutScore"]} if "shootoutScore" in x else {}),
                             "team": {"id": x["team"].get("id"), "displayName": x["team"]["displayName"]}} for x in c["competitors"]],
        }
        ml = ((c.get("odds") or [{}])[0] or {}).get("moneyline")
        if ml:
            comp["odds"] = [{"moneyline": {k: {p: {"odds": ml[k][p]["odds"]} for p in ("open", "close")
                                               if ((ml[k] or {}).get(p) or {}).get("odds")}
                                           for k in ("home", "away", "draw") if ml.get(k)}}]
        if c["status"]["type"]["name"] in ("STATUS_FINAL_AET", "STATUS_FINAL_PEN"):
            g90 = _goals_90(c)
            if g90 is not None:
                comp["goals90"] = g90
        events.append({"id": e["id"], "date": e["date"], "season": {"slug": (e.get("season") or {}).get("slug")},
                       "competitions": [comp]})
    return {"events": events}


def _keep_odds(new: dict, old: dict) -> dict:
    """ESPN deletes the odds once the match is played: we keep the ones we already had."""
    previous = {e["id"]: e["competitions"][0]["odds"] for e in old.get("events", []) if e["competitions"][0].get("odds")}
    for e in new["events"]:
        if not e["competitions"][0].get("odds") and e["id"] in previous:
            e["competitions"][0]["odds"] = previous[e["id"]]
    return new


def download_range(competition: str, start: date, end: date, folder: Path, client: httpx.Client,
                   today: date | None = None) -> None:
    today = today or datetime.now(timezone.utc).date()
    dest = Path(folder) / competition
    dest.mkdir(parents=True, exist_ok=True)
    empty_index = dest / EMPTY_DAYS_INDEX
    empty = set(empty_index.read_text().split()) if empty_index.exists() else set()
    try:
        day = start
        while day <= end:
            key = f"{day:%Y%m%d}"
            path = dest / f"{key}.json"
            old = day < today - timedelta(days=REFRESH_DAYS)
            if not (old and (path.exists() or key in empty)):
                new = _trim(fetch_day(LEAGUES[competition], day, client))
                if path.exists():
                    new = _keep_odds(new, json.loads(path.read_text()))
                if new["events"]:
                    tmp = path.with_suffix(".tmp")
                    tmp.write_text(json.dumps(new, ensure_ascii=False, separators=(",", ":")))
                    os.replace(tmp, path)
                    empty.discard(key)
                elif old or day < today:
                    empty.add(key)
            day += timedelta(days=1)
    finally:  # the index is saved even if the download is interrupted halfway
        empty_index.write_text("\n".join(sorted(empty)) + ("\n" if empty else ""))


def load(competition_folder: Path) -> list[EspnMatch]:
    folder = Path(competition_folder)
    out: dict[str, EspnMatch] = {}
    for path in sorted(folder.glob("*.json")):
        for p in parse_scoreboard(json.loads(path.read_text()), folder.name):
            out[p.id] = p
    return sorted(out.values(), key=lambda p: (p.start_utc, p.id))


def kicktipp_result(p: EspnMatch) -> tuple[int, int] | None:
    """Result the pool scores. Copa: at 90' (None if a match with extra time has no rebuilt 90' score).
    Champions League: extra time included and shootout goals added."""
    from frp.model.knockout import SCORED_AT_90
    if p.competition in SCORED_AT_90:
        if p.status in ("AET", "PEN"):
            return tuple(p.goals90) if p.goals90 else None
        return p.home_goals, p.away_goals
    return p.home_goals + (p.home_penalties or 0), p.away_goals + (p.away_penalties or 0)


def to_dataframe(matches: list[EspnMatch]) -> pd.DataFrame:
    """Results at 90' to fit the model: FT as they are and AET/PEN with their rebuilt 90' score
    (dropped if it could not be rebuilt)."""
    rows = [{
        "date": p.start_utc.date(), "home": p.home, "away": p.away,
        "home_goals": p.home_goals, "away_goals": p.away_goals,
        "odds_1": p.odds[0] if p.odds else math.nan, "odds_x": p.odds[1] if p.odds else math.nan,
        "odds_2": p.odds[2] if p.odds else math.nan,
        "competition": p.competition, "neutral": p.neutral, "round": p.round, "leg": p.leg,
    } for p in matches if p.status == "FT"] + [{
        "date": p.start_utc.date(), "home": p.home, "away": p.away,
        "home_goals": p.goals90[0], "away_goals": p.goals90[1],
        "odds_1": p.odds[0] if p.odds else math.nan, "odds_x": p.odds[1] if p.odds else math.nan,
        "odds_2": p.odds[2] if p.odds else math.nan,
        "competition": p.competition, "neutral": p.neutral, "round": p.round, "leg": p.leg,
    } for p in matches if p.status in ("AET", "PEN") and p.goals90]
    return pd.DataFrame(rows, columns=DF_COLUMNS)
