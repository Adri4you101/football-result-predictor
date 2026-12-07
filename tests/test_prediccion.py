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
                      "lambda", "rho", "peso_modelo", "cuotas", "perfil"}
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
    assert p["cuotas"] is None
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
