"""An ESPN failure must not stop LaLiga from being updated and published."""
import frp.cli as cli


def test_update_carries_on_if_espn_fails(monkeypatch):
    calls = []
    monkeypatch.setattr("frp.sources.couk.download_seasons", lambda **k: calls.append("couk") or [])
    monkeypatch.setattr("frp.sources.fdorg.download_fixtures", lambda *a, **k: calls.append("fixtures"))

    def fail(*a, **k):
        raise RuntimeError("ESPN uefa.champions: HTTP 503")
    monkeypatch.setattr("frp.sources.espn.download_range", fail)
    monkeypatch.setattr("frp.sources.rfef.download_rfef", lambda *a, **k: calls.append("rfef"))
    monkeypatch.setattr("frp.sources.europe.download_europe", lambda *a, **k: [])
    assert cli.cmd_update() == 1
    assert calls == ["couk", "fixtures", "rfef"]


def test_predict_laliga_even_if_espn_training_fails(monkeypatch):
    done = []
    monkeypatch.setattr(cli, "history", lambda: "hist")
    monkeypatch.setattr(cli, "_predict_laliga", lambda now, hist, cfg: done.append(hist) or 10)
    monkeypatch.setattr(cli, "_predict_bar", lambda now, hist, cfg: 0)

    def fail():
        raise ValueError("unreadable ESPN cache")
    monkeypatch.setattr(cli, "training", fail)
    assert cli.cmd_predict() == 1
    assert done == ["hist"]


def test_joint_model_is_fitted_once(monkeypatch, tmp_path):
    import frp.model.dixon_coles as dc
    import frp.prediction as pred
    import frp.sources.espn as espn
    from synthetic import simulate
    df = simulate().assign(competition="LaLiga", neutral=False)
    calls = []
    real = dc.fit
    monkeypatch.setattr(dc, "fit", lambda *a, **k: calls.append(1) or real(*a, **k))
    monkeypatch.setattr(cli, "history", lambda: df)
    sets = []
    monkeypatch.setattr(cli, "training", lambda segunda=False: sets.append(segunda) or df)
    monkeypatch.setattr(cli, "_predict_laliga", lambda now, hist, cfg: 0)
    monkeypatch.setattr(cli, "_predict_bar", lambda now, hist, cfg: 0)
    monkeypatch.setattr(espn, "load", lambda folder: [])
    monkeypatch.setattr(pred, "write_json_atomic", lambda data, path: None)
    assert cli.cmd_predict() == 0
    # one fit per training set: Champions without the Segunda, Copa with it
    assert len(calls) == 2 and sorted(sets) == [False, True]


def _laliga_setup(monkeypatch, ctx):
    from datetime import datetime, timedelta, timezone

    import frp.prediction as pred
    import frp.sources.fdorg as fdorg
    from frp.sources.fdorg import Match
    from synthetic import simulate
    now = datetime(2026, 12, 19, 8, tzinfo=timezone.utc)
    matches = [Match(1, now + timedelta(hours=10), "Strong", "Weak", 17),
               Match(2, now + timedelta(hours=12), "B", "C", 17)]
    monkeypatch.setattr("frp.config.secret", lambda name: None)
    monkeypatch.setattr(fdorg, "matches_from_fixtures", lambda path: matches)
    monkeypatch.setattr(fdorg, "upcoming_odds", lambda path: {("Strong", "Weak"): (2.0, 3.5, 4.0),
                                                              ("B", "C"): (2.5, 3.2, 3.0)})
    monkeypatch.setattr(fdorg, "upcoming_goal_odds", lambda path: {("Strong", "Weak"): (1.8, 2.0),
                                                                   ("B", "C"): (2.1, 1.7)})
    monkeypatch.setattr(cli, "_bsd_context", lambda comp, m: ctx)
    monkeypatch.setattr(cli, "_add_previews", lambda data: None)
    out = {}
    monkeypatch.setattr(pred, "write_json_atomic", lambda data, path: out.update(data=data))
    df = simulate().assign(competition="LaLiga", neutral=False)
    cli._predict_laliga(now, df, {"xi": 0.0019, "model_weight": 0.5})
    return {p["home"]: p for p in out["data"]["matches"]}


