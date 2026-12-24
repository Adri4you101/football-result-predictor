"""Matchday prediction in the JSON the website reads."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from frp.kicktipp import best_prediction, partner_score, split_options
from frp.model.dixon_coles import DCModel, lambdas, matrix
from frp.model.market import blend, draw_level, goal_probs, implied_probs, market_goals_params, prob_1x2
from frp.sources.fdorg import Match

PROFILE_LAST_MATCHES = 10


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _score(i: int, j: int) -> str:
    return f"{i}-{j}"


def _top3(m: np.ndarray) -> list[dict]:
    order = np.argsort(m, axis=None)[::-1][:3]
    return [{"score": _score(*np.unravel_index(k, m.shape)), "p": round(float(m.flat[k]), 4)} for k in order]


def _played(history: pd.DataFrame, team: str, n: int, venue: str | None = None) -> list[tuple[int, int]]:
    """(goals for, goals against) of the team's last n matches, oldest first; venue "home"/"away" keeps only those."""
    played = history[history[venue] == team] if venue else history[(history["home"] == team) | (history["away"] == team)]
    return [(int(f.home_goals), int(f.away_goals)) if f.home == team else (int(f.away_goals), int(f.home_goals))
            for f in played.tail(n).itertuples()]


def _form(history: pd.DataFrame, team: str, n: int, venue: str | None = None) -> str:
    """W/D/L of the team's last n matches, oldest first."""
    return "".join("W" if a > b else "D" if a == b else "L" for a, b in _played(history, team, n, venue))


def _day(d) -> str | None:
    try:
        return pd.Timestamp(d).strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        return None


def _games(history: pd.DataFrame, team: str, n: int, venue: str | None = None) -> list[dict]:
    """The team's last n matches, oldest first: date, opponent, venue ("H"/"A") and score from the team's side."""
    played = history[history[venue] == team] if venue else history[(history["home"] == team) | (history["away"] == team)]
    out = []
    for f in played.tail(n).itertuples():
        home = f.home == team
        gf, ga = (int(f.home_goals), int(f.away_goals)) if home else (int(f.away_goals), int(f.home_goals))
        out.append({"date": _day(f.date), "opponent": f.away if home else f.home, "venue": "H" if home else "A",
                    "score": f"{gf}-{ga}"})
    return out


def _streak(history: pd.DataFrame, team: str, n: int, venue: str | None, label: str) -> dict:
    games = _played(history, team, n, venue)
    mean = lambda xs: round(sum(xs) / len(xs), 2) if xs else None  # noqa: E731
    return {"label": label, "form": "".join("W" if a > b else "D" if a == b else "L" for a, b in games),
            "gf": mean([a for a, _ in games]), "ga": mean([b for _, b in games]),
            "games": _games(history, team, n, venue)}


def _profile(history: pd.DataFrame, team: str, at_home: bool) -> dict:
    col, gf, ga, suffix = (("home", "home_goals", "away_goals", "home") if at_home
                           else ("away", "away_goals", "home_goals", "away"))
    recent = history[history[col] == team].tail(PROFILE_LAST_MATCHES)
    mean = lambda s: round(float(s.mean()), 2) if len(s) else None  # noqa: E731
    return {f"gf_{suffix}": mean(recent[gf]), f"ga_{suffix}": mean(recent[ga]),
            f"last5_{suffix}": _form(history, team, 5, col),
            "last5": _form(history, team, 5), "last10": _form(history, team, 10),
            "streaks": [_streak(history, team, 5, col, f"Last 5 {suffix}"), _streak(history, team, 5, None, "Last 5"),
                        _streak(history, team, 10, None, "Last 10")]}


def _prob(p) -> dict:
    p1, px = round(p[0], 4), round(p[1], 4)
    return {"1": p1, "X": px, "2": round(1 - p1 - px, 4)}


def _draw(m90: np.ndarray, best_ep: float) -> dict:
    """Draw risk (LaLiga, at 90') and what picking 1-1 instead of the recommended score would cost."""
    from frp.kicktipp import expected_points
    p_x = prob_1x2(m90)[1]
    ep_11 = expected_points((1, 1), m90)
    return {"prob": round(p_x, 4), "level": draw_level(p_x), "points_1_1": round(ep_11, 2),
            "gap_1_1": round(max(best_ep - ep_11, 0.0), 2)}


def _previous(m: np.ndarray) -> dict:
    """The model used before 2026-12-22 (Dixon-Coles blended with the 1X2 odds), kept for comparison."""
    (i, j), ep = best_prediction(m)
    return {"model": "Dixon-Coles + 1X2 odds (previous model)", "score": _score(i, j), "expected_points": round(ep, 2)}


