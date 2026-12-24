from datetime import date, datetime, timezone

from frp import results
from frp.sources.espn import EspnMatch

XG = lambda h, a: {"xg": [h, a]}  # noqa: E731
ON_TARGET = lambda h, a: {"on_target": [h, a]}  # noqa: E731


def test_verdict_rules():
    v = results.verdict
    assert v((2, 1), (1, 0), XG(0.2, 3.0)) == "hit"  # points count first, whatever the stats
    assert v((2, 1), (2, 1), None) == "exact"
    assert v((2, 1), (0, 1), XG(2.4, 0.3)) == "unlucky"
    assert v((2, 1), (0, 1), XG(0.4, 1.9)) == "wrong"
    assert v((2, 1), (0, 1), XG(1.1, 1.0)) == "tight"
    assert v((2, 1), (0, 1), None) == "miss"
    assert v((2, 1), (0, 1), {"shots": [10, 3]}) == "miss"  # neither xG nor shots on target
    # shots on target when there is no xG: margin 3
    assert v((2, 1), (0, 1), ON_TARGET(7, 2)) == "unlucky"
    assert v((2, 1), (0, 1), ON_TARGET(4, 2)) == "tight"
    assert v((0, 1), (2, 0), ON_TARGET(8, 1)) == "wrong"
    # a drawn pick: even stats → unlucky; stats on the winner's side → wrong
    assert v((1, 1), (1, 0), XG(1.2, 1.0)) == "unlucky"
    assert v((1, 1), (2, 0), XG(2.5, 0.6)) == "wrong"
    assert v((1, 1), (0, 1), XG(1.8, 1.0)) == "tight"


CSV = ("Div,Date,Time,HomeTeam,AwayTeam,FTHG,FTAG,HxG,AxG,HS,AS,HST,AST,HC,AC\n"
       "SP1,20/12/2026,21:00,Ath Madrid,Sevilla,2,0,1.85,0.42,15,6,7,2,8,3\n"
       "SP1,21/12/2026,18:30,Betis,Celta,1,1,,,9,11,3,4,5,6\n"
       "SP1,02/01/2027,14:00,Vallecano,Ath Madrid,,,,,,,,,,\n")


def test_couk_results_reads_stats(tmp_path):
    path = tmp_path / "SP1_2627.csv"
    path.write_bytes(b"\xef\xbb\xbf" + CSV.encode("latin-1"))
    got = results.couk_results([path])
    assert set(got) == {("Atlético de Madrid", "Sevilla"), ("Betis", "Celta")}  # unplayed rows skipped
    m = got[("Atlético de Madrid", "Sevilla")][0]
    assert m["date"] == date(2026, 12, 20) and m["score"] == (2, 0)
    assert m["stats"] == {"xg": [1.85, 0.42], "shots": [15, 6], "on_target": [7, 2], "corners": [8, 3]}
    assert "xg" not in got[("Betis", "Celta")][0]["stats"]  # missing xG: no key


def _summary(home_first=False):
    teams = [{"homeAway": "away", "statistics": [{"name": "totalShots", "displayValue": "7"},
                                                 {"name": "shotsOnTarget", "displayValue": "5"},
                                                 {"name": "wonCorners", "displayValue": "1"},
                                                 {"name": "possessionPct", "displayValue": "28.6"}]},
             {"homeAway": "home", "statistics": [{"name": "totalShots", "displayValue": "23"},
                                                 {"name": "shotsOnTarget", "displayValue": "9"},
                                                 {"name": "wonCorners", "displayValue": "13"},
                                                 {"name": "possessionPct", "displayValue": "71.4"}]}]
    return {"boxscore": {"teams": teams[::-1] if home_first else teams}}


def test_espn_stats_orders_home_away_and_caches():
    calls, cache = [], {}

    def fetch(url):
        calls.append(url)
        return _summary()
    s = results.espn_stats("401915284", "Champions", cache, fetch)
    assert s == {"shots": [23, 7], "on_target": [9, 5], "corners": [13, 1], "possession": [71.4, 28.6]}
    assert "uefa.champions/summary?event=401915284" in calls[0]
    assert results.espn_stats("401915284", "Champions", cache, fetch) == s and len(calls) == 1


