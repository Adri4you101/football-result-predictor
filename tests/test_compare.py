from datetime import date, datetime, timezone

from frp.compare import build_rows, read_mine, report, score, tally

NOW = datetime(2026, 12, 21, 8, tzinfo=timezone.utc)


def _log_row(comp, id_, start, home, away, pick, trial=""):
    return {"competition": comp, "id": id_, "start_utc": start, "round": "", "home": home, "away": away,
            "pick": pick, "trial_pick": trial, "p1": "", "px": "", "p2": ""}


LOG = {(r["competition"], r["id"]): r for r in [
    _log_row("LaLiga", "1", "2026-12-19T20:00:00Z", "Barcelona", "Real Sociedad", "3-1", "3-0"),
    _log_row("LaLiga", "2", "2026-12-20T20:00:00Z", "Deportivo de La Coruña", "Real Madrid", "1-2"),
    _log_row("Copa", "9", "2026-12-17T20:00:00Z", "Real Ávila", "Real Madrid", "0-3"),
    _log_row("LaLiga", "3", "2026-12-27T20:00:00Z", "Betis", "Sevilla", "2-1"),  # not played yet
]}
RESULTS = {("LaLiga", "1"): (3, 0), ("LaLiga", "2"): (1, 1), ("Copa", "9"): (0, 4)}


def test_score_accepts_dash_and_colon():
    assert score("2-1") == (2, 1) and score(" 0:3 ") == (0, 3) and score("x") is None


def test_rows_match_names_leniently_and_by_date():
    mine = [{"competition": "LaLiga", "home": "barcelona", "away": "Real Sociedad", "prediction": "3-0"},
            {"competition": "laliga", "home": "Deportivo de La Coruna", "away": "Real Madrid", "prediction": "1-1",
             "date": "2026-12-20"},
            {"competition": "Copa", "home": "Real Ávila", "away": "Real Madrid", "prediction": "0-2",
             "date": "2026-11-01"},  # wrong date: not matched
            {"competition": "LaLiga", "home": "Betis", "away": "Sevilla", "prediction": "1-0"}]  # not played
    rows, unmatched = build_rows(LOG, RESULTS, mine, NOW)
    assert unmatched == 2 and len(rows) == 3
    t = tally(rows)
    assert (t.matches, t.you, t.model, t.you_exact, t.model_exact) == (2, 12, 2, 2, 0)  # 6+6 vs 2 (3-1)+0
    assert (t.trial_matches, t.trial, t.trial_model) == (1, 6, 2)


def test_report_has_week_competitions_and_only_aggregates():
    mine = [{"competition": "LaLiga", "home": "Barcelona", "away": "Real Sociedad", "prediction": "2-0"},
            {"competition": "Copa", "home": "Real Ávila", "away": "Real Madrid", "prediction": "0-4"}]
    rows, unmatched = build_rows(LOG, RESULTS, mine, NOW)
    text = report(rows, unmatched, week=date(2026, 12, 14))
    assert "Week 14 Dec: you 8 · model 4 (+4 for you)" in text
    assert "LaLiga: you 2 · model 2" in text and "Copa: you 6 · model 2" in text
    assert "Finished matches without your pick: 1" in text
    assert "Barcelona" not in text and "2-0" not in text  # no picks or teams, only totals


def test_report_without_logged_picks():
    assert "no logged picks" in report([], 0)


def test_read_mine_missing_file_and_bom(tmp_path):
    assert read_mine(tmp_path / "nope.csv") == []
    f = tmp_path / "m.csv"
    f.write_text("\ufeffcompetition,home,away,prediction\nLaLiga,Betis,Sevilla,2-1\n,,,\n", encoding="utf-8")
    assert read_mine(f) == [{"competition": "LaLiga", "home": "Betis", "away": "Sevilla", "prediction": "2-1"}]
