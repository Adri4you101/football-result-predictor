import json
from datetime import datetime, timezone
from pathlib import Path

import httpx

from frp.sources.fdorg import upcoming_matches, upcoming_odds

FIX = Path(__file__).parent / "fixtures"


def test_upcoming_filters_postponed_and_normalizes():
    seen = {}

    def respond(req: httpx.Request) -> httpx.Response:
        seen["token"] = req.headers.get("X-Auth-Token")
        seen["params"] = dict(req.url.params)
        return httpx.Response(200, json=json.loads((FIX / "fdorg_matches.json").read_text()))

    client = httpx.Client(transport=httpx.MockTransport(respond))
    matches = upcoming_matches("tok", days=10, client=client)
    assert [p.id for p in matches] == [501, 502]
    p = matches[0]
    assert (p.home, p.away, p.matchday) == ("Barcelona", "Atlético de Madrid", 16)
    assert p.start_utc == datetime(2026, 12, 12, 20, 0, tzinfo=timezone.utc)
    assert seen["token"] == "tok"
    assert "dateFrom" in seen["params"] and "dateTo" in seen["params"]


def test_upcoming_odds_sp1_only():
    c = upcoming_odds(FIX / "fixtures_mini.csv")
    assert c == {("Barcelona", "Atlético de Madrid"): (1.72, 4.1, 4.4), ("Sevilla", "Betis"): (2.4, 3.2, 3.0)}


def test_matches_from_fixtures_uk_time_to_utc():
    from frp.sources.fdorg import matches_from_fixtures
    ps = {(p.home, p.away): p for p in matches_from_fixtures(FIX / "fixtures_mini.csv")}
    assert set(ps) == {("Barcelona", "Atlético de Madrid"), ("Real Sociedad", "Real Madrid"), ("Sevilla", "Betis")}
    assert ps[("Barcelona", "Atlético de Madrid")].start_utc == datetime(2026, 12, 12, 21, 0, tzinfo=timezone.utc)
    assert ps[("Sevilla", "Betis")].start_utc == datetime(2026, 8, 15, 19, 0, tzinfo=timezone.utc)  # BST
    a, b = matches_from_fixtures(FIX / "fixtures_mini.csv"), matches_from_fixtures(FIX / "fixtures_mini.csv")
    assert [p.id for p in a] == [p.id for p in b]  # stable id


def test_upcoming_goal_odds():
    from frp.sources.fdorg import upcoming_goal_odds
    assert upcoming_goal_odds(FIX / "fixtures_mini.csv") == {("Barcelona", "Atlético de Madrid"): (1.70, 2.15)}


def test_upcoming_odds_drops_impossible_odds():
    c = upcoming_odds(FIX / "fixtures_mini.csv")
    assert ("Getafe", "Elche") not in c  # odds of 1.0 = impossible (no margin): ignored, as on the website


def test_matches_from_fixtures_skips_rows_without_time(capsys):
    from frp.sources.fdorg import matches_from_fixtures
    ps = matches_from_fixtures(FIX / "fixtures_mini.csv")
    assert ("Getafe", "Elche") not in {(p.home, p.away) for p in ps}
    assert "Getafe" in capsys.readouterr().out