def test_espn_stats_without_boxscore_is_none_and_not_cached():
    cache = {}
    assert results.espn_stats("1", "Copa", cache, lambda url: {"boxscore": {"teams": []}}) is None
    assert cache == {}

    def down(url):
        raise RuntimeError("ESPN down")
    assert results.espn_stats("1", "Copa", cache, down) is None


def _row(comp, id_, start, rnd, home, away, pick):
    return {"competition": comp, "id": id_, "start_utc": start, "round": rnd, "home": home, "away": away,
            "pick": pick, "trial_pick": "", "p1": "0.5000", "px": "0.2500", "p2": "0.2500"}


def _espn(id_, status, hg, ag, goals90=None):
    return EspnMatch(id=id_, competition="Copa", start_utc=datetime(2026, 12, 16, 20, tzinfo=timezone.utc),
                     home="Cádiz", away="Sporting Gijón", round="round-of-32", leg=None, neutral=False, status=status,
                     home_goals=hg, away_goals=ag, home_penalties=None, away_penalties=None, odds=None, goals90=goals90)


def test_build_joins_and_totals():
    log = [_row("LaLiga", "1", "2026-12-20T20:00:00Z", "17", "Atlético de Madrid", "Sevilla", "2-0"),
           _row("LaLiga", "2", "2026-12-21T17:30:00Z", "17", "Betis", "Celta", "2-1"),
           _row("LaLiga", "3", "2027-01-02T13:00:00Z", "18", "Rayo Vallecano", "Atlético de Madrid", "0-1"),
           _row("Copa", "c1", "2026-12-16T20:00:00Z", "round-of-32", "Cádiz", "Sporting Gijón", "1-0")]
    couk = {("Atlético de Madrid", "Sevilla"): [{"date": date(2026, 12, 20), "score": (2, 0),
                                                  "stats": {"xg": [1.85, 0.42]}}],
            ("Betis", "Celta"): [{"date": date(2026, 12, 21), "score": (1, 1), "stats": {"on_target": [3, 4]}}]}
    espn = {"c1": _espn("c1", "AET", 2, 1, goals90=(1, 1))}
    out = results.build(log, couk, espn, lambda event_id, comp: {"shots": [12, 9]})
    keys = [r["key"] for r in out["rounds"]]
    assert keys == ["LaLiga · 17", "Copa · 2026-12-14"]  # newest first; the unplayed match is left out
    laliga = out["rounds"][0]
    assert [(m["id"], m["result"], m["points"], m["verdict"]) for m in laliga["matches"]] == [
        ("1", "2-0", 6, "exact"), ("2", "1-1", 0, "tight")]
    assert laliga["points"] == 6 and laliga["round"] == 17
    copa = out["rounds"][1]["matches"][0]
    assert copa["result"] == "1-1" and copa["points"] == 0  # Kicktipp scores the Copa at 90'
    assert copa["stats"] == {"shots": [12, 9]} and copa["p"] == [0.5, 0.25, 0.25]
    assert {k: out["season"][k] for k in ("matches", "points", "per_match", "hits", "exact")} == {
        "matches": 3, "points": 6, "per_match": 2.0, "hits": 1, "exact": 1}


def test_a_couk_match_is_paired_only_near_its_date():
    log = [_row("LaLiga", "1", "2026-12-20T20:00:00Z", "17", "Atlético de Madrid", "Sevilla", "2-0")]
    far = {("Atlético de Madrid", "Sevilla"): [{"date": date(2026, 9, 1), "score": (0, 0), "stats": {}}]}
    assert results.build(log, far, {}, lambda *a: None)["rounds"] == []


