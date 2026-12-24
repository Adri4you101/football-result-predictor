import json
from datetime import datetime, timedelta, timezone

import pytest
from synthetic import simulate

from frp.model.dixon_coles import fit, lambdas, matrix
from frp.model.market import prob_1x2
from frp.prediction import predict, write_json_atomic
from frp.sources.fdorg import Match

NOW = datetime(2026, 12, 8, 6, 17, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def context():
    df = simulate()
    model = fit(df, ref_date=df.date.max() + timedelta(days=1))
    matches = [
        Match(1, datetime(2026, 12, 12, 20, 0, tzinfo=timezone.utc), "Strong", "Weak", 16),
        Match(2, datetime(2026, 12, 13, 15, 15, tzinfo=timezone.utc), "C", "B", 16),
    ]
    odds = {("Strong", "Weak"): (1.3, 5.5, 9.0)}
    return df, model, matches, odds


def test_schema_and_probabilities(context):
    df, model, matches, odds = context
    d = predict(model, matches, odds, 0.5, df, now=NOW)
    assert d["updated"] == "2026-12-08T06:17:00Z" and d["competition"] == "LaLiga"
    p = d["matches"][0]
    assert set(p) == {"id", "start_utc", "home", "away", "matchday", "prob", "top3", "best",
                      "partner", "split", "lambda", "rho", "model_weight", "odds", "profile", "knockout", "scored_after",
                      "model_prob", "draw", "trial", "goals_source", "goal_markets"}
    assert p["knockout"] is None and p["scored_after"] == "90"
    # the 1X2 shown is the odds' one (better calibrated); the blend's goes in model_prob
    from frp.model.market import implied_probs
    assert [p["prob"][k] for k in ("1", "X", "2")] == pytest.approx(implied_probs(1.3, 5.5, 9.0), abs=1e-4)
    assert sum(p["model_prob"].values()) == pytest.approx(1.0, abs=1e-6)
    e = p["draw"]
    assert set(e) == {"prob", "level", "points_1_1", "gap_1_1"}
    assert e["level"] in ("low", "medium", "high") and e["gap_1_1"] >= 0
    assert p["start_utc"] == "2026-12-12T20:00:00Z"
    assert sum(p["prob"].values()) == pytest.approx(1.0, abs=1e-6)
    ps = [t["p"] for t in p["top3"]]
    assert len(ps) == 3 and ps == sorted(ps, reverse=True)
    assert set(p["best"]) == {"score", "expected_points", "most_likely"}
    assert p["odds"] == {"1": 1.3, "X": 5.5, "2": 9.0}
    assert set(p["profile"]["home"]) == {"gf_home", "ga_home", "last5_home", "last5", "last10", "streaks"}
    assert set(p["profile"]["away"]) == {"gf_away", "ga_away", "last5_away", "last5", "last10", "streaks"}
    for k, n in (("last5_home", 5), ("last5", 5), ("last10", 10)):
        assert len(p["profile"]["home"][k]) == n and set(p["profile"]["home"][k]) <= set("WDL")
    assert p["profile"]["home"]["last10"].endswith(p["profile"]["home"]["last5"])
    json.dumps(d)  # serialisable


def test_without_odds_uses_model_only(context):
    df, model, matches, odds = context
    p = predict(model, matches, odds, 0.5, df, now=NOW)["matches"][1]
    assert p["odds"] is None and p["trial"] is None
    lh, la = lambdas(model, "C", "B")
    expected = prob_1x2(matrix(lh, la, model.rho))
    assert [p["prob"][k] for k in ("1", "X", "2")] == pytest.approx(expected, abs=1e-4)


def test_atomic_write_keeps_previous(tmp_path):
    path = tmp_path / "laliga.json"
    write_json_atomic({"ok": 1}, path)
    with pytest.raises(TypeError):
        write_json_atomic({"bad": object()}, path)
    assert json.loads(path.read_text()) == {"ok": 1}
    assert not path.with_suffix(".tmp").exists()


def _em(id_, day, home, away, round_, leg=None, status="SCHEDULED", hg=None, ag=None, odds=None, neutral=False,
        competition="Champions"):
    from frp.sources.espn import EspnMatch
    return EspnMatch(id_, competition, datetime(2026, 12, day, 20, 0, tzinfo=timezone.utc), home, away, round_, leg,
                     neutral, status, hg, ag, None, None, odds)


def test_knockout_json(context):
    from frp.prediction import predict_espn
    df, model, _, _ = context
    first = _em("a", 1, "Strong", "Weak", "round-of-16", 1, "FT", 2, 1)
    second = _em("b", 15, "Weak", "Strong", "round-of-16", 2, odds=(3.0, 3.5, 2.3))
    league = _em("c", 16, "B", "C", "league-phase")
    no_first = _em("d", 16, "D", "E", "quarterfinals", 2)
    d = predict_espn(model, [second, league, no_first], [first, second, league, no_first], 0.5, df, "Champions", now=NOW)
    assert d["competition"] == "Champions"
    ps, pl, pn = d["matches"]
    assert ps["knockout"] == {"type": "second_leg", "first_leg": "2-1", "warning": None, "extra_time": 1}
    assert ps["scored_after"] == "penalties"
    assert ps["prob"]["X"] > 0  # in the second leg the match (not the tie) can be "drawn" except with i-j == 1
    assert pl["knockout"]["type"] == "league"
    assert pn["knockout"]["warning"] is not None
    assert set(ps) >= {"id", "start_utc", "home", "away", "prob", "top3", "best", "lambda", "rho", "odds", "profile"}


def test_single_match_without_draw_in_json(context):
    from frp.prediction import predict_espn
    df, model, _, _ = context
    single = _em("u", 20, "Strong", "B", "final")
    p = predict_espn(model, [single], [single], 0.5, df, "Champions", now=NOW)["matches"][0]
    assert p["knockout"]["type"] == "final" and p["knockout"]["extra_time"] == 0
    assert p["scored_after"] == "penalties"
    assert p["prob"]["X"] == pytest.approx(0.0, abs=1e-6)
    a, b = map(int, p["best"]["score"].split("-"))
    assert a != b


def test_copa_is_scored_at_90_minutes(context):
    # Since 2026-12-15 the pool scores the Copa on the 90' result: a draw is a draw
    from frp.prediction import predict_espn
    df, model, _, _ = context
    single = _em("u", 20, "B", "C", "round-of-32", competition="Copa")
    p = predict_espn(model, [single], [single], 0.5, df, "Copa", now=NOW)["matches"][0]
    assert p["knockout"]["type"] == "single" and p["knockout"]["extra_time"] is None
    assert p["scored_after"] == "90"
    assert p["prob"]["X"] > 0.15


def test_both_teams_to_score_odds_are_used_and_the_website_rebuild_matches(context):
    from frp.model.dixon_coles import matrix
    from frp.model.market import blend, implied_probs, market_goals_matrix
    df, model, matches, odds = context
    d = predict(model, matches, odds, 0.5, df, now=NOW, goal_odds={("Strong", "Weak"): (1.6, 2.3, 1.8, 1.9)})
    e = next(p for p in d["matches"] if p["home"] == "Strong")
    assert e["goal_markets"] == ["over/under 2.5", "both teams to score"]
    p_market = implied_probs(*odds[("Strong", "Weak")])
    expected = blend(market_goals_matrix(p_market, (1 / 1.6) / (1 / 1.6 + 1 / 2.3), (1 / 1.8) / (1 / 1.8 + 1 / 1.9)),
                     p_market, 0.5)
    rebuilt = blend(matrix(e["lambda"]["home"], e["lambda"]["away"], e["rho"]), p_market, e["model_weight"])
    assert abs(rebuilt - expected).max() < 1e-3


def test_goal_odds_give_the_market_goals_model(context):
    # Since 2026-12-22 the goals come from the 1X2 + over/under 2.5 odds when there are goal odds
    from frp.model.dixon_coles import matrix
    from frp.model.market import blend, implied_probs, market_goals_matrix, prob_1x2, prob_over25
    df, model, matches, odds = context
    d = predict(model, matches, odds, 0.5, df, now=NOW, goal_odds={("Strong", "Weak"): (1.6, 2.3)})
    e = next(p for p in d["matches"] if p["home"] == "Strong")
    p_market = implied_probs(*odds[("Strong", "Weak")])
    expected = market_goals_matrix(p_market, prob_over25(1.6, 2.3))
    assert e["goals_source"] == "market"
    assert e["model_prob"]["1"] == pytest.approx(p_market[0], abs=1e-4)
    # the website rebuilds the matrix from lambda and rho and blends it: it must be the same matrix
    rebuilt = blend(matrix(e["lambda"]["home"], e["lambda"]["away"], e["rho"]), p_market, e["model_weight"])
    assert abs(rebuilt - expected).max() < 1e-3
    assert prob_1x2(rebuilt)[0] == pytest.approx(p_market[0], abs=1e-3)
    assert set(e["trial"]) == {"model", "score", "expected_points"}
    assert e["trial"]["model"] == "Dixon-Coles + 1X2 odds (previous model)"
    others = [p for p in d["matches"] if p["home"] != "Strong"]
    assert all(p["goals_source"] == "model" and p["trial"] is None for p in others)


def test_espn_without_draw_indicator(context):
    from frp.prediction import predict_espn
    df, model, _, _ = context
    league = _em("c", 16, "B", "C", "league-phase", odds=(2.0, 3.4, 3.6))
    p = predict_espn(model, [league], [league], 0.5, df, "Champions", now=NOW)["matches"][0]
    assert p["draw"] is None  # in the Champions League the levels aren't calibrated


def test_split_options_in_json(context):
    df, model, matches, odds = context
    for p in predict(model, matches, odds, 0.5, df, now=NOW)["matches"]:
        best = p["best"]["expected_points"]
        assert all(o["score"] != p["best"]["score"] and best - o["expected_points"] <= 0.05 + 1e-9 for o in p["split"])


def test_partner_score_in_json(context):
    df, model, matches, odds = context
    for p in predict(model, matches, odds, 0.5, df, now=NOW)["matches"]:
        (a, b), (c, d) = (map(int, s.split("-")) for s in (p["best"]["score"], p["partner"]["score"]))
        assert (a, b) != (c, d) and (a > b) - (a < b) == (c > d) - (c < d)
        assert p["partner"]["expected_points"] <= p["best"]["expected_points"]


def test_form_by_venue():
    from datetime import date

    import pandas as pd

    from frp.prediction import _form
    h = pd.DataFrame({"date": [date(2026, 1, d) for d in range(1, 5)], "home": ["A", "B", "A", "C"],
                      "away": ["B", "A", "C", "A"], "home_goals": [2, 1, 0, 3], "away_goals": [0, 1, 1, 0]})
    assert _form(h, "A", 5) == "WDLL"
    assert _form(h, "A", 5, "home") == "WL"
    assert _form(h, "A", 5, "away") == "DL"
    assert _form(h, "A", 2) == "LL"


def test_streaks_carry_goal_averages():
    import pandas as pd

    from frp.prediction import _profile
    h = pd.DataFrame({"date": range(4), "home": ["A", "B", "A", "C"], "away": ["B", "A", "C", "A"],
                      "home_goals": [2, 1, 0, 3], "away_goals": [0, 1, 1, 0]})
    s = _profile(h, "A", True)["streaks"]
    assert [x["label"] for x in s] == ["Last 5 home", "Last 5", "Last 10"]
    assert {k: v for k, v in s[0].items() if k != "games"} == {"label": "Last 5 home", "form": "WL", "gf": 1.0, "ga": 0.5}
    assert {k: v for k, v in s[1].items() if k != "games"} == {"label": "Last 5", "form": "WDLL", "gf": 0.75, "ga": 1.25}


def test_streaks_list_the_opponents():
    import pandas as pd

    from frp.prediction import _profile
    h = pd.DataFrame({"date": pd.to_datetime(["2026-11-01", "2026-11-08", "2026-11-15"]),
                      "home": ["A", "B", "A"], "away": ["B", "A", "C"],
                      "home_goals": [2, 3, 0], "away_goals": [0, 1, 1]})
    s = _profile(h, "A", True)["streaks"]
    assert s[0]["games"] == [{"date": "2026-11-01", "opponent": "B", "venue": "H", "score": "2-0"},
                             {"date": "2026-11-15", "opponent": "C", "venue": "H", "score": "0-1"}]
    assert [(g["opponent"], g["venue"], g["score"]) for g in s[1]["games"]] == [("B", "H", "2-0"), ("B", "A", "1-3"),
                                                                                ("C", "H", "0-1")]
    assert [len(x["games"]) for x in s] == [len(x["form"]) for x in s]


def test_copa_uses_goal_odds_champions_does_not(context):
    from frp.prediction import predict_espn
    df, model, _, _ = context
    goals = {("B", "C"): (1.8, 2.0)}
    copa = _em("u", 20, "B", "C", "round-of-32", competition="Copa", odds=(2.0, 3.4, 3.6))
    p = predict_espn(model, [copa], [copa], 0.5, df, "Copa", now=NOW, goal_odds=goals)["matches"][0]
    assert p["goals_source"] == "market" and p["trial"] is not None
    league = _em("c", 16, "B", "C", "league-phase", odds=(2.0, 3.4, 3.6))
    p = predict_espn(model, [league], [league], 0.5, df, "Champions", now=NOW, goal_odds=goals)["matches"][0]
    assert p["goals_source"] == "model" and p["trial"] is None


def _factor_entry(goal_factor=1.0, draw_factor=1.0, goal_odds=None):
    import pandas as pd

    from frp.model.dixon_coles import matrix
    from frp.prediction import _entry
    hist = pd.DataFrame({"date": pd.to_datetime(["2026-11-01"]), "home": ["A"], "away": ["B"],
                         "home_goals": [1], "away_goals": [0]})
    return _entry("x", NOW, "A", "B", 17, matrix(1.4, 1.1, -0.05), 1.4, 1.1, -0.05, (2.0, 3.4, 3.8), 0.5, hist,
                  goal_odds=goal_odds, goal_factor=goal_factor, draw_factor=draw_factor)


def test_entry_applies_goal_and_draw_factors():
    from frp.prediction import _entry  # noqa: F401
    base = _factor_entry()
    assert "draw_factor" not in base and base == _factor_entry(1.0, 1.0)
    more = _factor_entry(goal_factor=1.1)
    assert more["lambda"]["home"] == round(1.4 * 1.1, 3) and more["lambda"]["away"] == round(1.1 * 1.1, 3)
    draws = _factor_entry(draw_factor=1.1)
    assert draws["draw_factor"] == 1.1 and draws["prob"]["X"] > base["prob"]["X"]
    market = _factor_entry(goal_odds=(1.9, 1.9))
    market_more = _factor_entry(goal_factor=1.1, goal_odds=(1.9, 1.9))
    assert abs(market_more["lambda"]["home"] - market["lambda"]["home"] * 1.1) < 0.002
