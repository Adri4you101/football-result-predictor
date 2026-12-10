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
