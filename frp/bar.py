"""Bar pool: Real Madrid exact score + Barça exact score + CP Cacereño 1X2, Saturday and Sunday only.

All three must be right at once or there is no prize, so Madrid's and Barça's picks are the MOST LIKELY score (not the
one with most expected points as in Kicktipp) and Cacereño's follows `bet_rfef`, and the probability of getting all three is shown (independent matches).
"""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

MADRID = ZoneInfo("Europe/Madrid")
EXACT_TEAMS = ("Real Madrid", "Barcelona")
CACERENO = "Cacereño"
# Cacereño's 1X2: "home side unless the away side is a clear favourite". The model's plain argmax got fewer right
# than "always the home side" (41.0% vs 42.9%, 2026/27); this rule 46.0% (flat for margins 0.10-0.20; still within
# noise, ±3.9 points). Never a draw: the model rarely gets them right. See experiments/bar/cacereno.py.
AWAY_MARGIN = 0.10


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


def bet_rfef(prob: tuple[float, float, float], margin: float = AWAY_MARGIN) -> tuple[str, float]:
    k = 2 if prob[2] - prob[0] > margin else 0
    return ("1", "X", "2")[k], float(prob[k])


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def match_info(p) -> dict | None:
    if p is None:
        return None
    # id: the same match on the LaLiga tab (the website links Madrid's and Barça's card to its detail)
    return {"id": getattr(p, "id", None), "home": p.home, "away": p.away, "start_utc": _iso(p.start_utc)}


def bar_prediction(bets: list[dict], wknd: tuple[date, date], now: datetime) -> dict:
    probs = [a.get("prob") for a in bets]
    joint = float(np.prod(probs)) if all(p is not None for p in probs) else None
    return {"updated": _iso(now), "weekend": {"saturday": wknd[0].isoformat(), "sunday": wknd[1].isoformat()},
            "bets": bets, "joint_prob": None if joint is None else round(joint, 5)}


def build_bar(laliga_matches, laliga_model, odds: dict, model_weight: float, rfef_matches, rfef_model,
              now: datetime, rfef_accuracy: dict | None = None, goal_odds: dict | None = None) -> dict:
    """The three bets of the weekend. Madrid and Barça: the same matrix as the LaLiga website (from the 1X2 and
    over/under 2.5 odds when there are goal odds, else Dixon-Coles blended with the 1X2 odds);
    Cacereño: Dixon-Coles of Primera RFEF group 1 (no odds)."""
    from frp.model.dixon_coles import lambdas, matrix
    from frp.model.market import blend, goal_probs, implied_probs, market_goals_matrix

    wknd = weekend(now)
    bets = []
    for team in EXACT_TEAMS:
        p = weekend_match(laliga_matches, team, wknd)
        if p is None:
            bets.append({"team": team, "match": None, "type": "exact", "pick": None, "prob": None,
                         "warning": "No pending LaLiga match this Saturday or Sunday (or it has already been played)"})
            continue
        c, g = odds.get((p.home, p.away)), (goal_odds or {}).get((p.home, p.away))
        p_market = implied_probs(*c) if c else None
        m = market_goals_matrix(p_market, *goal_probs(g))
        if m is None:
            m = blend(matrix(*lambdas(laliga_model, p.home, p.away), laliga_model.rho), p_market, model_weight)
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
    if not any(CACERENO in (m.home, m.away) for m in rfef_matches):
        return base | {"warning": f"'{CACERENO}' doesn't appear in the Primera RFEF data (renamed at the source?)"}
    p = weekend_match(rfef_matches, CACERENO, wknd)
    if p is None:
        return base | {"warning": "No match this Saturday or Sunday"}
    if p.finished:
        return base | {"match": match_info(p),
                       "warning": f"Already played: {p.home} {p.home_goals}-{p.away_goals} {p.away}"}
    probs = prob_1x2(matrix(*lambdas(rfef_model, p.home, p.away), rfef_model.rho))
    pick, prob = bet_rfef(probs)
    return base | {"match": match_info(p), "pick": pick, "prob": round(prob, 4),
                   "prob_1x2": {k: round(v, 4) for k, v in zip(("1", "X", "2"), probs)},
                   "historical_accuracy": rfef_accuracy}
