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


@pytest.fixture(autouse=True)
def _no_real_results(request, monkeypatch):
    """`predict` ends by rebuilding the real site/data/results.json (and asking ESPN for stats): never in tests."""
    if request.module.__name__.endswith("test_results"):
        return
    import frp.results as res
    monkeypatch.setattr(res, "update", lambda *a, **k: 0)


@pytest.fixture(autouse=True)
def _no_real_crests(request, monkeypatch):
    """`predict` ends by downloading the crests of the real website's teams: never in tests."""
    if request.module.__name__.endswith("test_crests"):
        return
    import frp.crests as cr
    monkeypatch.setattr(cr, "update", lambda *a, **k: (0, []))


@pytest.fixture(autouse=True)
def _no_real_premier(monkeypatch):
    """`predict` refreshes the real site/data/premier.json until 27 Dec: never in tests (its own test re-enables it)."""
    from datetime import datetime, timezone

    import frp.cli as cli
    monkeypatch.setattr(cli, "PREMIER_UNTIL", datetime(2000, 1, 1, tzinfo=timezone.utc))


@pytest.fixture(autouse=True)
def _no_real_rivals(request, monkeypatch):
    """`predict` writes the pool rivals' likely picks into the real website JSONs from the private data: never in tests."""
    if request.module.__name__.endswith("test_rivals"):
        return
    import frp.rivals as rv
    monkeypatch.setattr(rv, "update", lambda *a, **k: 0)
