from datetime import date, datetime, timezone

from frp.europe_week import annotate, european_matches, update


def _event(eid, day, home, away, hs=None, as_=None):
    done = hs is not None
    return {"id": eid, "date": f"{day}T20:00Z", "season": {"slug": "league-phase"},
            "competitions": [{"status": {"type": {"name": "STATUS_FULL_TIME" if done else "STATUS_SCHEDULED"}},
                              "competitors": [
                                  {"homeAway": "home", "team": {"displayName": home}, "score": str(hs) if done else "0"},
                                  {"homeAway": "away", "team": {"displayName": away}, "score": str(as_) if done else "0"}]}]}


BOARD = {("uefa.champions", date(2026, 12, 9)): [_event("1", "2026-12-09", "Arsenal", "Real Betis", 2, 1)],
         ("uefa.europa.conf", date(2026, 12, 11)): [_event("2", "2026-12-11", "Celta Vigo", "Lech Poznan")],
         ("uefa.europa", date(2026, 12, 1)): [_event("3", "2026-12-01", "Sevilla", "Roma", 0, 0)]}


def fetch(league, day):
    return {"events": BOARD.get((league, day), [])}


def _site():
    return {"matches": [{"home": "Real Betis", "away": "Celta", "start_utc": "2026-12-13T15:00:00Z"},
                        {"home": "Sevilla", "away": "Getafe", "start_utc": "2026-12-13T17:00:00Z"}]}


def test_annotate_marks_european_matches_of_the_week():
    euro = european_matches(date(2026, 11, 30), date(2026, 12, 13), fetch)
    d = annotate(_site(), euro)
    betis = d["matches"][0]["europe"]
    assert betis["home"] == {"competition": "Champions League", "start_utc": "2026-12-09T20:00:00Z",
                             "opponent": "Arsenal", "venue": "away", "days_before": 4, "score": "1-2", "result": "L"}
    celta = betis["away"]  # ESPN's "Celta Vigo" and "Real Betis" are the canonical "Celta" and "Betis"
    assert celta["competition"] == "Conference League" and celta["score"] is None and celta["venue"] == "home"
    assert d["matches"][1]["europe"] == {"home": None, "away": None}  # Sevilla's match was 12 days before


def test_update_writes_the_files(tmp_path):
    import json
    f = tmp_path / "laliga.json"
    f.write_text(json.dumps(_site()))
    n = update([f, tmp_path / "missing.json"], now=datetime(2026, 12, 12, 6, tzinfo=timezone.utc), fetch=fetch)
    assert n == 1
    assert json.loads(f.read_text())["matches"][0]["europe"]["home"]["opponent"] == "Arsenal"
