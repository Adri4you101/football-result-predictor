"""Comparativa de modelos de goles para LaLiga con validación temporal (walk-forward).

Uso (desde la raíz del repo):
    PYTHONPATH=. .venv/bin/python experimentos/modelos/comparar.py            # usa la caché si existe
    PYTHONPATH=. .venv/bin/python experimentos/modelos/comparar.py --rehacer  # reajusta todo (~minutos)

Cada semana (lunes) se ajusta cada modelo SOLO con partidos anteriores a ese lunes y se predicen los
partidos de esa semana. Hiperparámetros (ξ temporal, peso frente al mercado) elegidos en 2025/26;
medición fuera de muestra en 2026/27 (y, como control, 2024/25). Escribe las tablas en
experimentos/modelos/resultados/ y imprime el resumen.
"""
import argparse
import json
import pickle
import sys
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experimentos.modelos import base, binomial_negativa, bivariante, comun, dixon_coles, mercado, sarimax  # noqa: E402
from frp.kicktipp import mejor_pronostico, puntos  # noqa: E402
from frp.modelo.mercado import mezclar, prob_1x2  # noqa: E402

RESULTADOS = Path(__file__).resolve().parent / "resultados"
DESDE = date(2024, 7, 1)
SELECCION, PRUEBA, CONTROL = "2025/26", "2026/27", "2024/25"
XIS = (0.001, 0.0019, 0.003)
PESOS = tuple(i / 10 for i in range(11))
PESO_PRODUCCION, XI_PRODUCCION = 0.5, 0.0019
N = comun.MAX_GOLES + 1

# ---------------------------------------------------------------- pronóstico rápido
# Igual que frp.kicktipp.mejor_pronostico (mismos candidatos 0..5 y mismo desempate), vectorizado.
_CANDIDATOS = [(i, j) for i in range(6) for j in range(6)]
_TABLAS = np.array([[[puntos(c, (x, y)) for y in range(N)] for x in range(N)] for c in _CANDIDATOS], dtype=float)


def pronosticos(matrices: np.ndarray) -> np.ndarray:
    ep = np.round(np.einsum("cxy,nxy->nc", _TABLAS, matrices), 9)
    prob = np.round(matrices[:, :6, :6].reshape(len(matrices), -1), 12)
    total = np.array([i + j for i, j in _CANDIDATOS])
    loc = np.array([i for i, _ in _CANDIDATOS])
    salida = np.empty((len(matrices), 2), dtype=int)
    for k in range(len(matrices)):
        orden = np.lexsort((loc, total, -prob[k], -ep[k]))
        salida[k] = _CANDIDATOS[orden[0]]
    return salida


def probs_1x2(matrices: np.ndarray) -> np.ndarray:
    i, j = np.indices((N, N))
    return np.stack([matrices[:, i > j].sum(1), matrices[:, i == j].sum(1), matrices[:, i < j].sum(1)], axis=1)


# ---------------------------------------------------------------- walk-forward

FAMILIAS = {
    "base": lambda df, lunes, semana: base.ajustar(df, lunes),
    **{f"dc_{xi}": (lambda xi: lambda df, lunes, semana: dixon_coles.ajustar(df, lunes, xi=xi))(xi) for xi in XIS},
    **{f"bp_{xi}": (lambda xi: lambda df, lunes, semana: bivariante.ajustar(df, lunes, xi=xi))(xi) for xi in XIS},
    **{f"nb_{xi}": (lambda xi: lambda df, lunes, semana: binomial_negativa.ajustar(df, lunes, xi=xi))(xi) for xi in XIS},
    "sarimax": lambda df, lunes, semana: sarimax.ajustar(df, lunes, set(semana["local"]) | set(semana["visitante"])),
}


def walk_forward(partidos: pd.DataFrame) -> dict:
    objetivo = partidos[partidos["fecha"] >= DESDE].reset_index(drop=True)
    semanas = objetivo.groupby(objetivo["fecha"].map(comun.lunes), sort=True)
    matrices = {k: [] for k in FAMILIAS}
    tiempos = {k: [] for k in FAMILIAS}
    for n, (lunes, semana) in enumerate(semanas):
        for k, ajustar in FAMILIAS.items():
            t = time.perf_counter()
            modelo = ajustar(partidos, lunes, semana)
            tiempos[k].append(time.perf_counter() - t)
            matrices[k].extend(modelo.matriz(f) for f in semana.itertuples())
        print(f"\rsemana {n + 1}/{semanas.ngroups} ({lunes})", end="", file=sys.stderr)
    print(file=sys.stderr)
    t = time.perf_counter()
    m_goles = [mercado.matriz_goles(f) for f in objetivo.itertuples()]
    tiempos["mercado_goles"] = [(time.perf_counter() - t) / len(objetivo)]
    return {"partidos": objetivo, "matrices": {k: np.array(v) for k, v in matrices.items()},
            "mercado_goles": np.array(m_goles), "tiempos": tiempos}


# ---------------------------------------------------------------- estrategias

