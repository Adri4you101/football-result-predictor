"""Each team's usual XI and missing starters, from BSD lineups.

Teams and players are identified by their BSD id (not by name). "Usual" = starter in at least 60% of their last
10 matches with a confirmed lineup, always BEFORE the match being predicted (no data from the future).
"""
from datetime import datetime

N_MATCHES = 10
MIN_MATCHES = 5  # with fewer, "usual" means nothing
USUAL_THRESHOLD = 0.6
ATTACK, DEFENCE = {"M", "F"}, {"G", "D"}


def _names(players: list[dict]) -> list[str]:
    """Display names: the short name, or the full one when two players of the same team share it (Osasuna's
    Rubén García and Raúl García are both "R. García" in BSD)."""
    short = [j.get("short_name") or j.get("name") for j in players]
    return [(j.get("name") or s) if short.count(s) > 1 else s for j, s in zip(players, short)]


def _number(j: dict) -> int | None:
    """Shirt number, if BSD sends it (field name not confirmed yet: the usual ones are tried)."""
    for k in ("jersey_number", "shirt_number", "number", "jersey"):
        v = j.get(k)
        if isinstance(v, (int, str)) and str(v).strip().isdigit():
            return int(v)
    return None


def _date(e: dict) -> datetime:
    return datetime.fromisoformat(e["event_date"].replace("Z", "+00:00"))


def records(events: list[dict], lineups: dict) -> list[dict]:
    """One record per team and match with a confirmed lineup: date, team, starters (id → name, position)."""
    out = []
    for e in events:
        a = lineups.get(e["id"])
        if not a or a.get("lineup_status") != "confirmed":
            continue
        for side in ("home", "away"):
            block = (a.get("lineups") or {}).get(side) or {}
            players = block.get("players") or []
            if len(players) < 11:
                continue
            out.append({"date": _date(e), "event": e["id"], "team": block.get("team_id"),
                        "starters": {j["id"]: (name, j.get("position"))
                                     for j, name in zip(players, _names(players))}})
    return sorted(out, key=lambda r: r["date"])


def usual_xi(regs: list[dict], team: int, before: datetime, n: int = N_MATCHES,
             threshold: float = USUAL_THRESHOLD) -> dict[int, dict]:
    previous = [r for r in regs if r["team"] == team and r["date"] < before][-n:]
    if len(previous) < MIN_MATCHES:
        return {}
    counts: dict[int, list] = {}
    for r in previous:
        for pid, (name, pos) in r["starters"].items():
            c = counts.setdefault(pid, [0, name, pos])
            c[0] += 1
    usual = sorted(((times, pid, name, pos) for pid, (times, name, pos) in counts.items()
                    if times / len(previous) >= threshold), reverse=True)[:11]  # at most an XI
    return {pid: {"name": name, "position": pos, "frac": times / len(previous)}
            for times, pid, name, pos in usual}


def missing(usual: dict[int, dict], xi: set[int]) -> dict[str, list[str]]:
    """Usual starters not in the XI, split into attack (midfielders and forwards) and defence."""
    out = [v for pid, v in usual.items() if pid not in xi]
    return {"attack": [v["name"] for v in out if v["position"] in ATTACK],
            "defence": [v["name"] for v in out if v["position"] in DEFENCE]}


_REASONS = {"injured": "injury", "suspended": "suspension", "doubtful": "doubtful", "ill": "illness"}


def _absence(j: dict) -> dict:
    status = _REASONS.get((j.get("status") or "").lower(), j.get("status") or "unavailable")
    reason = j.get("reason")
    if reason == "national_team":
        return {"name": j.get("short_name") or j.get("name"), "reason": "with national team"}
    return {"name": j.get("short_name") or j.get("name"),
            "reason": f"{status} ({reason})" if reason and reason != "red_card_suspension" else
            ("red card suspension" if reason == "red_card_suspension" else status)}


def lineup_summary(lineup: dict, regs: list[dict], before: datetime) -> dict:
    """What the website shows: predicted/confirmed XI, missing usual starters and absences (with reason)."""
    status = {"confirmed": "confirmed", "predicted": "predicted"}.get(lineup.get("lineup_status"), "no data")
    lineups = lineup.get("lineups") or {}
    if not any(((lineups.get(l) or {}).get("players")) for l in ("home", "away")):
        status = "no data"
    out = {"status": status}
    for side in ("home", "away"):
        b = lineups.get(side) or {}
        players = b.get("players") or []
        usual = usual_xi(regs, b.get("team_id"), before=before) if players else {}
        absent = (lineup.get("unavailable_players") or {}).get(side) or []
        if status == "confirmed":  # BSD's absence list can be stale: a confirmed starter is not absent
            ids = {j.get("id") for j in players} - {None}
            names = {j.get("name") for j in players} - {None}
            absent = [j for j in absent if j.get("id") not in ids and j.get("name") not in names]
        out[side] = {
            "formation": b.get("formation"),
            "starters": _names(players),
            "numbers": [_number(j) for j in players],
            "missing": missing(usual, {j["id"] for j in players}) if usual else {"attack": [], "defence": []},
            "absences": [_absence(j) for j in absent],
        }
    return out
