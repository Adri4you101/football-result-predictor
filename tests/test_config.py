from frp.config import clave


def test_clave_no_se_imprime(monkeypatch, capsys):
    monkeypatch.setenv("FOOTBALL_DATA_ORG_TOKEN", "secreto123")
    assert clave("FOOTBALL_DATA_ORG_TOKEN") == "secreto123"
    out = capsys.readouterr()
    assert "secreto123" not in out.out + out.err


def test_clave_ausente_es_none(monkeypatch, tmp_path):
    monkeypatch.delenv("ODDS_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)
    assert clave("ODDS_API_KEY") is None


def test_clave_desde_env_file(monkeypatch, tmp_path):
    monkeypatch.delenv("API_FOOTBALL_KEY", raising=False)
    (tmp_path / ".env").write_text("# comentario\nAPI_FOOTBALL_KEY=abc\n")
    monkeypatch.chdir(tmp_path)
    assert clave("API_FOOTBALL_KEY") == "abc"
