"""Un fallo de ESPN no debe impedir actualizar y publicar LaLiga."""
import frp.cli as cli


def test_actualizar_sigue_si_falla_espn(monkeypatch):
    llamadas = []
    monkeypatch.setattr("frp.datos.couk.descargar_temporadas", lambda **k: llamadas.append("couk") or [])
    monkeypatch.setattr("frp.datos.fdorg.descargar_fixtures", lambda *a, **k: llamadas.append("fixtures"))

    def falla(*a, **k):
        raise RuntimeError("ESPN uefa.champions: HTTP 503")
    monkeypatch.setattr("frp.datos.espn.descargar_rango", falla)
    assert cli.cmd_actualizar() == 1
    assert llamadas == ["couk", "fixtures"]


def test_predecir_laliga_aunque_falle_entrenamiento_espn(monkeypatch):
    hechos = []
    monkeypatch.setattr(cli, "historico", lambda: "hist")
    monkeypatch.setattr(cli, "_predecir_laliga", lambda ahora, hist, cfg: hechos.append(hist) or 10)

    def falla():
        raise ValueError("caché ESPN ilegible")
    monkeypatch.setattr(cli, "entrenamiento", falla)
    assert cli.cmd_predecir() == 1
    assert hechos == ["hist"]
