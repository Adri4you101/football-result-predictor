import pytest


@pytest.fixture(autouse=True)
def _no_real_bsd(monkeypatch):
    """No test calls the real BSD even if there's a key in .env."""
    import frp.cli as cli
    monkeypatch.setattr(cli, "bsd_client", lambda: None)


@pytest.fixture(autouse=True)
def _no_real_europe_week(request, monkeypatch):
    """`predict` ends by annotating the real website JSONs with ESPN's European matches: never in tests."""
    if request.module.__name__.endswith("test_europe_week"):
        return
    import frp.europe_week as ew
    monkeypatch.setattr(ew, "update", lambda *a, **k: 0)
