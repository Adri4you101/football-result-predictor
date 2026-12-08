import pytest


@pytest.fixture(autouse=True)
def _sin_bsd_real(monkeypatch):
    """Ningún test llama a BSD de verdad aunque haya clave en .env."""
    import frp.cli as cli
    monkeypatch.setattr(cli, "cliente_bsd", lambda: None)
