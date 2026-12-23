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
    assert set(p) == {"headline", "form", "h2h", "stats", "probability", "es"}
    assert set(p["es"]) == set(p) - {"es"}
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


# --------------------------------------------------------------------------- phase X v2: Champions and Copa
def _cup_df():
    import datetime as dt
    import pandas as pd
    rows = []
    d0 = dt.date(2026, 9, 1)
    for k in range(6):  # domestic leagues
        rows.append((d0 + dt.timedelta(days=7 * k), "Arsenal", f"E{k}", 2, 0, "E0", None))
        rows.append((d0 + dt.timedelta(days=7 * k), "Real Madrid", f"S{k}", 1, 1, "LaLiga", None))
        rows.append((d0 + dt.timedelta(days=7 * k), "Sporting Gijón", f"G{k}", 0, 1, "SP2", None))
    rows.append((dt.date(2026, 10, 1), "Arsenal", "Real Madrid", 3, 1, "Champions", "league-phase"))
    rows.append((dt.date(2026, 10, 1), "Lens", "Bodø/Glimt", 1, 1, "Champions", "league-phase"))
    return pd.DataFrame(rows, columns=["date", "home", "away", "home_goals", "away_goals", "competition", "round"])


def test_cup_preview_champions_league_phase():
    import datetime as dt
    from frp.preview import cup_preview
    m = {"home": "Real Madrid", "away": "Arsenal", "prob": {"1": 0.45, "X": 0.25, "2": 0.30},
         "knockout": {"type": "league"}, "scored_after": "penalties"}
    v = cup_preview(m, "Champions", _cup_df(), dt.date(2026, 12, 9))
    assert v["headline"].startswith("Real Madrid (4th in the league phase) host Arsenal (1st)")
    assert "in LaLiga" in v["form"][0] and "in the Premier League" in v["form"][1]
    assert "Arsenal 3-1 Real Madrid" in v["h2h"]
    assert len(v["stats"]) == 2 and "draw 25%" in v["probability"]


def test_cup_preview_copa_levels_second_leg_and_knockout_probability():
    import datetime as dt
    from frp.preview import cup_preview
    m = {"home": "Sporting Gijón", "away": "Real Madrid", "prob": {"1": 0.1, "X": 0.2, "2": 0.7},
         "knockout": {"type": "single"}, "scored_after": "90"}
    v = cup_preview(m, "Copa", _cup_df(), dt.date(2026, 12, 9))
    assert "Sporting Gijón (Segunda División), Real Madrid (LaLiga)" in v["headline"]
    assert "Real Madrid start as favourites" in v["headline"] and v["probability"].endswith("(at 90').")
    m = {"home": "Real Madrid", "away": "Arsenal", "prob": {"1": 0.55, "X": 0.0, "2": 0.45},
         "knockout": {"type": "second_leg", "first_leg": "2-1"}, "scored_after": "penalties"}
    v = cup_preview(m, "Champions", _cup_df(), dt.date(2026, 12, 9))
    assert v["headline"].startswith("Second leg: Real Madrid host Arsenal after a Arsenal 2-1 Real Madrid first leg")
    assert "extra time and penalties included" in v["probability"] and "draw" not in v["probability"]


def test_cup_preview_team_without_league_data():
    import datetime as dt
    from frp.preview import cup_preview
    m = {"home": "Lens", "away": "Arsenal", "prob": {"1": 0.3, "X": 0.3, "2": 0.4}, "knockout": None}
    v = cup_preview(m, "Champions", _cup_df(), dt.date(2026, 12, 9))
    assert v["form"][0].startswith("Lens: in their last match")


def test_team_news():
    from frp.preview import team_news
    side = lambda absences, missing: {"absences": absences, "missing": missing}  # noqa: E731
    m = {"home": "Barcelona", "away": "Real Sociedad", "lineup": {
        "status": "confirmed",
        "home": side([{"name": "Pedri", "reason": "injury (Muscle Injury)"},
                      {"name": "Gavi", "reason": "red card suspension"}],
                     {"attack": ["Pedri", "L. Yamal"], "defence": []}),
        "away": side([], {"attack": [], "defence": []})}}
    assert team_news(m) == ["Barcelona: out: Pedri (muscle injury), Gavi (suspended); "
                            "usual starters not in the XI: L. Yamal."]
    m["lineup"]["status"] = "no data"
    assert team_news(m) == []


def test_standings_head_to_head_tie_break():
    import datetime as dt
    import pandas as pd
    from frp.preview import standings
    d = dt.date(2026, 9, 1)
    cols = ["date", "home", "away", "home_goals", "away_goals"]
    # A and B on 6 points; B better overall goal difference (+4 vs +2) but A won the head-to-head (2-0, 0-1)
    both = pd.DataFrame([(d, "A", "B", 2, 0), (d, "B", "A", 1, 0), (d, "B", "C", 5, 0), (d, "A", "C", 1, 0)],
                        columns=cols)
    assert list(standings(both)["team"]) == ["A", "B", "C"]
    # only one leg played: goal difference decides (A 4 pts +2, B 4 pts +3)
    one = pd.DataFrame([(d, "A", "B", 2, 0), (d, "B", "C", 5, 0), (d, "C", "B", 0, 0), (d, "A", "C", 0, 0)],
                       columns=cols)
    assert list(standings(one)["team"][:2]) == ["B", "A"]


