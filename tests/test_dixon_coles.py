from datetime import timedelta

import numpy as np
import pandas as pd
import pytest

from frp.modelo.dixon_coles import ajustar, lambdas, matriz

from sinteticos import simular as _simular


def test_recupera_parametros_sinteticos():
    df = _simular()
    m = ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1), xi=0.0)
    assert m.ataque["Fuerte"] > m.ataque["Debil"]
    assert m.defensa["Fuerte"] < m.defensa["Debil"]
    assert 0.1 < m.ventaja_local < 0.5


def test_matriz_suma_uno():
    assert matriz(1.4, 1.1, -0.05).sum() == pytest.approx(1.0)


def test_rho_negativo_sube_empates_bajos():
    a, b = matriz(1.3, 1.0, -0.1), matriz(1.3, 1.0, 0.0)
    assert a[0, 0] > b[0, 0] and a[1, 1] > b[1, 1]


def test_equipo_sin_historial_es_finito_y_medio():
    df = _simular()
    m = ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1), xi=0.0)
    lh, la = lambdas(m, "Ascendido", "Otro ascendido")
    assert np.isfinite(lh) and np.isfinite(la)
    assert lh == pytest.approx(df.goles_local.mean(), rel=0.2)
    assert la == pytest.approx(df.goles_visitante.mean(), rel=0.2)


def test_ignora_futuro():
    df = _simular()
    ref = df.fecha.max() + timedelta(days=1)
    futuro = pd.DataFrame([(ref + timedelta(days=5), "Debil", "Fuerte", 9, 9, np.nan, np.nan, np.nan)],
                          columns=df.columns)
    m1 = ajustar(df, fecha_ref=ref)
    m2 = ajustar(pd.concat([df, futuro], ignore_index=True), fecha_ref=ref)
    assert m1.ataque == pytest.approx(m2.ataque)
    assert m1.rho == pytest.approx(m2.rho)


def _con_competicion(df, comp, extra=0.0, seed=7, neutral=False):
    import numpy as np
    rng = np.random.default_rng(seed)
    d = df.copy()
    d["competicion"] = comp
    d["neutral"] = neutral
    if extra:
        d["goles_local"] = rng.poisson(d["goles_local"] * np.exp(extra) + 0.3 * extra)
        d["goles_visitante"] = rng.poisson(d["goles_visitante"] * np.exp(extra) + 0.3 * extra)
    return d


def test_nivel_por_competicion():
    from sinteticos import simular as sim
    liga = _con_competicion(sim(seed=1), "LaLiga")
    ucl = _con_competicion(sim(seed=2, temporadas=3), "Champions", extra=0.3)
    df = pd.concat([liga, ucl], ignore_index=True)
    m = ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1), xi=0.0)
    assert m.nivel["LaLiga"] == 0.0
    assert 0.15 < m.nivel["Champions"] < 0.45


def test_neutral_sin_ventaja():
    df = _simular()
    m = ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1), xi=0.0)
    lh_n, la_n = lambdas(m, "B", "C", neutral=True)
    lh, la = lambdas(m, "B", "C")
    assert lh == pytest.approx(lh_n * np.exp(m.ventaja_local))
    assert la == pytest.approx(la_n)


def test_copa_desconocido_es_inferior():
    df = _simular()
    m = ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1), xi=0.0)
    lh_copa, la_copa = lambdas(m, "Club de Tercera", "C", competicion="Copa")
    lh_liga, la_liga = lambdas(m, "Club de Tercera", "C")
    assert lh_copa < lh_liga and la_copa > la_liga


def test_modesto_de_copa_sigue_por_debajo_de_primera():
    df = _con_competicion(_simular(), "LaLiga")
    dia = df.fecha.max()
    copa = pd.DataFrame([
        (dia + timedelta(days=1), "M1", "M2", 3, 0), (dia + timedelta(days=2), "M1", "M3", 2, 0),
        (dia + timedelta(days=3), "M2", "M3", 1, 1),
    ], columns=["fecha", "local", "visitante", "goles_local", "goles_visitante"]).assign(
        cuota_1=np.nan, cuota_x=np.nan, cuota_2=np.nan, competicion="Copa", neutral=False)
    datos = pd.concat([df, copa], ignore_index=True)
    m = ajustar(datos, fecha_ref=dia + timedelta(days=4), xi=0.0)
    lh, la = lambdas(m, "M1", "C", competicion="Copa")
    assert lh < la  # aun jugando en casa, el modesto espera menos goles que un equipo medio de Primera


def test_goleadas_entre_modestos_no_inflan():
    df = _con_competicion(_simular(), "LaLiga")
    dia = df.fecha.max()
    filas = [(dia + timedelta(days=k + 1), "M1", f"Debilisimo{k}", 6, 0) for k in range(8)]
    filas.append((dia + timedelta(days=20), "M1", "C", 0, 1))
    copa = pd.DataFrame(filas, columns=["fecha", "local", "visitante", "goles_local", "goles_visitante"]).assign(
        cuota_1=np.nan, cuota_x=np.nan, cuota_2=np.nan, competicion="Copa", neutral=False)
    m = ajustar(pd.concat([df, copa], ignore_index=True), fecha_ref=dia + timedelta(days=30), xi=0.0)
    assert m.ataque["M1"] < 0  # ocho goleadas a equipos aún más modestos no lo hacen mejor que la media de Primera


def _falso_minimize(gradiente):
    import scipy.optimize as so
    real = so.minimize

    def falso(*a, **k):
        r = real(*a, **k)
        r.success = False
        r.message = "ABNORMAL_TERMINATION_IN_LNSRCH"
        r.jac = np.full_like(r.x, gradiente)
        return r
    return falso


def test_acepta_parada_anormal_con_gradiente_pequeno(monkeypatch):
    import frp.modelo.dixon_coles as dc
    monkeypatch.setattr(dc, "minimize", _falso_minimize(1e-6))
    df = _simular()
    m = dc.ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1))
    assert m.ataque["Fuerte"] > m.ataque["Debil"]


def test_rechaza_parada_anormal_lejos_del_optimo(monkeypatch):
    import frp.modelo.dixon_coles as dc
    monkeypatch.setattr(dc, "minimize", _falso_minimize(5.0))
    df = _simular()
    with pytest.raises(RuntimeError, match="no converge"):
        dc.ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1))


def test_rechaza_parada_anormal_con_nan(monkeypatch):
    import scipy.optimize as so

    import frp.modelo.dixon_coles as dc
    real = so.minimize

    def falso(*a, **k):
        r = real(*a, **k)
        r.success, r.message = False, "ABNORMAL_TERMINATION_IN_LNSRCH"
        r.x = np.full_like(r.x, np.nan)
        r.jac = np.full_like(r.x, np.nan)
        return r
    monkeypatch.setattr(dc, "minimize", falso)
    df = _simular()
    with pytest.raises(RuntimeError, match="no converge"):
        dc.ajustar(df, fecha_ref=df.fecha.max() + timedelta(days=1))
