"""Backtest with temporal validation: each week the model is fitted only with earlier matches."""
import math
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import pandas as pd

from frp.kicktipp import Score, best_prediction, points
from frp.model.dixon_coles import fit, lambdas, matrix
from frp.model.market import Prob1X2, blend, implied_probs, market_goals_matrix, prob_1x2, prob_over25

WEIGHTS = tuple(i / 10 for i in range(11))


@dataclass
class Summary:
    n: int
    hit_1x2: float
    hit_exact: float
    mean_points: float
    log_loss: float


@dataclass
class Prediction:
    date: date
    home: str
    away: str
    matrix: np.ndarray
    p_market: Prob1X2 | None
    actual: Score
    extra_time: tuple[float, float, int] | None = None  # (λ home, λ away, difference) if there can be extra time
    p_over25: float | None = None  # P(over 2.5 goals) from the odds, for the trial model


def _sign(s: Score) -> int:
    return (s[0] > s[1]) - (s[0] < s[1])


def _index_1x2(s: Score) -> int:
    return {1: 0, 0: 1, -1: 2}[_sign(s)]


def summarise(picks: list[Score], probs: list[Prob1X2], actuals: list[Score]) -> Summary:
    n = len(actuals)
    if n == 0:
        return Summary(0, math.nan, math.nan, math.nan, math.nan)
    return Summary(
        n=n,
        hit_1x2=sum(_sign(p) == _sign(r) for p, r in zip(picks, actuals)) / n,
        hit_exact=sum(p == r for p, r in zip(picks, actuals)) / n,
        mean_points=sum(points(p, r) for p, r in zip(picks, actuals)) / n,
        log_loss=-sum(math.log(max(pr[_index_1x2(r)], 1e-12)) for pr, r in zip(probs, actuals)) / n,
    )


def _monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def predictions(matches: pd.DataFrame, since: date, xi: float = 0.0019) -> list[Prediction]:
    df = matches.copy()
    df["date"] = pd.to_datetime(df["date"]).dt.date
    target = df[df["date"] >= since]
    out = []
    for monday, week in target.groupby(target["date"].map(_monday), sort=True):
        model = fit(df, ref_date=monday, xi=xi)
        for f in week.itertuples():
            lh, la = lambdas(model, f.home, f.away)
            out.append(Prediction(f.date, f.home, f.away, matrix(lh, la, model.rho),
                                  implied_probs(f.odds_1, f.odds_x, f.odds_2),
                                  (int(f.home_goals), int(f.away_goals)),
                                  p_over25=prob_over25(getattr(f, "odds_over25", None), getattr(f, "odds_under25", None))))
    return out


def evaluated_matrix(p: Prediction, model_weight: float) -> np.ndarray:
    """Blends with the market at 90' (the odds are 1X2 at 90') and then applies extra time and penalties."""
    from frp.model.knockout import final_matrix
    m = blend(p.matrix, p.p_market, model_weight)
    return final_matrix(m, *p.extra_time) if p.extra_time else m


def evaluate(preds: list[Prediction], model_weight: float) -> Summary:
    picks, probs = [], []
    for p in preds:
        m = evaluated_matrix(p, model_weight)
        picks.append(best_prediction(m)[0])
        probs.append(prob_1x2(m))
    return summarise(picks, probs, [p.actual for p in preds])


def production_matrix(p: Prediction, model_weight: float) -> np.ndarray:
    """What the website recommends since 2026-12-22: the "1X2 + over/under 2.5" matrix when there are goal odds
    (and no extra time), else the Dixon-Coles blend."""
    if not p.extra_time:
        m = market_goals_matrix(p.p_market, p.p_over25)
        if m is not None:
            return m
    return evaluated_matrix(p, model_weight)


def evaluate_production(preds: list[Prediction], model_weight: float) -> Summary:
    picks, probs = [], []
    for p in preds:
        m = production_matrix(p, model_weight)
        picks.append(best_prediction(m)[0])
        probs.append(prob_1x2(m))
    return summarise(picks, probs, [p.actual for p in preds])


def evaluate_trial(preds: list[Prediction], model_weight: float) -> tuple[Summary, Summary]:
    """Model "1X2 odds + over/under 2.5" (production since 2026-12-22) against the Dixon-Coles blend (the previous
    production), on the same matches (only those with goal odds)."""
    with_odds = [(p, market_goals_matrix(p.p_market, p.p_over25)) for p in preds]
    with_odds = [(p, m) for p, m in with_odds if m is not None]
    trial = summarise([best_prediction(m)[0] for _, m in with_odds], [prob_1x2(m) for _, m in with_odds],
                      [p.actual for p, _ in with_odds])
    return trial, evaluate([p for p, _ in with_odds], model_weight)