def test_streaks_do_not_contradict_each_other():
    import datetime as dt
    import pandas as pd
    from frp.preview import _form_text, standings
    d = dt.date(2026, 9, 1)
    # X: drawn 4 away (unbeaten away), lost 4 at home → winless overall: only the first tone is kept
    rows = [(d + dt.timedelta(days=k), "X", f"H{k}", 0, 1) if k % 2 else (d + dt.timedelta(days=k), f"A{k}", "X", 1, 1)
            for k in range(8)]
    df = pd.DataFrame(rows, columns=["date", "home", "away", "home_goals", "away_goals"])
    text = _form_text(df, "X", "away", standings(df))
    assert "without a win" in text and "unbeaten" not in text


# ------------------------------------------------------------------------------------------- Spanish
def test_every_text_exists_in_both_languages_with_the_same_values():
    from string import Formatter
    from frp.preview import _TEXT, _UNITS, LEAGUE_NAMES, LEAGUE_NAMES_ES
    holes = lambda s: {name for _, name, _, _ in Formatter().parse(s) if name}  # noqa: E731
    assert _TEXT["es"].keys() == _TEXT["en"].keys() and _UNITS["es"].keys() == _UNITS["en"].keys()
    assert LEAGUE_NAMES.keys() == LEAGUE_NAMES_ES.keys()
    for key, text in _TEXT["en"].items():
        assert holes(text) == holes(_TEXT["es"][key]), key


def test_spanish_league_preview(season):
    es = generate_preview("B", "D", season, season, (0.4, 0.3, 0.3))["es"]
    assert es["headline"] == "B (3.º) recibe a D (4.º); un partido muy igualado."
    assert "suma 1 victoria, 1 empate y 2 derrotas (DDEV)" in es["form"][0]
    assert es["probability"] == "Gana B 40%, empate 30%, gana D 30%."
    assert "Lleva 4 partidos sin ganar." in es["form"][1]


def test_spanish_picks_the_same_stats_with_a_decimal_comma(season):
    en, es = key_stats(season, "D", "home", maximum=9), key_stats(season, "D", "home", maximum=9, lang="es")
    assert len(en) == len(es)
    assert any("average 3.5 goals" in s for s in en) and any("promedian 3,5 goles" in s for s in es)


def test_spanish_cup_preview():
    import datetime as dt
    from frp.preview import cup_preview
    m = {"home": "Sporting Gijón", "away": "Real Madrid", "prob": {"1": 0.1, "X": 0.2, "2": 0.7},
         "knockout": {"type": "single"}, "scored_after": "90"}
    es = cup_preview(m, "Copa", _cup_df(), dt.date(2026, 12, 9))["es"]
    assert es["headline"] == ("Sporting Gijón recibe a Real Madrid en la Copa del Rey: Sporting Gijón (Segunda División), "
                              "Real Madrid (LaLiga); Real Madrid parte como favorito.")
    assert es["probability"].endswith("(a los 90').") and "en Segunda División" in es["form"][0]


def test_add_news_in_both_languages_with_and_without_a_preview():
    from frp.preview import add_news
    side = {"absences": [{"name": "Pedri", "reason": "injury (Muscle Injury)"}], "missing": {"attack": ["Gavi"], "defence": []}}
    m = {"home": "Barcelona", "away": "Getafe", "lineup": {"status": "predicted", "home": side, "away": None}}
    add_news(m)
    assert m["preview"]["headline"] == m["preview"]["es"]["headline"] == "Barcelona – Getafe"
    assert m["preview"]["es"]["news"] == ["Barcelona: bajas: Pedri (lesión muscular); "
                                          "titulares habituales fuera del once previsto: Gavi."]
    assert "muscle injury" in m["preview"]["news"][0]
    m = {"home": "A", "away": "B", "lineup": {"status": "no data"}}
    add_news(m)
    assert "preview" not in m


def test_reason_text():
    from frp.reasons import reason_text
    assert reason_text("injury (Knee Injury)") == "knee injury"
    assert reason_text("injury (Knee Injury)", "es") == "lesión de rodilla"
    assert reason_text("suspension (yellow_card_accumulation_suspension)", "es") == "sancionado"
    assert reason_text("red card suspension", "es") == "sancionado"
    assert reason_text("doubtful (Knee Injury)", "es") == "duda (lesión de rodilla)"
    assert reason_text("injury (Something New)", "es") == "something new"  # unknown: English, better than nothing
