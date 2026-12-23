from datetime import datetime, timedelta, timezone

from frp.lineups import missing, records, usual_xi

T0 = datetime(2026, 9, 1, 20, tzinfo=timezone.utc)
SQUAD = [(1, "Keeper", "G"), (2, "Centre-back A", "D"), (3, "Centre-back B", "D"), (4, "Full-back", "D"),
         (5, "Full-back 2", "D"), (6, "Midfielder A", "M"), (7, "Midfielder B", "M"), (8, "Midfielder C", "M"),
         (9, "Winger", "F"), (10, "Striker", "F"), (11, "Playmaker", "M"), (12, "Substitute", "F")]


def _lineup(ev_id, home_xi, team=100, rival=200):
    players = lambda ids: [{"id": i, "name": n, "position": p} for i, n, p in SQUAD if i in ids]  # noqa: E731
    return {"event_id": ev_id, "lineup_status": "confirmed", "lineups": {
        "home": {"team_id": team, "team_name": "Home", "players": players(home_xi)},
        "away": {"team_id": rival, "team_name": "Rival", "players": players(set(range(1, 12)))}},
        "unavailable_players": {"home": [], "away": []}}


def _data(n=6):
    events, lineups = [], {}
    for k in range(n):
        xi = set(range(1, 12)) if k % 3 else (set(range(1, 11)) | {12})  # number 11 rests 1 match in 3
        events.append({"id": k, "event_date": (T0 + timedelta(days=7 * k)).isoformat(), "home_team_id": 100,
                       "away_team_id": 200})
        lineups[k] = _lineup(k, xi)
    return events, lineups


def test_usual_xi_threshold():
    regs = records(*_data())
    usual = usual_xi(regs, 100, before=T0 + timedelta(days=100))
    assert set(usual) == set(range(1, 12))  # 11 plays 4 of 6 (67% ≥ 60%); 12, 2 of 6, doesn't
    assert usual[1]["position"] == "G" and abs(usual[11]["frac"] - 4 / 6) < 1e-9


def test_usual_xi_only_earlier_matches():
    regs = records(*_data())
    assert usual_xi(regs, 100, before=T0) == {}  # no previous matches


def test_missing_by_line():
    regs = records(*_data())
    usual = usual_xi(regs, 100, before=T0 + timedelta(days=100))
    a = missing(usual, xi={1, 2, 3, 4, 6, 7, 8, 11, 12})  # full-back 2 (D), the winger and the striker (F) are out
    assert a["defence"] == ["Full-back 2"] and sorted(a["attack"]) == ["Striker", "Winger"]


def test_lineup_summary_for_the_website():
    from frp.lineups import lineup_summary
    regs = records(*_data())
    a = _lineup(99, {1, 2, 3, 4, 6, 7, 8, 11, 12}, team=100, rival=200)
    a["lineup_status"] = "predicted"
    a["lineups"]["home"]["formation"] = "4-3-3"
    a["unavailable_players"] = {"home": [{"name": "Winger", "short_name": "Winger", "status": "injured",
                                          "reason": "Muscle Injury"}], "away": []}
    r = lineup_summary(a, regs, before=T0 + timedelta(days=100))
    assert r["status"] == "predicted"
    home = r["home"]
    assert home["formation"] == "4-3-3" and len(home["starters"]) == 9
    assert sorted(home["missing"]["attack"]) == ["Striker", "Winger"] and home["missing"]["defence"] == ["Full-back 2"]
    assert home["absences"] == [{"name": "Winger", "reason": "injury (Muscle Injury)",
                                 "reason_es": "lesión muscular"}]
    assert r["away"]["missing"] == {"attack": [], "defence": []}  # no rival history: nothing to compare


def test_absence_on_national_team_duty():
    from frp.lineups import _absence
    assert _absence({"name": "X", "status": "injured", "reason": "national_team"})["reason"] == "with national team"


def test_usual_xi_needs_5_matches_and_at_most_11():
    regs = records(*_data(4))
    assert usual_xi(regs, 100, before=T0 + timedelta(days=100)) == {}  # only 4 previous matches
    regs = records(*_data(6))
    for r in regs:  # force 13 "usual" players: all always starting
        r["starters"].update({50: ("Extra 1", "M"), 51: ("Extra 2", "D")})
    assert len(usual_xi(regs, 100, before=T0 + timedelta(days=100))) == 11


def test_confirmed_starter_is_not_listed_as_absent():
    from frp.lineups import lineup_summary
    a = _lineup(99, set(range(1, 12)))
    a["unavailable_players"] = {"home": [{"id": 9, "name": "Winger", "status": "injured", "reason": "Muscle Injury"},
                                         {"id": 12, "name": "Substitute", "status": "injured"}], "away": []}
    r = lineup_summary(a, [], before=T0)
    assert [b["name"] for b in r["home"]["absences"]] == ["Substitute"]  # the winger starts: stale absence dropped
    a["lineup_status"] = "predicted"  # only a prediction: BSD's absence is kept
    assert len(lineup_summary(a, [], before=T0)["home"]["absences"]) == 2


def test_same_short_name_shows_full_name():
    from frp.lineups import lineup_summary
    a = _lineup(99, set(range(1, 12)))
    players = a["lineups"]["home"]["players"]
    players[6].update(name="Rubén García", short_name="R. García")
    players[7].update(name="Raúl García", short_name="R. García")
    players[8].update(short_name="W.")
    starters = lineup_summary(a, [], before=T0)["home"]["starters"]
    assert "Rubén García" in starters and "Raúl García" in starters and "W." in starters
    assert len(set(starters)) == 11
    regs = records([{"id": 99, "event_date": T0.isoformat()}], {99: a})
    assert {n for n, _ in regs[0]["starters"].values()} >= {"Rubén García", "Raúl García"}


def test_shirt_numbers_when_bsd_sends_them():
    from frp.lineups import lineup_summary
    a = _lineup(99, set(range(1, 12)))
    for k, j in enumerate(a["lineups"]["home"]["players"]):
        j["jersey_number"] = k + 1
    r = lineup_summary(a, [], before=T0)
    assert r["home"]["numbers"] == list(range(1, 12)) and r["away"]["numbers"] == [None] * 11
