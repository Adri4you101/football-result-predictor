import json
from datetime import datetime, timedelta, timezone

import pytest
from sinteticos import simular

from frp.datos.fdorg import Partido
from frp.modelo.dixon_coles import ajustar, lambdas, matriz
from frp.modelo.mercado import prob_1x2
from frp.prediccion import escribir_json_atomico, predecir

AHORA = datetime(2026, 12, 8, 6, 17, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def contexto():
    df = simular()
    modelo = ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1))
    partidos = [
        Partido(1, datetime(2026, 12, 12, 20, 0, tzinfo=timezone.utc), "Fuerte", "Debil", 16),
        Partido(2, datetime(2026, 12, 13, 15, 15, tzinfo=timezone.utc), "C", "B", 16),
    ]
    cuotas = {("Fuerte", "Debil"): (1.3, 5.5, 9.0)}
    return df, modelo, partidos, cuotas


def test_esquema_y_probabilidades(contexto):
    df, modelo, partidos, cuotas = contexto
    d = predecir(modelo, partidos, cuotas, 0.5, df, ahora=AHORA)
    assert d["actualizado"] == "2026-12-08T06:17:00Z" and d["competicion"] == "LaLiga"
    p = d["partidos"][0]
    assert set(p) == {"id", "inicio_utc", "local", "visitante", "jornada", "prob", "top3", "mejor",
                      "lambda", "rho", "peso_modelo", "cuotas", "perfil", "eliminatoria", "evalua",
                      "prob_modelo", "empate", "en_prueba"}
    assert p["eliminatoria"] is None and p["evalua"] == "90"
    # el 1X2 que se enseña es el de las cuotas (mejor calibrado); el de la mezcla queda en prob_modelo
    from frp.modelo.mercado import prob_implicitas
    assert [p["prob"][k] for k in ("1", "X", "2")] == pytest.approx(prob_implicitas(1.3, 5.5, 9.0), abs=1e-4)
    assert sum(p["prob_modelo"].values()) == pytest.approx(1.0, abs=1e-6)
    e = p["empate"]
    assert set(e) == {"prob", "nivel", "puntos_1_1", "diferencia_1_1"}
    assert e["nivel"] in ("bajo", "medio", "alto") and e["diferencia_1_1"] >= 0
    assert p["inicio_utc"] == "2026-12-12T20:00:00Z"
    assert sum(p["prob"].values()) == pytest.approx(1.0, abs=1e-6)
    ps = [t["p"] for t in p["top3"]]
    assert len(ps) == 3 and ps == sorted(ps, reverse=True)
    assert set(p["mejor"]) == {"marcador", "puntos_esperados", "mas_probable"}
    assert p["cuotas"] == {"1": 1.3, "X": 5.5, "2": 9.0}
    assert set(p["perfil"]["local"]) == {"gf_casa", "gc_casa", "ultimos5"}
    assert set(p["perfil"]["visitante"]) == {"gf_fuera", "gc_fuera", "ultimos5"}
    assert len(p["perfil"]["local"]["ultimos5"]) == 5
    json.dumps(d)  # serializable


def test_sin_cuotas_usa_solo_modelo(contexto):
    df, modelo, partidos, cuotas = contexto
    p = predecir(modelo, partidos, cuotas, 0.5, df, ahora=AHORA)["partidos"][1]
    assert p["cuotas"] is None and p["en_prueba"] is None
    lh, la = lambdas(modelo, "C", "B")
    esperado = prob_1x2(matriz(lh, la, modelo.rho))
    assert [p["prob"][k] for k in ("1", "X", "2")] == pytest.approx(esperado, abs=1e-4)


def test_escritura_atomica_conserva_anterior(tmp_path):
    ruta = tmp_path / "laliga.json"
    escribir_json_atomico({"ok": 1}, ruta)
    with pytest.raises(TypeError):
        escribir_json_atomico({"malo": object()}, ruta)
    assert json.loads(ruta.read_text()) == {"ok": 1}
    assert not ruta.with_suffix(".tmp").exists()


def _pe(id_, dia, local, visit, ronda, pierna=None, estado="SCHEDULED", gl=None, gv=None, cuotas=None, neutral=False):
    from frp.datos.espn import PartidoEspn
    return PartidoEspn(id_, "Champions", datetime(2026, 12, dia, 20, 0, tzinfo=timezone.utc), local, visit, ronda, pierna,
                       neutral, estado, gl, gv, None, None, cuotas)


def test_json_eliminatoria(contexto):
    from frp.prediccion import predecir_espn
    df, modelo, _, _ = contexto
    ida = _pe("a", 1, "Fuerte", "Debil", "round-of-16", 1, "FT", 2, 1)
    vuelta = _pe("b", 15, "Debil", "Fuerte", "round-of-16", 2, cuotas=(3.0, 3.5, 2.3))
    liga = _pe("c", 16, "B", "C", "league-phase")
    sin_ida = _pe("d", 16, "D", "E", "quarterfinals", 2)
    d = predecir_espn(modelo, [vuelta, liga, sin_ida], [ida, vuelta, liga, sin_ida], 0.5, df, "Champions", ahora=AHORA)
    assert d["competicion"] == "Champions"
    pv, pl, ps = d["partidos"]
    assert pv["eliminatoria"] == {"tipo": "vuelta", "ida": "2-1", "aviso": None, "prorroga": 1}
    assert pv["evalua"] == "penaltis"
    assert pv["prob"]["X"] > 0  # en la vuelta se puede "empatar" el partido (no la eliminatoria) salvo con i-j == 1
    assert pl["eliminatoria"]["tipo"] == "liga"
    assert ps["eliminatoria"]["aviso"] is not None
    assert set(pv) >= {"id", "inicio_utc", "local", "visitante", "prob", "top3", "mejor", "lambda", "rho", "cuotas", "perfil"}


def test_partido_unico_sin_empate_en_json(contexto):
    from frp.prediccion import predecir_espn
    df, modelo, _, _ = contexto
    unico = _pe("u", 20, "Fuerte", "B", "round-of-16")
    p = predecir_espn(modelo, [unico], [unico], 0.5, df, "Copa", ahora=AHORA)["partidos"][0]
    assert p["eliminatoria"]["tipo"] == "unico" and p["eliminatoria"]["prorroga"] == 0
    assert p["prob"]["X"] == pytest.approx(0.0, abs=1e-6)
    a, b = map(int, p["mejor"]["marcador"].split("-"))
    assert a != b


def test_en_prueba_con_cuotas_de_goles(contexto):
    df, modelo, partidos, cuotas = contexto
    d = predecir(modelo, partidos, cuotas, 0.5, df, ahora=AHORA, cuotas_goles={("Fuerte", "Debil"): (1.6, 2.3)})
    e = d["partidos"][0]["en_prueba"]
    assert set(e) == {"modelo", "marcador", "puntos_esperados"}
    assert e["modelo"] == "cuotas 1X2 + más/menos 2,5"


def test_espn_sin_indicador_de_empate(contexto):
    from frp.prediccion import predecir_espn
    df, modelo, _, _ = contexto
    liga = _pe("c", 16, "B", "C", "league-phase", cuotas=(2.0, 3.4, 3.6))
    p = predecir_espn(modelo, [liga], [liga], 0.5, df, "Champions", ahora=AHORA)["partidos"][0]
    assert p["empate"] is None  # en Champions los niveles no están calibrados
