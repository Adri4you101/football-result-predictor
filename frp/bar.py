"""Bar pool: Real Madrid exact score + Barça exact score + CP Cacereño 1X2, Saturday and Sunday only.

All three must be right at once or there is no prize, so each pick is the MOST LIKELY outcome of its match (not the
one with most expected points as in Kicktipp), and the probability of getting all three is shown (independent matches).
"""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

MADRID = ZoneInfo("Europe/Madrid")
EXACT_TEAMS = ("Real Madrid", "Barcelona")
CACERENO = "Cacereño"


def weekend(now: datetime) -> tuple[date, date]:
    """(Saturday, Sunday) of this weekend if it is already Saturday/Sunday in Madrid; otherwise, of the next one."""
    today = now.astimezone(MADRID).date()
    if today.weekday() == 5:
        return today, today + timedelta(days=1)
    if today.weekday() == 6:
        return today - timedelta(days=1), today
    saturday = today + timedelta(days=5 - today.weekday())
    return saturday, saturday + timedelta(days=1)


def weekend_match(matches, team: str, wknd: tuple[date, date]):
    for p in sorted(matches, key=lambda p: p.start_utc):
        if team in (p.home, p.away) and p.start_utc.astimezone(MADRID).date() in wknd:
            return p
    return None


def exact_bet(m: np.ndarray) -> tuple[str, float]:
    i, j = np.unravel_index(np.argmax(m), m.shape)
    return f"{i}-{j}", float(m[i, j])


def bet_1x2(prob: tuple[float, float, float]) -> tuple[str, float]:
    k = int(np.argmax(prob))
    return ("1", "X", "2")[k], float(prob[k])


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def match_info(p) -> dict | None:
    return None if p is None else {"home": p.home, "away": p.away, "start_utc": _iso(p.start_utc)}


def bar_prediction(bets: list[dict], wknd: tuple[date, date], now: datetime) -> dict:
    probs = [a.get("prob") for a in bets]
    joint = float(np.prod(probs)) if all(p is not None for p in probs) else None
    return {"updated": _iso(now), "weekend": {"saturday": wknd[0].isoformat(), "sunday": wknd[1].isoformat()},
            "bets": bets, "joint_prob": None if joint is None else round(joint, 5)}


def build_bar(laliga_matches, laliga_model, odds: dict, model_weight: float, rfef_matches, rfef_model,
              now: datetime, rfef_accuracy: dict | None = None) -> dict:
    """The three bets of the weekend. Madrid and Barça: LaLiga matrix blended with the odds (like the website);
    Cacereño: Dixon-Coles of Primera RFEF group 1 (no odds)."""
    from frp.model.dixon_coles import lambdas, matrix
    from frp.model.market import blend, implied_probs

    wknd = weekend(now)
    bets = []
    for team in EXACT_TEAMS:
        p = weekend_match(laliga_matches, team, wknd)
        if p is None:
            bets.append({"team": team, "match": None, "type": "exact", "pick": None, "prob": None,
                         "warning": "No pending LaLiga match this Saturday or Sunday (or it has already been played)"})
            continue
        c = odds.get((p.home, p.away))
        m = blend(matrix(*lambdas(laliga_model, p.home, p.away), laliga_model.rho),
                  implied_probs(*c) if c else None, model_weight)
        pick, prob = exact_bet(m)
        bets.append({"team": team, "match": match_info(p), "type": "exact", "pick": pick,
                     "prob": round(prob, 4)})
    bets.append(_cacereno_bet(rfef_matches, rfef_model, wknd, rfef_accuracy))
    return bar_prediction(bets, wknd, now)


def _cacereno_bet(rfef_matches, rfef_model, wknd, rfef_accuracy) -> dict:
    from frp.model.dixon_coles import lambdas, matrix
    from frp.model.market import prob_1x2

    base = {"team": CACERENO, "match": None, "type": "1X2", "pick": None, "prob": None}
    if rfef_model is None:
        return base | {"warning": "No Primera RFEF data today (source failure)"}
    p = weekend_match(rfef_matches, CACERENO, wknd)
    if p is None:
        return base | {"warning": "No match this Saturday or Sunday"}
    if p.finished:
        return base | {"match": match_info(p),
                       "warning": f"Already played: {p.home} {p.home_goals}-{p.away_goals} {p.away}"}
    probs = prob_1x2(matrix(*lambdas(rfef_model, p.home, p.away), rfef_model.rho))
    pick, prob = bet_1x2(probs)
    return base | {"match": match_info(p), "pick": pick, "prob": round(prob, 4),
                   "prob_1x2": {k: round(v, 4) for k, v in zip(("1", "X", "2"), probs)},
                   "historical_accuracy": rfef_accuracy}
