import json
from dataclasses import replace
from datetime import date
from pathlib import Path

import httpx

from frp.sources.espn import download_range, kicktipp_result, load, to_dataframe

FIX = Path(__file__).parent / "fixtures"


def _client(responses, calls):
    def respond(req):
        day = req.url.params["dates"]
        calls.append(day)
        return httpx.Response(200, json=responses.get(day, {"events": []}))
    return httpx.Client(transport=httpx.MockTransport(respond))


def test_cache_does_not_repeat_old_days(tmp_path):
    calls = []
    c = _client({}, calls)
    download_range("Champions", date(2026, 11, 20), date(2026, 11, 22), tmp_path, c, today=date(2026, 12, 7))
    assert len(calls) == 3
    download_range("Champions", date(2026, 11, 20), date(2026, 11, 22), tmp_path, c, today=date(2026, 12, 7))
    assert len(calls) == 3  # more than 7 days old: already cached
    download_range("Champions", date(2026, 12, 5), date(2026, 12, 6), tmp_path, c, today=date(2026, 12, 7))
    download_range("Champions", date(2026, 12, 5), date(2026, 12, 6), tmp_path, c, today=date(2026, 12, 7))
    assert len(calls) == 7  # recent: refreshed


def test_refresh_keeps_previous_odds(tmp_path):
    before = json.loads((FIX / "espn_ucl_league.json").read_text())
    after = json.loads(json.dumps(before))
    for e in after["events"]:
        e["competitions"][0].pop("odds", None)
        e["competitions"][0]["status"]["type"]["name"] = "STATUS_FULL_TIME"
    download_range("Champions", date(2026, 12, 9), date(2026, 12, 9), tmp_path, _client({"20261209": before}, []),
                   today=date(2026, 12, 8))
    download_range("Champions", date(2026, 12, 9), date(2026, 12, 9), tmp_path, _client({"20261209": after}, []),
                   today=date(2026, 12, 10))
    ps = load(tmp_path / "Champions")
    assert ps[0].status == "FT" and ps[0].odds is not None


def test_dataframe_excludes_extra_time(tmp_path):
    for name, day in [("espn_copa_pen.json", "20260113")]:
        download_range("Copa", date(2026, 1, 13), date(2026, 1, 13), tmp_path,
                       _client({day: json.loads((FIX / name).read_text())}, []), today=date(2026, 12, 7))
    ps = load(tmp_path / "Copa")
    assert len(ps) == 2
    df = to_dataframe(ps)
    assert len(df) == 0  # both went to extra time or penalties
    assert {"competition", "neutral", "round", "leg", "odds_1"} <= set(df.columns)
    rs = {p.home: kicktipp_result(replace(p, competition="Champions")) for p in ps}
    assert rs["Real Sociedad"] == (6, 5)  # 2-2 and 4-3 on penalties
    assert rs["Cultural Leonesa"] == (3, 4)
    copa = {p.home: (kicktipp_result(p), p.goals90) for p in ps}  # the Copa is scored at 90'
    assert all(r == g for r, g in copa.values())


def _raw_event(status="STATUS_FINAL_AET", odds=None):
    det = lambda minute, team, kind="Goal", sp=True, so=False: {  # noqa: E731
        "type": {"text": kind}, "clock": {"displayValue": minute}, "team": {"id": team},
        "scoringPlay": sp, "shootout": so}
    comp = {
        "neutralSite": False, "status": {"type": {"name": status}}, "notes": [],
        "competitors": [{"homeAway": "home", "score": "3", "team": {"id": "1", "displayName": "Cultural Leonesa"}},
                        {"homeAway": "away", "score": "4", "team": {"id": "2", "displayName": "Athletic Club"}}],
        "details": [det("16'", "1"), det("26'", "2"), det("27'", "1"), det("38'", "2"), det("41'", "1", "Penalty - Scored"),
                    det("45'+3'", "2", "Own Goal"), det("56'", "2", "Red Card", sp=False), det("90'+4'", "1", "Yellow Card", sp=False),
                    det("112'", "2")],
    }
    if odds is not None:
        comp["odds"] = odds
    return {"events": [{"id": "9", "date": "2026-01-13T20:00Z", "season": {"slug": "round-of-16"}, "competitions": [comp]}]}


def test_goals_at_90_in_extra_time():
    from frp.sources.espn import _trim, parse_scoreboard
    p = parse_scoreboard(_trim(_raw_event()), "Copa")[0]
    assert (p.home_goals, p.away_goals) == (3, 4)
    assert p.goals90 == (3, 3)
    df = to_dataframe([p])
    assert len(df) == 1 and (df.home_goals[0], df.away_goals[0]) == (3, 3)


def test_trim_tolerates_incomplete_odds():
    from frp.sources.espn import _trim, parse_scoreboard
    odds = [{"moneyline": {"home": {"open": {}, "close": {"odds": "+150"}}, "away": {"close": {"odds": "+200"}},
                           "draw": {"open": {"line": "x"}}}}]
    p = parse_scoreboard(_trim(_raw_event("STATUS_FULL_TIME", odds)), "Copa")[0]
    assert p.odds is None  # the draw is missing: no odds, but nothing breaks


def test_empty_days_index_is_saved_even_on_failure(tmp_path):
    import pytest

    from frp.sources.espn import EMPTY_DAYS_INDEX
    calls = []

    def respond(req):
        calls.append(req.url.params["dates"])
        if len(calls) == 3:
            return httpx.Response(503, json={})
        return httpx.Response(200, json={"events": []})
    c = httpx.Client(transport=httpx.MockTransport(respond))
    with pytest.raises(RuntimeError):
        download_range("Champions", date(2026, 11, 1), date(2026, 11, 5), tmp_path, c, today=date(2026, 12, 7))
    empty = (tmp_path / "Champions" / EMPTY_DAYS_INDEX).read_text().split()
    assert empty == ["20261101", "20261102"]
