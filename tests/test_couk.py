import math
from datetime import date
from pathlib import Path

from frp.datos.couk import cargar_partidos

MINI = Path(__file__).parent / "fixtures" / "SP1_mini.csv"


def test_cargar_partidos_fechas_y_cuotas():
    df = cargar_partidos([MINI])
    assert list(df.columns) == ["fecha", "local", "visitante", "goles_local", "goles_visitante",
                                "cuota_1", "cuota_x", "cuota_2", "cuota_mas25", "cuota_menos25"]
    assert (df.iloc[0].cuota_mas25, df.iloc[0].cuota_menos25) == (1.80, 2.05)
    assert math.isnan(df.iloc[1].cuota_mas25)
    assert len(df) == 4  # la fila sin goles se descarta
    assert df["fecha"].tolist()[:2] == [date(2025, 8, 15), date(2025, 8, 16)]
    a = df.iloc[0]
    assert (a.local, a.visitante, a.goles_local, a.goles_visitante) == ("Atlético de Madrid", "Athletic Club", 2, 1)
    # media previa al partido, la misma que hay en producción (nunca el cierre de Pinnacle)
    assert (a.cuota_1, a.cuota_x, a.cuota_2) == (1.92, 3.45, 4.4)
    assert df.iloc[1].cuota_1 == 1.32
    assert df.iloc[2].cuota_1 == 1.5  # solo B365
    assert math.isnan(df.iloc[3].cuota_1)


def test_descargar_temporadas_solo_baja_la_actual_si_las_demas_existen(tmp_path):
    import httpx

    from frp.datos.couk import descargar_temporadas
    pedidas = []

    def responder(req):
        pedidas.append(req.url.path)
        return httpx.Response(200, content=MINI.read_bytes())
    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    descargar_temporadas(["2425", "2526", "2627"], tmp_path, cliente=cliente)
    assert len(pedidas) == 3
    descargar_temporadas(["2425", "2526", "2627"], tmp_path, cliente=cliente)
    # la actual y la anterior (por si al cambiar de temporada aún le faltan las últimas jornadas)
    assert pedidas[3:] == ["/mmz4281/2526/SP1.csv", "/mmz4281/2627/SP1.csv"]


def test_fallo_de_temporada_anterior_no_aborta(tmp_path, capsys):
    import httpx

    from frp.datos.couk import descargar_temporadas

    def responder(req):
        if "/2526/" in req.url.path:
            return httpx.Response(503, content=b"")
        return httpx.Response(200, content=MINI.read_bytes())
    rutas = descargar_temporadas(["2526", "2627"], tmp_path, cliente=httpx.Client(transport=httpx.MockTransport(responder)))
    assert (tmp_path / "SP1_2627.csv").exists() and len(rutas) == 2
    assert "2526" in capsys.readouterr().out
