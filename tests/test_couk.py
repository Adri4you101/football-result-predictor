import math
from datetime import date
from pathlib import Path

from frp.datos.couk import cargar_partidos

MINI = Path(__file__).parent / "fixtures" / "SP1_mini.csv"


def test_cargar_partidos_fechas_y_cuotas():
    df = cargar_partidos([MINI])
    assert list(df.columns) == ["fecha", "local", "visitante", "goles_local", "goles_visitante",
                                "cuota_1", "cuota_x", "cuota_2"]
    assert len(df) == 4  # la fila sin goles se descarta
    assert df["fecha"].tolist()[:2] == [date(2025, 8, 15), date(2025, 8, 16)]
    a = df.iloc[0]
    assert (a.local, a.visitante, a.goles_local, a.goles_visitante) == ("Atlético de Madrid", "Athletic Club", 2, 1)
    # media previa al partido, la misma que hay en producción (nunca el cierre de Pinnacle)
    assert (a.cuota_1, a.cuota_x, a.cuota_2) == (1.92, 3.45, 4.4)
    assert df.iloc[1].cuota_1 == 1.32
    assert df.iloc[2].cuota_1 == 1.5  # solo B365
    assert math.isnan(df.iloc[3].cuota_1)
