from datetime import date, datetime, timezone

import numpy as np
import pytest

from frp.bar import bar_prediction, bet_1x2, exact_bet, weekend, weekend_match
from frp.sources.fdorg import Match


def _utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


@pytest.mark.parametrize("now,expected", [
    (_utc(2026, 12, 8, 10), (date(2026, 12, 12), date(2026, 12, 13))),   # Tuesday -> next weekend
    (_utc(2026, 12, 12, 10), (date(2026, 12, 12), date(2026, 12, 13))),  # Saturday -> this weekend
    (_utc(2026, 12, 13, 22, 30), (date(2026, 12, 12), date(2026, 12, 13))),  # Sunday 23:30 in Madrid -> this one
    (_utc(2026, 12, 13, 23, 30), (date(2026, 12, 19), date(2026, 12, 20))),  # already Monday in Madrid
])
def test_weekend(now, expected):
    assert weekend(now) == expected


def test_weekend_match_only_saturday_and_sunday():
    ps = [Match(1, _utc(2026, 12, 11, 20), "Real Madrid", "Sevilla", 16),   # Friday: doesn't count
          Match(2, _utc(2026, 12, 13, 20), "Betis", "Barcelona", 16)]
    wknd = (date(2026, 12, 12), date(2026, 12, 13))
    assert weekend_match(ps, "Real Madrid", wknd) is None
    assert weekend_match(ps, "Barcelona", wknd).id == 2


def test_exact_bet_is_the_most_likely_not_the_most_points():
    m = np.zeros((11, 11))
    m[1, 1] = 0.20
    for i, j in [(1, 0), (2, 1), (2, 0), (3, 1), (3, 0)]:
        m[i, j] = 0.16
    assert exact_bet(m) == ("1-1", pytest.approx(0.20))


def test_bet_1x2():
    assert bet_1x2((0.3, 0.25, 0.45)) == ("2", pytest.approx(0.45))


def test_bar_prediction_joint_probability():
    madrid = {"team": "Real Madrid", "match": None, "type": "exact", "pick": "2-0", "prob": 0.15}
    barca = {"team": "Barcelona", "match": None, "type": "exact", "pick": "2-1", "prob": 0.12}
    cac = {"team": "Cacereño", "match": None, "type": "1X2", "pick": "1", "prob": 0.5}
    d = bar_prediction([madrid, barca, cac], (date(2026, 12, 12), date(2026, 12, 13)), _utc(2026, 12, 8, 6))
    assert d["joint_prob"] == pytest.approx(0.15 * 0.12 * 0.5)
    assert d["weekend"] == {"saturday": "2026-12-12", "sunday": "2026-12-13"}
    without = dict(madrid, prob=None, pick=None, warning="Not playing this weekend")
    assert bar_prediction([without, barca, cac], (date(2026, 12, 12), date(2026, 12, 13)), _utc(2026, 12, 8, 6))["joint_prob"] is None


def test_build_bar_with_models():
    from datetime import timedelta

    from synthetic import simulate

    from frp.bar import build_bar
    from frp.model.dixon_coles import fit
    from frp.sources.rfef import RfefMatch
    df = simulate()
    m = fit(df, ref_date=df.date.max() + timedelta(days=1))
    laliga = [Match(1, _utc(2026, 12, 12, 20), "Strong", "Real Madrid", 16),
              Match(2, _utc(2026, 12, 13, 15), "Barcelona", "Weak", 16)]
    rfef = [RfefMatch("9", _utc(2026, 12, 13, 11), "B", "Cacereño", None, None, 16)]
    d = build_bar(laliga, m, {(("Barcelona", "Weak")): (1.3, 5.5, 9.0)}, 0.5, rfef, m, _utc(2026, 12, 8, 6))
    madrid, barca, cac = d["bets"]
    assert madrid["team"] == "Real Madrid" and madrid["type"] == "exact" and madrid["match"]["home"] == "Strong"
    assert madrid["match"]["id"] == 1 and barca["match"]["id"] == 2  # links to the LaLiga tab's detail
    assert barca["prob"] > 0 and cac["type"] == "1X2" and cac["pick"] in ("1", "X", "2")
    assert set(cac["prob_1x2"]) == {"1", "X", "2"}
    assert d["joint_prob"] == pytest.approx(madrid["prob"] * barca["prob"] * cac["prob"], rel=1e-3)