def evaluate_naive(preds: list[Prediction]) -> Summary:
    """2-1 to the market favourite (1-2 if it's the away side), 1-1 if there are no odds or the draw is favourite."""
    picks, probs = [], []
    for p in preds:
        pm = p.p_market
        if pm is None or pm[1] >= max(pm[0], pm[2]):
            picks.append((1, 1))
        else:
            picks.append((2, 1) if pm[0] >= pm[2] else (1, 2))
        probs.append(pm or (1 / 3, 1 / 3, 1 / 3))
    return summarise(picks, probs, [p.actual for p in preds])


def evaluate_fixed(preds: list[Prediction], score: Score) -> Summary:
    """Baseline: always pick the same score (uniform probabilities for the log-loss)."""
    return summarise([score] * len(preds), [(1 / 3, 1 / 3, 1 / 3)] * len(preds), [p.actual for p in preds])


def backtest(matches: pd.DataFrame, since: date, model_weight: float, xi: float = 0.0019) -> Summary:
    return evaluate(predictions(matches, since, xi), model_weight)


def choose_weight(preds: list[Prediction], weights=WEIGHTS) -> tuple[float, dict[float, Summary]]:
    results = {w: evaluate(preds, w) for w in weights}
    best = max(weights, key=lambda w: (round(results[w].mean_points, 9), -results[w].log_loss))
    return best, results


def split(preds: list[Prediction], cutoff: date) -> tuple[list[Prediction], list[Prediction]]:
    """Splits into (before cutoff, from cutoff): choose the weight with some matches and measure with others."""
    return [p for p in preds if p.date < cutoff], [p for p in preds if p.date >= cutoff]


MAX_FIRST_LEG_DAYS = 60


def find_first_leg(matches: list, second_leg) -> tuple[int, int] | None:
    """First-leg result (first-leg orientation) of THIS tie: same round, the same two teams with
    swapped roles and at most MAX_FIRST_LEG_DAYS before. The most recent one if there were several."""
    candidates = [p for p in matches
                  if p.competition == second_leg.competition and p.leg == 1 and p.round == second_leg.round
                  and p.home == second_leg.away and p.away == second_leg.home and p.home_goals is not None
                  and timedelta(0) < second_leg.start_utc - p.start_utc <= timedelta(days=MAX_FIRST_LEG_DAYS)]
    if not candidates:
        return None
    first = max(candidates, key=lambda p: p.start_utc)
    return first.home_goals, first.away_goals


def match_matrix(model, p, all_matches: list):
    """(90' matrix, extra-time parameters or None, first leg, warning) of an ESPN match."""
    from frp.model.knockout import (CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR, ROUNDS_WITHOUT_EXTRA_TIME, SCORED_AT_90,
                                    adjust_draws, extra_time_difference)
    lh, la = lambdas(model, p.home, p.away, competition=p.competition, neutral=p.neutral)
    first_leg = find_first_leg(all_matches, p) if p.leg == 2 else None
    warning = "First leg unknown: prediction at 90' only" if p.leg == 2 and first_leg is None else None
    d = None if p.competition in SCORED_AT_90 else extra_time_difference(p.round, p.leg, first_leg)
    m90 = matrix(lh, la, model.rho)
    if p.competition == "Champions" and p.round in ROUNDS_WITHOUT_EXTRA_TIME:
        m90 = adjust_draws(m90, CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR)
    return m90, (None if d is None else (lh, la, d)), first_leg, warning


def espn_predictions(training: pd.DataFrame, matches: list, since: date,
                     xi: float = 0.0019) -> list[Prediction]:
    """Like `predictions`, for Champions/Copa: actual result as the pool scores it (see `kicktipp_result`)."""
    from frp.sources.espn import kicktipp_result
    df = training.copy()
    df["date"] = pd.to_datetime(df["date"]).dt.date
    target = [p for p in matches if p.finished and p.start_utc.date() >= since]
    out, by_week = [], {}
    for p in target:
        by_week.setdefault(_monday(p.start_utc.date()), []).append(p)
    for monday in sorted(by_week):
        model = fit(df, ref_date=monday, xi=xi)
        for p in by_week[monday]:
            actual = kicktipp_result(p)
            if actual is None:  # 90' score unknown
                continue
            m90, extra_time, _, _ = match_matrix(model, p, matches)
            out.append(Prediction(p.start_utc.date(), p.home, p.away, m90,
                                  implied_probs(*p.odds) if p.odds else None, actual, extra_time))
    return out
