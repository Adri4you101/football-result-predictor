from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from sinteticos import simular

from frp.datos.europa import cargar_europa
from frp.equipos_europa import ESPN_A_COUK, nombre_europeo
from frp.equipos import ALIAS, _clave

FIX = Path(__file__).parent / "fixtures"


def test_cargar_europa_usa_nombres_espn():
    df = cargar_europa([FIX / "E0_mini.csv"])
    assert list(df.local) == ["Manchester City", "Newcastle United"]
    assert list(df.visitante) == ["Burnley", "Tottenham Hotspur"]  # Burnley no juega Champions: se queda igual
    assert set(df.competicion) == {"E0"} and not df.neutral.any()
    assert df.iloc[0].cuota_1 == 1.21 and df.iloc[0].cuota_mas25 == 1.5


def test_nombres_europeos_no_chocan_con_los_espanoles():
    for espn in ESPN_A_COUK:
        assert _clave(espn) not in ALIAS, espn
    assert nombre_europeo("Paris SG") == "Paris Saint-Germain"
    assert nombre_europeo("Sp Lisbon") == "Sporting CP"


def test_filtro_de_copa_no_quita_ligas_extranjeras():
    from frp.modelo.dixon_coles import ajustar
    liga = simular().assign(competicion="LaLiga", neutral=False)
    dia = liga.fecha.max()
    extra = pd.DataFrame([(dia + timedelta(days=k), f"X{k % 3}", f"Y{k % 2}", 2, 1) for k in range(1, 7)],
                         columns=["fecha", "local", "visitante", "goles_local", "goles_visitante"]).assign(
        cuota_1=np.nan, cuota_x=np.nan, cuota_2=np.nan, competicion="E0", neutral=False)
    m = ajustar(pd.concat([liga, extra], ignore_index=True), fecha_ref=dia + timedelta(days=10), xi=0.0)
    assert "X0" in m.ataque and "E0" in m.nivel
    # un equipo de liga extranjera no recibe el prior de categoría inferior de la Copa
    assert abs(m.ataque["X0"] - m.ataque["Y0"]) < 1.0 and m.ataque["X0"] > -0.3