def test_cacereno_already_played_and_honest_warning():
    from datetime import timedelta

    from synthetic import simulate

    from frp.bar import build_bar
    from frp.model.dixon_coles import fit
    from frp.sources.rfef import RfefMatch
    df = simulate()
    m = fit(df, ref_date=df.date.max() + timedelta(days=1))
    rfef = [RfefMatch("9", _utc(2026, 12, 12, 11), "B", "Cacereño", 1, 2, 16)]
    d = build_bar([], m, {}, 0.5, rfef, m, _utc(2026, 12, 13, 6))  # Sunday: Saturday's match was already played
    madrid, _, cac = d["bets"]
    assert cac["warning"] == "Already played: B 1-2 Cacereño" and cac["pick"] is None
    assert "no pending" in madrid["warning"].lower()


def test_bar_without_rfef_data_keeps_madrid_and_barca():
    from datetime import timedelta

    from synthetic import simulate

    from frp.bar import build_bar
    from frp.model.dixon_coles import fit
    df = simulate()
    m = fit(df, ref_date=df.date.max() + timedelta(days=1))
    laliga = [Match(1, _utc(2026, 12, 12, 20), "Strong", "Real Madrid", 16)]
    d = build_bar(laliga, m, {}, 0.5, [], None, _utc(2026, 12, 8, 6))
    assert d["bets"][0]["pick"] is not None
    assert "no primera rfef data" in d["bets"][2]["warning"].lower()


def test_cacereno_rule_home_unless_clear_away_favourite():
    from frp.bar import bet_rfef
    assert bet_rfef((0.40, 0.30, 0.30)) == ("1", pytest.approx(0.40))
    assert bet_rfef((0.25, 0.40, 0.35)) == ("1", pytest.approx(0.25))  # never a draw
    assert bet_rfef((0.32, 0.28, 0.40)) == ("1", pytest.approx(0.32))  # away ahead, but not clearly
    assert bet_rfef((0.25, 0.25, 0.50)) == ("2", pytest.approx(0.50))


def test_cacereno_renamed_at_the_source():
    from frp.bar import _cacereno_bet
    from frp.sources.rfef import RfefMatch
    rfef = [RfefMatch("9", _utc(2026, 12, 13, 11), "B", "CP Cacereno SAD", None, None, 16)]
    cac = _cacereno_bet(rfef, object(), (date(2026, 12, 12), date(2026, 12, 13)), None)
    assert "doesn't appear" in cac["warning"] and cac["pick"] is None


def test_build_bar_uses_goal_odds_like_the_website():
    from datetime import timedelta

    from synthetic import simulate

    from frp.bar import build_bar, exact_bet
    from frp.model.dixon_coles import fit
    from frp.model.market import implied_probs, market_goals_matrix, prob_over25
    df = simulate()
    m = fit(df, ref_date=df.date.max() + timedelta(days=1))
    laliga = [Match(2, _utc(2026, 12, 13, 15), "Barcelona", "Weak", 16)]
    odds, goals = {("Barcelona", "Weak"): (1.3, 5.5, 9.0)}, {("Barcelona", "Weak"): (1.4, 2.9)}
    d = build_bar(laliga, m, odds, 0.5, [], None, _utc(2026, 12, 8, 6), goal_odds=goals)
    pick, prob = exact_bet(market_goals_matrix(implied_probs(1.3, 5.5, 9.0), prob_over25(1.4, 2.9)))
    barca = d["bets"][1]
    assert barca["pick"] == pick and barca["prob"] == pytest.approx(prob, abs=1e-4)