def test_predict_laliga_uses_bsd_odds_and_lineup(monkeypatch):
    lineup = {"status": "predicted", "home": {"starters": [], "missing": {"attack": [], "defence": []},
                                              "absences": []}, "away": None}
    ctx = {("Strong", "Weak"): {"lineup": lineup, "odds": (1.3, 5.5, 9.0), "goal_odds": None}}
    by = _laliga_setup(monkeypatch, ctx)
    s, b = by["Strong"], by["B"]
    assert s["odds"] == {"1": 1.3, "X": 5.5, "2": 9.0} and s["odds_source"] == "bsd" and s["lineup"] == lineup
    assert s["trial"] is None  # BSD 1X2 without BSD over/under: not mixed with co.uk's goal odds
    assert b["odds"] == {"1": 2.5, "X": 3.2, "2": 3.0} and b["odds_source"] == "co.uk" and b["lineup"] is None
    assert b["trial"] is not None


def test_predict_espn_uses_bsd_odds(monkeypatch):
    from datetime import datetime, timedelta, timezone

    import frp.prediction as pred
    import frp.sources.espn as espn
    from frp.sources.espn import EspnMatch
    from synthetic import simulate
    now = datetime(2026, 12, 19, 8, tzinfo=timezone.utc)
    m = EspnMatch("7", "Champions", now + timedelta(days=2), "Strong", "Weak", "league-phase", None, False,
                  "SCHEDULED", None, None, None, None, (2.0, 3.4, 3.6))
    monkeypatch.setattr(espn, "load", lambda folder: [m])
    monkeypatch.setattr(cli, "_bsd_context", lambda comp, ms: {("Strong", "Weak"): {
        "lineup": None, "odds": (1.5, 4.0, 6.0), "goal_odds": None}})
    out = {}
    monkeypatch.setattr(pred, "write_json_atomic", lambda data, path: out.update(data=data))
    df = simulate().assign(competition="Champions", neutral=False)
    cli._predict_espn("Champions", now, df, {"xi": 0.0019, "model_weight": 0.5})
    p = out["data"]["matches"][0]
    assert p["odds"] == {"1": 1.5, "X": 4.0, "2": 6.0} and p["odds_source"] == "bsd"
    assert p["preview"]["headline"].startswith("Strong host Weak")


def test_premier_round_refreshes_odds_and_lineups_until_27_december(monkeypatch, tmp_path):
    import json
    from datetime import datetime, timezone
    raw = tmp_path / "raw" / "europe"
    raw.mkdir(parents=True)
    (raw / "E0_2627.csv").write_text("Div,Date,HomeTeam,AwayTeam,FTHG,FTAG\nE0,20/12/2026,Aston Villa,Leeds,2,0\n"
                                     "E0,20/12/2026,Leeds,Aston Villa,1,1\n")
    out = tmp_path / "site" / "laliga.json"
    out.parent.mkdir()
    old = {"id": "pl-A-L", "start_utc": "2026-12-26T12:30:00Z", "home": "Aston Villa", "away": "Leeds", "matchday": 17,
           "lambda": {"home": 1.5, "away": 1.1}, "rho": -0.05, "model_weight": 0.5, "odds": {"1": 2.2, "X": 3.4, "2": 3.2}}
    (out.parent / "premier.json").write_text(json.dumps({"matches": [old]}))
    monkeypatch.setattr(cli, "PREMIER_UNTIL", datetime(2026, 12, 28, tzinfo=timezone.utc))
    monkeypatch.setattr(cli, "RAW", tmp_path / "raw")
    monkeypatch.setattr(cli, "OUTPUT", out)
    lineup = {"status": "predicted"}
    monkeypatch.setattr(cli, "_bsd_context", lambda comp, ms: {("Aston Villa", "Leeds"): {
        "lineup": lineup, "odds": (1.9, 3.5, 4.0), "goal_odds": (1.8, 2.0, 1.7, 2.1)}})
    assert cli._predict_premier(datetime(2026, 12, 25, 7, tzinfo=timezone.utc)) == 1
    p = json.loads((out.parent / "premier.json").read_text())["matches"][0]
    assert p["lineup"] == lineup and p["odds"]["1"] == 1.9 and p["goals_source"] == "market"
    assert cli._predict_premier(datetime(2026, 12, 28, 0, tzinfo=timezone.utc)) == 0  # the tab is gone by then