def _entry(id_, start_utc, home, away, matchday, m90, lh, la, rho, odds, model_weight, hist,
           extra_time=None, knockout=None, scored_after="90", goal_odds=None, with_draw=True,
           goal_factor=1.0, draw_factor=1.0) -> dict:
    """goal_factor / draw_factor: the drift alarm's corrections (frp/drift.py, LaLiga only): λ × goal_factor before
    the blend, draws × draw_factor after it (the website's matchMatrix does the same)."""
    from frp.model.knockout import adjust_draws, final_matrix
    p_market = implied_probs(*odds) if odds else None
    # With over/under 2.5 odds the goals come from the market ("1X2 + over/under 2.5": better exact-score
    # likelihood than the Dixon-Coles blend in every season, docs/research/ASIAN_HANDICAP.md). The website rebuilds
    # the matrix from lambda and rho, and the blend leaves this matrix unchanged (its 1X2 already is the market's).
    p_over, p_btts = goal_probs(goal_odds)
    market = None if extra_time else market_goals_params(p_market, p_over, p_btts)
    previous = None
    if market:
        previous = _previous(blend(m90, p_market, model_weight))
        lh, la, rho = market
        m90 = matrix(lh, la, rho)
    if goal_factor != 1.0:
        lh, la = lh * goal_factor, la * goal_factor
        m90 = matrix(lh, la, rho)
    m = blend(m90, p_market, model_weight)  # odds = 1X2 at 90'
    if draw_factor != 1.0:
        m = adjust_draws(m, draw_factor)
    m_90 = m
    if extra_time:
        m = final_matrix(m, *extra_time)
    (bi, bj), ep = best_prediction(m, max_goals=9 if extra_time else 5)
    split = split_options(m, max_goals=9 if extra_time else 5)
    partner, partner_ep = partner_score(m, max_goals=9 if extra_time else 5)
    mi, mj = np.unravel_index(np.argmax(m), m.shape)
    model_prob = prob_1x2(m)
    # The 1X2 shown is the odds' one (better calibrated, see MODELS.md), unless there can be extra time:
    # then the odds (at 90') are no use for the result after penalties.
    # (with a draw correction the odds' draw probability is known to be off: show the corrected matrix's)
    prob = p_market if (p_market and not extra_time and draw_factor == 1.0) else model_prob
    out = {
        "id": id_,
        "start_utc": _iso(start_utc),
        "home": home,
        "away": away,
        "matchday": matchday,
        "prob": _prob(prob),
        "model_prob": _prob(model_prob),
        "top3": _top3(m),
        "best": {"score": _score(bi, bj), "expected_points": round(ep, 2),
                 "most_likely": _score(int(mi), int(mj))},
        "partner": {"score": _score(*partner), "expected_points": round(partner_ep, 2)},
        "split": [{"score": _score(*s), "expected_points": round(e, 2)} for s, e in split],
        "lambda": {"home": round(lh, 3), "away": round(la, 3)},
        "rho": round(rho, 4),
        "model_weight": model_weight,
        "odds": {"1": odds[0], "X": odds[1], "2": odds[2]} if odds else None,
        "profile": {"home": _profile(hist, home, True), "away": _profile(hist, away, False)},
        "knockout": knockout,
        "scored_after": scored_after,
        "draw": _draw(m_90, ep) if (with_draw and not extra_time) else None,
        "goals_source": "market" if market else "model",
        "goal_markets": (["over/under 2.5"] + (["both teams to score"] if p_btts is not None else [])) if market else [],
        "trial": previous,
    }
    if draw_factor != 1.0:
        out["draw_factor"] = draw_factor
    return out


def predict(model: DCModel, matches: list[Match], odds: dict, model_weight: float,
            history: pd.DataFrame, now: datetime | None = None, goal_odds: dict | None = None,
            goal_factor: float = 1.0, draw_factor: float = 1.0) -> dict:
    now = now or datetime.now(timezone.utc)
    hist = history.sort_values("date", kind="stable")
    out = []
    for p in matches:
        lh, la = lambdas(model, p.home, p.away)
        out.append(_entry(p.id, p.start_utc, p.home, p.away, p.matchday, matrix(lh, la, model.rho),
                          lh, la, model.rho, odds.get((p.home, p.away)), model_weight, hist,
                          goal_odds=(goal_odds or {}).get((p.home, p.away)),
                          goal_factor=goal_factor, draw_factor=draw_factor))
    return {"updated": _iso(now), "competition": "LaLiga", "matches": out}


def _type(p) -> str:
    if p.round in ("league-phase", "group-stage"):
        return "league"
    if p.round == "final":
        return "final"
    return {1: "first_leg", 2: "second_leg"}.get(p.leg, "single")


# Competitions (besides LaLiga) whose goals come from the 1X2 + over/under 2.5 odds when there are goal odds:
# Copa yes (exact-score likelihood +0.13, points level); Champions League no (−0.13 pts/match, borderline).
# docs/research/CUP_MARKET_GOALS.md
MARKET_GOALS_CUPS = {"Copa"}


def predict_espn(model: DCModel, upcoming: list, all_matches: list, model_weight: float, history: pd.DataFrame,
                 competition: str, now: datetime | None = None, goal_odds: dict | None = None) -> dict:
    """Champions League: Kicktipp scores after extra time and penalties (shootout goals are added).
    Copa: scored at 90' (`SCORED_AT_90`). `goal_odds` (over, under 2.5) are only used in `MARKET_GOALS_CUPS`."""
    from frp.evaluation import match_matrix
    from frp.model.knockout import SCORED_AT_90
    scored_after = "90" if competition in SCORED_AT_90 else "penalties"
    now = now or datetime.now(timezone.utc)
    hist = history.sort_values("date", kind="stable")
    out = []
    for p in upcoming:
        m90, extra_time, first_leg, warning = match_matrix(model, p, all_matches)
        lh, la = (extra_time[0], extra_time[1]) if extra_time else lambdas(model, p.home, p.away, p.competition, p.neutral)
        knockout = {"type": _type(p), "first_leg": f"{first_leg[0]}-{first_leg[1]}" if first_leg else None,
                    "warning": warning, "extra_time": extra_time[2] if extra_time else None}
        goals = (goal_odds or {}).get((p.home, p.away)) if competition in MARKET_GOALS_CUPS else None
        out.append(_entry(p.id, p.start_utc, p.home, p.away, None, m90, lh, la, model.rho, p.odds,
                          model_weight, hist, extra_time, knockout, scored_after, goal_odds=goals, with_draw=False))
    return {"updated": _iso(now), "competition": competition, "matches": out}


def write_json_atomic(data: dict, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1))
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
