import itertools

import numpy as np
import pandas as pd

from frp import pool
from frp.kicktipp import points


def test_points_vec_matches_kicktipp():
    res = np.array(list(itertools.product(range(6), range(6))))
    for pick in itertools.product(range(5), range(5)):
        got = pool.points_vec(*pick, res[:, 0], res[:, 1])
        assert got.tolist() == [points(pick, (int(r[0]), int(r[1]))) for r in res]


def _picks(rows):
    return pd.DataFrame(rows, columns=["competition", "round", "home", "away", "result", "player", "pick", "points", "double"])


PAIRS = {"us": ["a", "b"], "rivals": {"cd": ["c", "d"], "ef": ["e", "f"]}}


def _history(n=40, lead=0, rival_pick="2-1"):
    rows = []
    teams = list(pool.LALIGA_CODES)
    for k in range(n):
        h, a = teams[k % 20], teams[(k + 1) % 20]
        for p in "abcdef":
            pts = 2 + (lead if p in "cd" and k == 0 else 0)
            rows.append(["LaLiga", k // 10 + 1, h, a, "1-0", p, rival_pick if p in "cdef" else "2-1", pts, 0])
    return _picks(rows)


def _laliga(n=40):
    teams = list(pool.LALIGA_CODES)
    return pd.DataFrame([{"home": pool.LALIGA_CODES[teams[k % 20]], "away": pool.LALIGA_CODES[teams[(k + 1) % 20]],
                          "odds_1": 2.0, "odds_x": 3.4, "odds_2": 3.8} for k in range(n)])


def _match():
    m = np.zeros((11, 11))
    m[1, 0], m[2, 1], m[1, 1] = 0.5, 0.3, 0.2
    return pool.Match("x – y", m, (0.8, 0.2, 0.0))


def test_standings_and_remaining():
    h = _history()
    assert pool.standings(h) == {p: 80 for p in "abcdef"}
    assert pool.remaining_matches(h) == sum(pool.SEASON_MATCHES.values()) - 40
    assert pool.remaining_matches(h, after=10) == sum(pool.SEASON_MATCHES.values()) - 50


def test_rival_model_uses_past_picks():
    rm = pool.rival_model(_history(), _laliga(), ["c", "d", "e", "f"])
    assert rm.picks.shape == (40, 4, 2)
    s = rm.sample((0.5, 0.25, 0.25), 100, np.random.default_rng(0))
    assert (s == np.array([2, 1])).all()


def test_plan_all_equal_is_a_three_way_tie():
    h = _history()
    pl = pool.plan([_match()], h, PAIRS, pool.rival_model(h, _laliga(), ["c", "d", "e", "f"]), sims=2000)
    assert set(pl.p_win_now) == {"us", "cd", "ef"}
    assert abs(sum(pl.p_win_now.values()) - 1) < 1e-6


def _last_match(h, m, **kw):
    saved = pool.SEASON_MATCHES.copy()
    try:
        pool.SEASON_MATCHES.clear()
        pool.SEASON_MATCHES.update({"LaLiga": 41})  # only this match left
        return pool.plan([m], h, PAIRS, pool.rival_model(h, _laliga(), ["c", "d", "e", "f"]), sims=4000)
    finally:
        pool.SEASON_MATCHES.clear()
        pool.SEASON_MATCHES.update(saved)


def test_plan_keeps_the_model_pick_when_it_already_wins():
    # Rivals pick 2-1 and lead by 2 each (4 per pair). Our 1-0 (P 0.5) wins whenever it's exact.
    pl = _last_match(_history(lead=2), _match())
    assert pl.remaining == 0
    assert pl.picks[0][1:4] == ((1, 0), (1, 0), (1, 0))
    assert abs(pl.p_win_best["us"] - 0.5) < 0.03


def test_plan_deviates_when_copying_the_rivals_cannot_win():
    # Rivals pick the model's 1-0 too and lead: copying them never wins; 2-1 (P 0.3) beats them when it happens.
    pl = _last_match(_history(lead=1, rival_pick="1-0"), _match())
    assert pl.p_win_now["us"] == 0.0
    assert (2, 1) in pl.picks[0][2:4]  # one of the pair is enough (the other keeps the cheaper 1-0)
    assert abs(pl.p_win_best["us"] - 0.3) < 0.03


def test_matches_from_site_skips_extra_time():
    data = {"matches": [
        {"home": "A", "away": "B", "lambda": {"home": 1.5, "away": 1.0}, "rho": -0.05,
         "prob": {"1": 0.5, "X": 0.25, "2": 0.25}, "scored_after": "90"},
        {"home": "C", "away": "D", "lambda": {"home": 1.5, "away": 1.0}, "rho": -0.05,
         "prob": {"1": 0.5, "X": 0.25, "2": 0.25}, "scored_after": "penalties"},
    ]}
    ms = pool.matches_from_site(data, "LaLiga")
    assert [m.label for m in ms] == ["LaLiga: A – B"]
    i, j = np.indices((11, 11))
    assert abs(ms[0].matrix[i > j].sum() - 0.5) < 1e-9


def test_matches_from_site_marks_the_double_points_match():
    m = {"lambda": {"home": 1.5, "away": 1.0}, "rho": -0.05, "prob": {"1": 0.5, "X": 0.25, "2": 0.25}, "scored_after": "90"}
    data = {"matches": [{**m, "home": "A", "away": "B"}, {**m, "home": "C", "away": "D"}]}
    ms = pool.matches_from_site(data, "Premier", double=("C – D",))
    assert [x.weight for x in ms] == [1, 2]


def test_plan_doubles_points_and_costs_of_a_double_match():
    single = _last_match(_history(lead=1, rival_pick="1-0"), _match())
    m = _match()
    m.weight = 2
    double = _last_match(_history(lead=1, rival_pick="1-0"), m)
    assert double.picks[0][0].endswith("(double points)")
    assert double.picks[0][2:4] == single.picks[0][2:4]
    assert abs(double.picks[0][4] - 2 * single.picks[0][4]) < 0.002
    assert abs(double.picks[0][5] - 2 * single.picks[0][5]) < 0.002


def test_report_adds_the_rivals_likely_picks_under_each_match():
    pl = pool.Plan({"us": 0.2, "cd": 0.5, "ef": 0.3}, {"us": 0.2, "cd": 0.5, "ef": 0.3},
                   [("LaLiga: X – Y", (2, 1), (2, 1), (2, 1), 0.0, 0.0)], 100)
    text = pool.report(pl, PAIRS, [{"c": [("2-1", 0.6), ("1-0", 0.2)]}])
    assert "LaLiga: X – Y: a 2-1, b 2-1\n  Rivals (likely): c 2-1 (or 1-0)" in text
    assert "Rivals" not in pool.report(pl, PAIRS)
