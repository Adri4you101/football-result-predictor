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
