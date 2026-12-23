from datetime import date, datetime, timezone

from frp.sources.bsd import pair, similarity

T = datetime(2026, 12, 9, 20, 0, tzinfo=timezone.utc)


def _ev(id_, home, away, when=T):
    return {"id": id_, "home_team": home, "away_team": away, "event_date": when.isoformat()}


def test_similarity_of_bsd_names():
    assert similarity("FC Bayern München", "Bayern Munich") > 0.6
    assert similarity("LOSC Lille", "Lille") > 0.6
    assert similarity("Real Racing Club", "Racing de Santander") > 0.6  # through the Spanish alias
    from frp.sources.bsd import SIMILARITY_THRESHOLD
    assert similarity("SSC Napoli", "Internazionale") < SIMILARITY_THRESHOLD


def test_pair_by_time_and_name():
    events = [_ev(1, "SSC Napoli", "Club Brugge KV"), _ev(2, "FC Bayern München", "SK Slavia Praha"),
              _ev(3, "Inter", "Liverpool FC"), _ev(4, "LOSC Lille", "Club Brugge KV", T.replace(day=16))]
    matches = [("Bayern Munich", "Slavia Prague", T), ("Napoli", "Club Brugge", T),
               ("Lille", "Club Brugge", T), ("Internazionale", "Liverpool", T)]
    r = pair(matches, events)
    assert r[("Bayern Munich", "Slavia Prague")]["id"] == 2
    assert r[("Napoli", "Club Brugge")]["id"] == 1
    assert r[("Internazionale", "Liverpool")]["id"] == 3
    assert ("Lille", "Club Brugge") not in r  # another day: paired with nothing


class _Fake:
    def __init__(self):
        self.requested = []

    def events(self, competition, start, end, status=None):
        return [_ev(7, "FC Barcelona", "Manchester City")]

    def lineup(self, event_id, cache=None):
        self.requested.append(("lineup", event_id))
        return {"event_id": event_id, "lineup_status": "predicted",
                "lineups": {"home": {"team_id": 1, "formation": "4-3-3", "players": [{"id": 1, "name": "X", "position": "G"}]},
                            "away": {"team_id": 2, "formation": "4-2-3-1", "players": [{"id": 2, "name": "Y", "position": "G"}]}},
                "unavailable_players": {"home": [], "away": []}}

    def odds(self, event_id):
        self.requested.append(("odds", event_id))
        o = {"home_win": 2.1, "draw": 3.6, "away_win": 3.3, "over_25_goals": 1.6, "under_25_goals": 2.3}
        return o if event_id != 99 else {**o, "btts_yes": 1.8, "btts_no": 1.9}


def test_bsd_context():
    from frp.sources.bsd import bsd_context
    fake = _Fake()
    ctx = bsd_context(fake, "Champions", [("Barcelona", "Manchester City", T), ("Arsenal", "Real Madrid", T)], regs=[])
    c = ctx[("Barcelona", "Manchester City")]
    assert c["odds"] == (2.1, 3.6, 3.3) and c["goal_odds"] == (1.6, 2.3)
    assert c["lineup"]["status"] == "predicted" and c["lineup"]["home"]["formation"] == "4-3-3"
    assert ("Arsenal", "Real Madrid") not in ctx


def test_bsd_context_one_failure_does_not_take_down_the_rest():
    from frp.sources.bsd import bsd_context

    class Half(_Fake):
        def events(self, competition, start, end, status=None):
            return [_ev(7, "FC Barcelona", "Manchester City"), _ev(8, "Arsenal", "Real Madrid")]

        def odds(self, event_id):
            if event_id == 7:
                raise RuntimeError("BSD events/7/odds/: HTTP 429")
            return super().odds(event_id)
    ctx = bsd_context(Half(), "Champions", [("Barcelona", "Manchester City", T), ("Arsenal", "Real Madrid", T)], regs=[])
    assert ctx[("Barcelona", "Manchester City")]["odds"] is None
    assert ctx[("Barcelona", "Manchester City")]["lineup"]["status"] == "predicted"
    assert ctx[("Arsenal", "Real Madrid")]["odds"] == (2.1, 3.6, 3.3)


def test_key_is_never_sent_outside_bsd():
    import httpx
    import pytest

    from frp.sources.bsd import BsdClient
    seen = []

    def respond(req):
        seen.append((req.url.host, req.headers.get("Authorization")))
        return httpx.Response(200, json={"results": [], "next": "https://other.example.com/api/v2/events/?page=2"})
    c = BsdClient("secret", client=httpx.Client(transport=httpx.MockTransport(respond)))
    with pytest.raises(RuntimeError, match="pagination outside BSD"):
        c.events("LaLiga", date(2026, 12, 1), date(2026, 12, 2))
    assert all(host == "sports.bzzoiro.com" for host, _ in seen)


def test_update_bsd_fills_the_season_the_first_time(tmp_path, monkeypatch):
    import frp.cli as cli
    monkeypatch.setattr(cli, "BSD", tmp_path)
    starts = []

    class F(_Fake):
        def events(self, competition, start, end, status=None):
            starts.append(start)
            return []
    cli._update_bsd(F(), date(2026, 12, 8))
    assert starts[0] == date(2026, 7, 1)
    starts.clear()
    cli._update_bsd(F(), date(2026, 12, 8))
    assert starts[0] == date(2026, 11, 24)


def test_match_xg_is_trimmed_and_cached(tmp_path):
    import httpx

    from frp.sources.bsd import BsdClient
    calls = []

    def respond(req):
        calls.append(req.url.path)
        return httpx.Response(200, json={"event_id": 5, "xg_estimated": False, "shotmap": [{"x": 1}], "stats": {
            "home": {"xg": 1.8, "total_shots": 15, "shots_on_target": 6, "passes": 500},
            "away": {"xg": 0.6, "total_shots": 7, "shots_on_target": 2}}})
    c = BsdClient("k", client=httpx.Client(transport=httpx.MockTransport(respond)))
    s = c.match_xg(5, cache=tmp_path)
    assert s == {"xg": [1.8, 0.6], "estimated": False, "shots": [15, 7], "on_target": [6, 2]}
    assert c.match_xg(5, cache=tmp_path) == s and calls == ["/api/v2/events/5/stats/"]  # second time from cache


def test_xg_actual_or_estimated():
    from frp.sources.bsd import _normalise_xg
    s = _normalise_xg({"xg": [{"actual": 1.7, "estimated": 1.5}, {"actual": 0.4, "estimated": 0.6}], "estimated": None})
    assert s["xg"] == [1.7, 0.4] and s["estimated"] is False
    s = _normalise_xg({"xg": [{"actual": None, "estimated": 1.5}, {"actual": None, "estimated": 0.6}]})
    assert s["xg"] == [1.5, 0.6] and s["estimated"] is True
    assert _normalise_xg({"xg": [None, None], "estimated": None})["xg"] == [None, None]


def test_event_odds_add_both_teams_to_score_when_present():
    from frp.sources.bsd import _event_odds
    assert _event_odds(_Fake(), 1)[1] == (1.6, 2.3)
    assert _event_odds(_Fake(), 99)[1] == (1.6, 2.3, 1.8, 1.9)
