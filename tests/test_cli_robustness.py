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
