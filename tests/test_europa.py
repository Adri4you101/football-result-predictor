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


def test_ningun_equipo_de_champions_se_parte_en_dos():
    """Todo equipo de Champions de ESPN o está en una liga cargada (por la tabla) o en la lista de clubes de ligas
    no incluidas. Un club nuevo con otro nombre en co.uk ("Nottingham Forest" / "Nott'm Forest") haría fallar esto."""
    from frp.cli import ESPN, EUROPA, historico
    from frp.datos.espn import cargar
    from frp.equipos_europa import CLUBES_SIN_LIGA
    domesticos = set(cargar_europa(sorted(EUROPA.glob("*.csv"))).local) | set(historico().local)
    champions = {n for p in cargar(ESPN / "Champions") for n in (p.local, p.visitante)}
    sueltos = champions - domesticos
    assert sueltos <= CLUBES_SIN_LIGA, f"Sin liga ni en la lista: {sorted(sueltos - CLUBES_SIN_LIGA)}"


def _cliente(respuestas):
    import httpx

    def responder(req):
        for clave, (codigo, cuerpo) in respuestas.items():
            if clave in str(req.url):
                return httpx.Response(codigo, content=cuerpo)
        return httpx.Response(404, content=b"no")
    return httpx.Client(transport=httpx.MockTransport(responder))


def test_descargar_no_pisa_con_basura(tmp_path):
    import pytest

    from frp.datos.couk import descargar
    ruta = tmp_path / "E0_2627.csv"
    bueno = (FIX / "E0_mini.csv").read_bytes()
    descargar("https://x/2627/E0.csv", ruta, cliente=_cliente({"E0": (200, bueno)}))
    with pytest.raises(ValueError):
        descargar("https://x/2627/E0.csv", ruta, cliente=_cliente({"E0": (200, b"<html>mantenimiento</html>")}))
    assert ruta.read_bytes() == bueno and not ruta.with_suffix(".tmp").exists()


def test_descargar_europa_sigue_si_falla_una_liga(tmp_path):
    from frp.datos.europa import descargar_europa
    bueno = (FIX / "E0_mini.csv").read_bytes()
    fallos = descargar_europa(tmp_path, temporadas=["2627"], ligas=["E0", "D1", "I1"],
                              cliente=_cliente({"/E0.csv": (200, bueno), "/I1.csv": (200, bueno)}))
    assert fallos == ["D1_2627"]
    assert (tmp_path / "E0_2627.csv").exists() and (tmp_path / "I1_2627.csv").exists()


def test_cargar_europa_salta_ficheros_ilegibles(tmp_path, capsys):
    malo = tmp_path / "D1_2627.csv"
    malo.write_text("<html>error</html>")
    df = cargar_europa([FIX / "E0_mini.csv", malo])
    assert len(df) == 2 and "D1_2627" in capsys.readouterr().out


def test_descargar_europa_refresca_tambien_la_anterior(tmp_path):
    from frp.datos.europa import descargar_europa
    bueno = (FIX / "E0_mini.csv").read_bytes()
    pedidas = []

    def responder(req):
        import httpx
        pedidas.append(req.url.path)
        return httpx.Response(200, content=bueno)
    import httpx
    c = httpx.Client(transport=httpx.MockTransport(responder))
    descargar_europa(tmp_path, temporadas=["2425", "2526", "2627"], ligas=["E0"], cliente=c)
    descargar_europa(tmp_path, temporadas=["2425", "2526", "2627"], ligas=["E0"], cliente=c)
    assert pedidas[3:] == ["/mmz4281/2526/E0.csv", "/mmz4281/2627/E0.csv"]


def test_equipo_solo_de_copa_recibe_el_prior_y_los_de_liga_extranjera_no():
    from frp.modelo.dixon_coles import PRIOR_INFERIOR, ajustar, lambdas
    liga = simular().assign(competicion="LaLiga", neutral=False)
    dia = liga.fecha.max()
    filas = [(dia + timedelta(days=k), f"X{k % 4}", f"X{(k + 1) % 4}", 1, 1, "E0") for k in range(1, 13)]
    filas.append((dia + timedelta(days=20), "Modesto", "C", 1, 1, "Copa"))
    extra = pd.DataFrame(filas, columns=["fecha", "local", "visitante", "goles_local", "goles_visitante", "competicion"]
                         ).assign(cuota_1=np.nan, cuota_x=np.nan, cuota_2=np.nan, neutral=False)
    m = ajustar(pd.concat([liga, extra], ignore_index=True), fecha_ref=dia + timedelta(days=30), xi=0.0)
    assert m.ataque["Modesto"] < PRIOR_INFERIOR[0] + 0.3  # atraído hacia el prior de categoría inferior
    assert all(abs(m.ataque[f"X{k}"]) < 0.3 for k in range(4))  # liga extranjera: hacia la media, no al prior
