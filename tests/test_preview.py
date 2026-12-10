from datetime import date, timedelta

import pandas as pd
import pytest

from frp.preview import form, generate_preview, h2h, key_stats, standings, streak

D0 = date(2026, 8, 20)


def _p(k, home, away, hg, ag, hth=0, hta=0, sh=10, sa=10, oth=4, ota=4, ch=5, ca=5):
    return dict(date=D0 + timedelta(days=7 * k), season="2627", home=home, away=away,
                home_goals=hg, away_goals=ag, ht_home=hth, ht_away=hta, shots_home=sh, shots_away=sa,
                ontarget_home=oth, ontarget_away=ota, corners_home=ch, corners_away=ca)


@pytest.fixture
def season():
    rows = [
        _p(0, "A", "B", 2, 0), _p(0, "C", "D", 1, 1),
        _p(1, "B", "C", 0, 1), _p(1, "D", "A", 3, 3, hth=0, hta=1),
        _p(2, "A", "C", 1, 0), _p(2, "B", "D", 0, 0),
        _p(3, "C", "A", 2, 2), _p(3, "D", "B", 0, 1),
    ]
    return pd.DataFrame(rows)


def test_standings(season):
    t = standings(season).set_index("team")
    assert t.loc["A", "pts"] == 8 and t.loc["A", "pos"] == 1 and t.loc["A", "played"] == 4
    assert t.loc["B", "pts"] == 4 and t.loc["D", "pts"] == 3


def test_form_and_streaks(season):
    assert form(season, "A") == "WDWD"
    assert form(season, "B") == "LLDW"
    assert streak(season, "B", "unbeaten") == 2
    assert streak(season, "D", "winless") == 4
    assert streak(season, "A", "unbeaten") == 4
    assert streak(season, "A", "wins", where="home") == 2
    assert streak(season, "C", "winless", where="home") == 2  # D in rounds 0 and 3
    assert streak(season, "C", "winless", where="away") == 1  # won at B's ground and then lost at A's


def test_h2h(season):
    hs = h2h(season, "A", "C")
    assert [(x["home"], x["home_goals"], x["away_goals"]) for x in hs] == [("C", 2, 2), ("A", 1, 0)]


def test_key_stats_pick_the_unusual(season):
    stats = key_stats(season, "D", "home")
    assert stats and all(isinstance(d, str) for d in stats)
    assert any("goals" in d for d in stats)  # D at home: 3.0 goals/match between both, far above the league


def test_generate_preview(season):
    p = generate_preview("A", "D", season, season, (0.5, 0.3, 0.2))
    assert set(p) == {"headline", "form", "h2h", "stats", "probability"}
    assert "A" in p["headline"] and "D" in p["headline"]
    assert len(p["form"]) == 2 and "50%" in p["probability"]
    assert "A are top" in p["form"][0]


def test_h2h_text(season):
    from frp.preview import _h2h_text
    t = _h2h_text(season, "A", "C")
    assert "A won 1, C 0 and there was 1 draw." in t and "C 2-2 A" in t


def test_texts_with_plurals_and_team_name(season):
    p = generate_preview("B", "D", season, season, (0.4, 0.3, 0.3))
    assert "1 win," in p["form"][0] and "1 draw and" in p["form"][0] and "2 defeats" in p["form"][0]
    assert "B are 3rd" in p["form"][0]
    assert all(d.startswith(("B", "D", "In B's", "In D's", "Both teams")) for d in p["stats"])


def test_league_average_separates_home_and_away(season):
    t = season.copy()
    t["ontarget_home"], t["ontarget_away"] = 6, 2  # home sides shoot much more than away sides
    t.loc[t.home == "D", "ontarget_home"] = 9
    stats = key_stats(t, "D", "home", maximum=6)
    sentence = next(d for d in stats if "shots on target per match at home" in d and "average" in d)
    assert "home sides' average: 6.8" in sentence  # (6·6 + 9·2) / 8 = 6.75


def test_single_meeting_and_singular_forms():
    from frp.preview import _h2h_text, generate_preview
    t = pd.DataFrame([_p(0, "Real Sociedad", "B", 1, 0), _p(1, "B", "C", 0, 0)])
    assert _h2h_text(t, "Real Sociedad", "B").startswith("They have only met once")
    p = generate_preview("Real Sociedad", "B", t, t, (0.6, 0.25, 0.15))
    assert p["headline"].startswith("Real Sociedad (1st) host B")
    assert "Real Sociedad win 60%" in p["probability"]
    assert "with 3 points from 1 match (1 goal scored and 0 conceded)" in p["form"][0]


def test_different_season_gives_no_preview_from_the_previous_one():
    from frp.preview import csv_season
    assert csv_season(date(2027, 8, 20)) == "2728" and csv_season(date(2027, 3, 1)) == "2627"
