import pytest


@pytest.fixture(autouse=True)
def _no_real_bsd(monkeypatch):
    """No test calls the real BSD even if there's a key in .env."""
    import frp.cli as cli
    monkeypatch.setattr(cli, "bsd_client", lambda: None)