def test_update_writes_site_json(tmp_path):
    import json
    import shutil

    from frp.picklog import write_log
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "SP1_2627.csv").write_bytes(b"\xef\xbb\xbf" + CSV.encode("latin-1"))
    espn_dir = raw / "espn"
    (espn_dir / "Champions").mkdir(parents=True)
    shutil.copy("data/raw/espn/Champions/20261209.json", espn_dir / "Champions" / "20261209.json")
    from frp.sources.espn import load
    cl = next(m for m in load(espn_dir / "Champions") if m.finished)
    log = tmp_path / "model_log.csv"
    rows = [_row("LaLiga", "1", "2026-12-20T20:00:00Z", "17", "Atlético de Madrid", "Sevilla", "2-0"),
            _row("Champions", cl.id, cl.start_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), "", cl.home, cl.away, "1-1")]
    write_log({(r["competition"], r["id"]): r for r in rows}, log)
    calls = []

    def fetch(url):
        calls.append(url)
        return _summary()
    out, cache = tmp_path / "site" / "results.json", tmp_path / "summary_stats.json"
    kw = dict(log_path=log, raw=raw, espn_dir=espn_dir, cache_path=cache, fetch=fetch, mine_path=tmp_path / "none.csv",
              pairs_path=tmp_path / "none.json")
    assert results.update(out, datetime(2026, 12, 24, tzinfo=timezone.utc), **kw) == 2
    data = json.loads(out.read_text())
    assert data["updated"] == "2026-12-24T00:00:00Z" and data["season"]["matches"] == 2
    assert json.loads(cache.read_text()) == {cl.id: {"shots": [23, 7], "on_target": [9, 5], "corners": [13, 1],
                                                     "possession": [71.4, 28.6]}}
    results.update(out, datetime(2026, 12, 24, tzinfo=timezone.utc), **kw)
    assert len(calls) == 1  # cached: ESPN is asked once per match


# ---- Adrián's picks (played matches only) ----
NOW = datetime(2026, 12, 24, 10, tzinfo=timezone.utc)
SEASON = date(2026, 7, 1)


def _cl(id_, day, home, away, hg, ag, status="FT", rnd="league-phase"):
    return EspnMatch(id=id_, competition="Champions", start_utc=datetime(2026, 9, day, 19, tzinfo=timezone.utc) if day < 31
                     else datetime(2026, 10, day - 30, 19, tzinfo=timezone.utc),
                     home=home, away=away, round=rnd, leg=None, neutral=False, status=status,
                     home_goals=hg, away_goals=ag, home_penalties=None, away_penalties=None, odds=None)


def _mine(comp, md, home, away, pick):
    return {"competition": comp, "matchday": md, "home": home, "away": away, "pick": pick}


COUK = {("Atlético de Madrid", "Sevilla"): [{"date": date(2025, 10, 5), "score": (0, 3), "stats": {}},  # last season
                                            {"date": date(2026, 12, 20), "score": (2, 0), "stats": {"xg": [1.9, 0.4]}}],
        ("Betis", "Celta"): [{"date": date(2026, 8, 16), "score": (1, 1), "stats": {}}]}


def test_read_mine(tmp_path):
    path = tmp_path / "my_predictions.csv"
    path.write_text("competition,matchday,home,away,result,prediction,points,note\n"
                    "LaLiga,1,Real Betis,Celta Vigo,1-1,2-1,0,gut feeling\nChampions,2,Bayern Munich,Slavia Prague,3-5,3-0,0,\n")
    assert results.read_mine(path) == [_mine("LaLiga", 1, "Betis", "Celta", "2-1"),
                                       _mine("Champions", 2, "Bayern Munich", "Slavia Prague", "3-0")]
    assert results.read_mine(tmp_path / "missing.csv") == []


def test_my_picks_only_for_finished_matches():
    mine = [_mine("LaLiga", 1, "Betis", "Celta", "2-1"),               # played: kept
            _mine("LaLiga", 18, "Rayo Vallecano", "Getafe", "1-0"),     # not played yet: never published
            _mine("Champions", 3, "Arsenal", "Lille", "2-0")]           # no finished ESPN match: dropped
    espn = {"9": _cl("9", 30, "Arsenal", "Lille", None, None, status="SCHEDULED")}
    out = results.build([], COUK, espn, lambda *a: None, mine=mine, now=NOW, season_start=SEASON)
    ms = [m for r in out["rounds"] for m in r["matches"]]
    assert [(m["home"], m["mine"], m["result"], m["mine_points"], m["pick"]) for m in ms] == [
        ("Betis", "2-1", "1-1", 0, None)]
    assert "note" not in str(out) and "gut" not in str(out)


