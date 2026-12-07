"""Un fallo de ESPN no debe impedir actualizar y publicar LaLiga."""
import frp.cli as cli


def test_actualizar_sigue_si_falla_espn(monkeypatch):
    llamadas = []
    monkeypatch.setattr("frp.datos.couk.descargar_temporadas", lambda **k: llamadas.append("couk") or [])
    monkeypatch.setattr("frp.datos.fdorg.descargar_fixtures", lambda *a, **k: llamadas.append("fixtures"))

    def falla(*a, **k):
        raise RuntimeError("ESPN uefa.champions: HTTP 503")
    monkeypatch.setattr("frp.datos.espn.descargar_rango", falla)
    monkeypatch.setattr("frp.datos.rfef.descargar_rfef", lambda *a, **k: llamadas.append("rfef"))
    monkeypatch.setattr("frp.datos.europa.descargar_europa", lambda *a, **k: [])
    assert cli.cmd_actualizar() == 1
    assert llamadas == ["couk", "fixtures", "rfef"]


def test_predecir_laliga_aunque_falle_entrenamiento_espn(monkeypatch):
    hechos = []
    monkeypatch.setattr(cli, "historico", lambda: "hist")
    monkeypatch.setattr(cli, "_predecir_laliga", lambda ahora, hist, cfg: hechos.append(hist) or 10)
    monkeypatch.setattr(cli, "_predecir_bar", lambda ahora, hist, cfg: 0)

    def falla():
        raise ValueError("caché ESPN ilegible")
    monkeypatch.setattr(cli, "entrenamiento", falla)
    assert cli.cmd_predecir() == 1
    assert hechos == ["hist"]


def test_modelo_conjunto_se_ajusta_una_vez(monkeypatch, tmp_path):
    import frp.datos.espn as espn
    import frp.modelo.dixon_coles as dc
    import frp.prediccion as pred
    from sinteticos import simular
    df = simular().assign(competicion="LaLiga", neutral=False)
    llamadas = []
    real = dc.ajustar
    monkeypatch.setattr(dc, "ajustar", lambda *a, **k: llamadas.append(1) or real(*a, **k))
    monkeypatch.setattr(cli, "historico", lambda: df)
    monkeypatch.setattr(cli, "entrenamiento", lambda: df)
    monkeypatch.setattr(cli, "_predecir_laliga", lambda ahora, hist, cfg: 0)
    monkeypatch.setattr(cli, "_predecir_bar", lambda ahora, hist, cfg: 0)
    monkeypatch.setattr(espn, "cargar", lambda carpeta: [])
    monkeypatch.setattr(pred, "escribir_json_atomico", lambda datos, ruta: None)
    assert cli.cmd_predecir() == 0
    assert len(llamadas) == 1  # Champions y Copa comparten el mismo ajuste