def con_mercado_1x2(m: np.ndarray, partidos: pd.DataFrame, peso: float) -> np.ndarray:
    return np.array([mezclar(mi, mercado.p1x2(f), peso) for mi, f in zip(m, partidos.itertuples())])


def con_mercado_goles(m: np.ndarray, m_goles: np.ndarray, peso: float) -> np.ndarray:
    salida = peso * m + (1 - peso) * m_goles
    return salida / salida.sum(axis=(1, 2), keepdims=True)


@dataclass
class Fila:
    nombre: str
    puntos: np.ndarray  # por partido
    acierto: float
    exactos: float
    log_loss: float
    rps: float
    ll_partido: np.ndarray


def medir(nombre: str, m: np.ndarray, reales: np.ndarray) -> Fila:
    picks = pronosticos(m)
    p = probs_1x2(m)
    pts = comun.puntos_por_partido(picks, reales)
    signo_p = np.sign(picks[:, 0] - picks[:, 1])
    signo_r = np.sign(reales[:, 0] - reales[:, 1])
    ll = np.array([comun.log_loss(pi, r) for pi, r in zip(p, reales)])
    return Fila(nombre, pts, float((signo_p == signo_r).mean()), float((picks == reales).all(1).mean()),
                float(ll.mean()), float(np.mean([comun.rps(pi, r) for pi, r in zip(p, reales)])), ll)


