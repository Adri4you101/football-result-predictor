import math
from datetime import timedelta

import numpy as np
import pandas as pd
import pytest
from synthetic import simulate

from frp.evaluation import backtest, predictions, summarise


def test_summary_counts_correctly():
    picks = [(2, 1), (1, 1), (0, 1), (2, 0)]
    actuals = [(2, 1), (0, 0), (1, 2), (0, 1)]
    probs = [(0.5, 0.25, 0.25)] * 4
    r = summarise(picks, probs, actuals)
    assert r.n == 4
    assert r.hit_1x2 == 0.75
    assert r.hit_exact == 0.25
    assert r.mean_points == pytest.approx(3.0)  # 6 + 3 + 3 + 0
    assert r.log_loss == pytest.approx(-(math.log(0.5) + 3 * math.log(0.25)) / 4)


def test_backtest_without_leakage():
    df = simulate()
    since = df.date.iloc[len(df) // 2]
    p1 = predictions(df, since=since)
    absurd = pd.DataFrame([(df.date.max() + timedelta(days=1), "Weak", "Strong", 9, 0, np.nan, np.nan, np.nan)],
                          columns=df.columns)
    p2 = predictions(pd.concat([df, absurd], ignore_index=True), since=since)
    assert len(p1) > 40 and len(p2) == len(p1) + 1
    for a, b in zip(p1, p2):
        assert np.allclose(a.matrix, b.matrix)


def test_backtest_reasonable_summary():
    df = simulate()
    r = backtest(df, since=df.date.iloc[len(df) // 2], model_weight=1.0)
    assert r.n > 40 and 0.3 < r.hit_1x2 < 0.9


def test_split_by_date_without_overlap():
    from frp.evaluation import split
    df = simulate()
    preds = predictions(df, since=df.date.iloc[len(df) // 2])
    cutoff = preds[len(preds) // 2].date
    before, after = split(preds, cutoff)
    assert len(before) + len(after) == len(preds)
    assert all(p.date < cutoff for p in before) and all(p.date >= cutoff for p in after)
    assert before and after


def _espn(id_, day, home, away, hg, ag, round_="round-of-16", leg=None, status="FT", hp=None, ap=None,
          competition="Champions", goals90=None):
    from datetime import datetime, timezone

    from frp.sources.espn import EspnMatch
    return EspnMatch(id_, competition, datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc).replace(hour=20),
                     home, away, round_, leg, False, status, hg, ag, hp, ap, None, goals90)


def test_knockouts_use_first_leg_and_score_after_penalties():
    from frp.evaluation import espn_predictions
    df = simulate()
    end = df.date.max()
    first = _espn("1", end + timedelta(days=10), "Strong", "Weak", 2, 0, leg=1)
    second = _espn("2", end + timedelta(days=17), "Weak", "Strong", 2, 0, leg=2, status="PEN", hp=3, ap=4)
    preds = espn_predictions(df, [first, second], since=end + timedelta(days=1))
    assert [p.actual for p in preds] == [(2, 0), (5, 4)]  # 2-0 + shootout 3-4
    from frp.evaluation import evaluated_matrix
    m_second = evaluated_matrix(preds[1], 1.0)
    assert m_second[2, 0] == 0  # the second-leg home side levelled the tie with 2-0: goes to extra time
    assert np.trace(evaluated_matrix(preds[0], 1.0)) > 0  # in the first leg a draw is possible
    assert preds[0].extra_time is None


def test_copa_backtest_uses_the_90_minute_result():
    from frp.evaluation import espn_predictions, evaluated_matrix
    df = simulate()
    end = df.date.max()
    pen = _espn("1", end + timedelta(days=10), "Strong", "Weak", 2, 2, status="PEN", hp=4, ap=3,
                competition="Copa", round_="round-of-32", goals90=(1, 1))
    unknown = _espn("2", end + timedelta(days=10), "Weak", "Strong", 1, 2, status="AET",
                    competition="Copa", round_="round-of-32")
    preds = espn_predictions(df, [pen, unknown], since=end + timedelta(days=1))
    assert [p.actual for p in preds] == [(1, 1)]  # without a known 90' score the match is left out
    assert preds[0].extra_time is None and np.trace(evaluated_matrix(preds[0], 1.0)) > 0


def test_blend_before_extra_time():
    from frp.evaluation import Prediction, evaluated_matrix
    from frp.model.dixon_coles import matrix
    p = Prediction(None, "A", "B", matrix(1.3, 1.2, -0.05), (0.3, 0.4, 0.3), (1, 0), (1.3, 1.2, 0))
    m = evaluated_matrix(p, 0.0)
    assert np.trace(m) == pytest.approx(0.0, abs=1e-8)  # single match: no draws after penalties


def test_config_old_format(tmp_path):
    import json

    from frp.config import model_config
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"model_weight": 0.4, "xi": 0.002}))
    c = model_config(path)
    assert c["LaLiga"] == {"model_weight": 0.4, "xi": 0.002, "goal_factor": 1.0, "draw_factor": 1.0}
    assert c["Champions"]["model_weight"] == 0.4 and c["Copa"]["model_weight"] == 0.4
    assert model_config(tmp_path / "does_not_exist.json")["LaLiga"]["model_weight"] == 0.5


def test_find_first_leg_picks_this_tie():
    from datetime import date

    from frp.evaluation import find_first_leg
    old = _espn("v", date(2024, 3, 5), "Real Madrid", "Manchester City", 3, 3, round_="quarterfinals", leg=1)
    other_round = _espn("o", date(2026, 2, 17), "Real Madrid", "Manchester City", 1, 1, round_="knockout-round-playoffs", leg=1)
    good = _espn("b", date(2026, 3, 10), "Real Madrid", "Manchester City", 3, 0, round_="round-of-16", leg=1)
    second = _espn("x", date(2026, 3, 17), "Manchester City", "Real Madrid", None, None, round_="round-of-16", leg=2)
    assert find_first_leg([old, other_round, good, second], second) == (3, 0)
    assert find_first_leg([old, second], second) is None


def test_evaluate_trial_only_matches_with_goal_odds():
    from frp.evaluation import Prediction, evaluate_trial
    from frp.model.dixon_coles import matrix
    base = matrix(1.4, 1.1, -0.05)
    with_odds = Prediction(None, "A", "B", base, (0.45, 0.27, 0.28), (1, 0), p_over25=0.5)
    without = Prediction(None, "C", "D", base, (0.45, 0.27, 0.28), (2, 2))
    trial, production = evaluate_trial([with_odds, without], model_weight=0.5)
    assert trial.n == 1 and production.n == 1  # same sample for a paired comparison


def test_champions_league_phase_has_fewer_draws():
    from frp.evaluation import match_matrix
    from frp.model.dixon_coles import fit
    df = simulate()
    model = fit(df, ref_date=df.date.max() + timedelta(days=1))
    league = _espn("l", df.date.max() + timedelta(days=5), "B", "C", None, None, round_="league-phase", status="SCHEDULED")
    first = _espn("i", df.date.max() + timedelta(days=5), "B", "C", None, None, round_="round-of-16", leg=1, status="SCHEDULED")
    m_league, _, _, _ = match_matrix(model, league, [])
    m_first, _, _, _ = match_matrix(model, first, [])
    from frp.model.knockout import CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR as f
    assert np.trace(m_league) == pytest.approx(f * np.trace(m_first) / (1 - (1 - f) * np.trace(m_first)))


def test_evaluate_production_uses_goal_odds_when_there_are():
    import numpy as np

    from frp.evaluation import Prediction, evaluate, evaluate_production, production_matrix
    from frp.model.dixon_coles import matrix
    from frp.model.market import market_goals_matrix
    p_market = (0.5, 0.27, 0.23)
    with_goals = Prediction(None, "A", "B", matrix(1.2, 1.0, 0.0), p_market, (2, 1), p_over25=0.6)
    without = Prediction(None, "C", "D", matrix(1.2, 1.0, 0.0), p_market, (1, 1))
    assert np.allclose(production_matrix(with_goals, 0.5), market_goals_matrix(p_market, 0.6))
    assert evaluate_production([without], 0.5) == evaluate([without], 0.5)
