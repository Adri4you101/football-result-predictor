from frp.config import secret


def test_secret_is_not_printed(monkeypatch, capsys):
    monkeypatch.setenv("FOOTBALL_DATA_ORG_TOKEN", "secret123")
    assert secret("FOOTBALL_DATA_ORG_TOKEN") == "secret123"
    out = capsys.readouterr()
    assert "secret123" not in out.out + out.err


def test_missing_secret_is_none(monkeypatch, tmp_path):
    monkeypatch.delenv("ODDS_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)
    assert secret("ODDS_API_KEY") is None


def test_secret_from_env_file(monkeypatch, tmp_path):
    monkeypatch.delenv("API_FOOTBALL_KEY", raising=False)
    (tmp_path / ".env").write_text("# comment\nAPI_FOOTBALL_KEY=abc\n")
    monkeypatch.chdir(tmp_path)
    assert secret("API_FOOTBALL_KEY") == "abc"


def test_factors_default_to_one_and_are_not_inherited(tmp_path):
    import json

    from frp.config import model_config
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"LaLiga": {"model_weight": 0.5, "xi": 0.0019, "goal_factor": 0.95, "draw_factor": 1.1}}))
    cfg = model_config(path)
    assert (cfg["LaLiga"]["goal_factor"], cfg["LaLiga"]["draw_factor"]) == (0.95, 1.1)
    assert (cfg["Champions"]["goal_factor"], cfg["Champions"]["draw_factor"]) == (1.0, 1.0)
    assert cfg["Copa"]["xi"] == 0.0019  # the rest is still inherited
    assert model_config(tmp_path / "missing.json")["LaLiga"]["goal_factor"] == 1.0


def test_backtest_keeps_drift_factors(tmp_path):
    import json

    from frp.config import write_model_config
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"LaLiga": {"model_weight": 0.4, "xi": 0.0019, "goal_factor": 0.95}}))
    write_model_config(path, weight=0.6, xi=0.002)
    data = json.loads(path.read_text())
    assert data["LaLiga"] == {"model_weight": 0.6, "xi": 0.002, "goal_factor": 0.95}
    assert data["Champions"] == {"model_weight": 0.6, "xi": 0.002}