def elegir(m: np.ndarray, mezclador, reales: np.ndarray) -> tuple[float, dict[float, Fila]]:
    """Peso del modelo frente al mercado por puntos/partido (desempate: log-loss), como en producción."""
    res = {w: medir(str(w), mezclador(m, w), reales) for w in PESOS}
    mejor = max(PESOS, key=lambda w: (round(res[w].puntos.mean(), 9), -res[w].log_loss))
    return mejor, res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rehacer", action="store_true")
    args = ap.parse_args()
    RESULTADOS.mkdir(exist_ok=True)
    cache = RESULTADOS / "walk_forward.pkl"
    if args.rehacer or not cache.exists():
        datos = walk_forward(comun.cargar())
        cache.write_bytes(pickle.dumps(datos))
    datos = pickle.loads(cache.read_bytes())
    partidos, M, m_goles = datos["partidos"], datos["matrices"], datos["mercado_goles"]
    temporadas = partidos["fecha"].map(comun.temporada).to_numpy()
    reales = partidos[["goles_local", "goles_visitante"]].to_numpy()
    sel = temporadas == SELECCION

    # 1) ξ de cada familia por log-loss 1X2 del modelo solo en 2025/26 (más estable que los puntos)
    xi_elegido, tabla_xi = {}, []
    for fam in ("dc", "bp", "nb"):
        ll = {xi: medir("", M[f"{fam}_{xi}"][sel], reales[sel]) for xi in XIS}
        xi_elegido[fam] = min(XIS, key=lambda xi: ll[xi].log_loss)
        tabla_xi += [(fam, xi, ll[xi].log_loss, ll[xi].rps, ll[xi].puntos.mean()) for xi in XIS]
    base_m = {
        "Línea base: Poisson de tasa media": M["base"],
        "Dixon-Coles (producción, ξ=0,0019)": M[f"dc_{XI_PRODUCCION}"],
        "Poisson bivariante": M[f"bp_{xi_elegido['bp']}"],
        "Binomial negativa": M[f"nb_{xi_elegido['nb']}"],
        "SARIMAX (series de goles por equipo)": M["sarimax"],
    }
    if xi_elegido["dc"] != XI_PRODUCCION:
        base_m[f"Dixon-Coles (ξ={xi_elegido['dc']})"] = M[f"dc_{xi_elegido['dc']}"]
    base_m["Ensemble DC + bivariante + BN (media)"] = (M[f"dc_{xi_elegido['dc']}"] + M[f"bp_{xi_elegido['bp']}"]
                                                       + M[f"nb_{xi_elegido['nb']}"]) / 3

    estrategias: dict[str, np.ndarray] = {}
    pesos_elegidos = {}
    for nombre, m in base_m.items():
        estrategias[f"{nombre} — solo"] = m
        if nombre.startswith("Línea base"):
            continue
        w1, _ = elegir(m[sel], lambda mm, w: con_mercado_1x2(mm, partidos[sel], w), reales[sel])
        w2, _ = elegir(m[sel], lambda mm, w: con_mercado_goles(mm, m_goles[sel], w), reales[sel])
        pesos_elegidos[nombre] = (w1, w2)
        if not (nombre.startswith("Dixon-Coles (producción") and w1 == PESO_PRODUCCION):  # sería la fila de producción
            estrategias[f"{nombre} + mercado 1X2 (peso modelo {w1:.1f})"] = con_mercado_1x2(m, partidos, w1)
        estrategias[f"{nombre} + mercado 1X2 y goles (peso modelo {w2:.1f})"] = con_mercado_goles(m, m_goles, w2)
    produccion = f"PRODUCCIÓN: Dixon-Coles + mercado 1X2, peso {PESO_PRODUCCION:.1f}"
    estrategias[produccion] = con_mercado_1x2(M[f"dc_{XI_PRODUCCION}"], partidos, PESO_PRODUCCION)
    estrategias["Mercado 1X2 solo (forma Poisson de tasa media)"] = con_mercado_1x2(M["base"], partidos, 0.0)
    estrategias["Mercado 1X2 solo (forma Dixon-Coles, = peso 0 actual)"] = con_mercado_1x2(M[f"dc_{XI_PRODUCCION}"], partidos, 0.0)
    estrategias["Mercado 1X2 y goles (más/menos 2,5) solo"] = m_goles

    informe = {"xi": xi_elegido, "tabla_xi": tabla_xi, "pesos": pesos_elegidos, "n": {}, "tablas": {},
               "tiempos": {k: float(np.median(v)) for k, v in datos["tiempos"].items()}}
    periodos = ((SELECCION, sel), (PRUEBA, temporadas == PRUEBA), (CONTROL, temporadas == CONTROL),
                (f"{CONTROL} + {PRUEBA}", (temporadas == PRUEBA) | (temporadas == CONTROL)),
                ("las tres temporadas", np.ones(len(temporadas), dtype=bool)))
    for temp_nombre, mascara in periodos:
        filas = {k: medir(k, m[mascara], reales[mascara]) for k, m in estrategias.items()}
        ref, ref_ll = filas[produccion].puntos, filas[produccion].ll_partido
        tabla = []
        for k, f in sorted(filas.items(), key=lambda kv: -kv[1].puntos.mean()):
            lo, hi = comun.bootstrap_ic(f.puntos)
            d = f.puntos - ref
            dlo, dhi = comun.bootstrap_ic(d)
            dll = f.ll_partido - ref_ll
            tabla.append({"estrategia": k, "puntos": f.puntos.mean(), "ic": (lo, hi), "dif": d.mean(), "ic_dif": (dlo, dhi),
                          "acierto": f.acierto, "exactos": f.exactos, "log_loss": f.log_loss, "rps": f.rps,
                          "dif_ll": dll.mean(), "ic_dif_ll": comun.bootstrap_ic(dll)})
        informe["tablas"][temp_nombre] = tabla
        informe["n"][temp_nombre] = int(mascara.sum())
    (RESULTADOS / "resultados.json").write_text(json.dumps(informe, indent=1, ensure_ascii=False, default=float))
    for temp_nombre, tabla in informe["tablas"].items():
        print(f"\n== {temp_nombre} ({informe['n'][temp_nombre]} partidos) ==")
        for t in tabla:
            print(f"{t['puntos']:.3f} [{t['ic'][0]:.2f}-{t['ic'][1]:.2f}] dif {t['dif']:+.3f} [{t['ic_dif'][0]:+.2f},{t['ic_dif'][1]:+.2f}] "
                  f"1X2 {t['acierto']:.1%} ex {t['exactos']:.1%} ll {t['log_loss']:.3f} (dif {t['dif_ll']:+.3f} "
                  f"[{t['ic_dif_ll'][0]:+.3f},{t['ic_dif_ll'][1]:+.3f}]) rps {t['rps']:.4f}  {t['estrategia']}")
    print("\nξ elegidos:", xi_elegido, "\npesos (1X2, 1X2+goles):", pesos_elegidos, "\ntiempos (s):", informe["tiempos"])

    # Qué marcadores pronostica cada estrategia (explica de dónde salen los puntos)
    print("\nPronósticos más frecuentes por temporada:")
    for k in (produccion, "Mercado 1X2 solo (forma Dixon-Coles, = peso 0 actual)", "Mercado 1X2 y goles (más/menos 2,5) solo"):
        for temp_nombre, mascara in periodos[:3]:
            picks = pronosticos(estrategias[k][mascara])
            cuenta = pd.Series([f"{i}-{j}" for i, j in picks]).value_counts(normalize=True).head(6)
            print(f"  {temp_nombre} {k[:40]:40s} " + ", ".join(f"{m} {p:.0%}" for m, p in cuenta.items()))
    goles = pd.DataFrame({"temporada": temporadas, "goles": reales.sum(1), "empate": reales[:, 0] == reales[:, 1]})
    print("\nGoles por partido y empates reales:\n", goles.groupby("temporada").mean().round(3))

    # Parámetros ajustados al inicio de la temporada de prueba (¿añaden algo al Poisson?)
    hist = comun.cargar()
    corte = date(2026, 7, 6)
    bp = bivariante.ajustar(hist, corte)
    nb = binomial_negativa.ajustar(hist, corte)
    dc = dixon_coles.ajustar(hist, corte)
    print(f"\nA {corte}: λ3 bivariante = {bp.lambda3:.4f}; α binomial negativa = {nb.alfa:.5f}; ρ Dixon-Coles = {dc.modelo.rho:.3f}")


if __name__ == "__main__":
    main()