def test_a_match_with_both_picks_is_one_entry_and_last_season_is_ignored():
    log = [_row("LaLiga", "1", "2026-12-20T20:00:00Z", "17", "Atlético de Madrid", "Sevilla", "2-1")]
    mine = [_mine("LaLiga", 17, "Atlético de Madrid", "Sevilla", "2-0")]
    out = results.build(log, COUK, {}, lambda *a: None, mine=mine, now=NOW, season_start=SEASON)
    (r,) = out["rounds"]
    (m,) = r["matches"]
    assert (m["mine"], m["mine_points"], m["pick"], m["points"], m["result"]) == ("2-0", 6, "2-1", 2, "2-0")
    assert (r["mine_points"], r["model_points"], r["round"]) == (6, 2, 17)
    assert out["season"]["both"] == {"matches": 1, "mine_points": 6, "model_points": 2}


def test_champions_matchday_is_the_rank_of_the_week():
    espn = {"1": _cl("1", 16, "Arsenal", "Lille", 2, 0), "2": _cl("2", 17, "Betis", "Como", 1, 1),
            "3": _cl("3", 30, "Lille", "Betis", 0, 1)}
    mine = [_mine("Champions", None, "Arsenal", "Lille", "1-0"), _mine("Champions", None, "Betis", "Como", "1-1"),
            _mine("Champions", None, "Lille", "Betis", "1-1")]
    out = results.build([], {}, espn, lambda *a: None, mine=mine, now=NOW, season_start=SEASON)
    assert [(r["key"], len(r["matches"])) for r in out["rounds"]] == [("Champions · 2", 1), ("Champions · 1", 2)]


def test_season_totals_mine_model_and_same_matches():
    log = [_row("LaLiga", "1", "2026-12-20T20:00:00Z", "17", "Atlético de Madrid", "Sevilla", "2-1")]
    mine = [_mine("LaLiga", 17, "Atlético de Madrid", "Sevilla", "1-0"), _mine("LaLiga", 1, "Betis", "Celta", "1-1")]
    s = results.build(log, COUK, {}, lambda *a: None, mine=mine, now=NOW, season_start=SEASON)["season"]
    assert s["mine"] == {"matches": 2, "points": 8, "per_match": 4.0, "hits": 2, "exact": 1}  # 1-0 vs 2-0 = 2; 1-1 = 6
    assert s["model"] == {"matches": 1, "points": 2, "per_match": 2.0, "hits": 1, "exact": 0}
    assert s["both"] == {"matches": 1, "mine_points": 2, "model_points": 2}


def test_double_points_matches_count_twice(tmp_path):
    import json
    pairs = tmp_path / "pool_pairs.json"
    pairs.write_text(json.dumps({"pairs": [], "double_points": ["Atlético de Madrid – Sevilla", "Nobody – Else"]}))
    doubles = results.read_doubles(pairs)
    assert doubles == {("Atlético de Madrid", "Sevilla"), ("Nobody", "Else")}
    assert results.read_doubles(tmp_path / "missing.json") == set()
    log = [_row("LaLiga", "1", "2026-12-20T20:00:00Z", "17", "Atlético de Madrid", "Sevilla", "2-1")]
    mine = [_mine("LaLiga", 17, "Atlético de Madrid", "Sevilla", "2-0"), _mine("LaLiga", 1, "Betis", "Celta", "1-1")]
    out = results.build(log, COUK, {}, lambda *a: None, mine=mine, now=NOW, season_start=SEASON, doubles=doubles)
    ms = {m["home"]: m for r in out["rounds"] for m in r["matches"]}
    assert (ms["Atlético de Madrid"]["mine_points"], ms["Atlético de Madrid"]["points"], ms["Atlético de Madrid"]["double"]) == (12, 4, True)
    assert (ms["Betis"]["mine_points"], ms["Betis"]["double"]) == (6, False)
    assert ms["Atlético de Madrid"]["verdict"] == "hit"  # the verdict is about the pick, not the multiplier
    assert out["season"]["mine"]["points"] == 18 and out["season"]["mine"]["exact"] == 2
