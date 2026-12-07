"""1 y 5. Calibración de P(empate): modelo, mercado y mezcla, por temporada y por tramos. Rho a lo largo
del tiempo. Champions y Copa a los 90'.

Uso: .venv/bin/python experimentos/empates/calibracion.py
"""
from collections import Counter, defaultdict

import numpy as np

from comun import PESO, matriz_base, preds_espn, preds_laliga, signo
from frp.modelo.dixon_coles import matriz
from frp.modelo.mercado import prob_1x2

TRAMOS = [0.0, 0.20, 0.23, 0.26, 0.29, 0.32, 1.0]


def pct(x):
    return f"{x:.1%}".replace(".", ",")


def p_empate(p, peso):
    return prob_1x2(matriz_base(p, peso))[1]


def tabla_temporadas(preds):
    print("| Temporada | n | Modelo | Mercado | Mezcla 0,5 | Real | Real 0-0 | Real 1-1 | Real 2-2 |")
    print("|---|---|---|---|---|---|---|---|---|")
    grupos = defaultdict(list)
    for p in preds:
        grupos[p.temporada].append(p)
    grupos["Total"] = preds
    for t, ps in grupos.items():
        mod = np.mean([p_empate(p, 1.0) for p in ps])
        mer = np.mean([p.p_mercado[1] for p in ps if p.p_mercado])
        mez = np.mean([p_empate(p, PESO) for p in ps])
        real = np.mean([signo(p.real) == 0 for p in ps])
        c = Counter(p.real for p in ps)
        print(f"| {t} | {len(ps)} | {pct(mod)} | {pct(mer)} | {pct(mez)} | {pct(real)} | "
              f"{pct(c[(0, 0)] / len(ps))} | {pct(c[(1, 1)] / len(ps))} | {pct(c[(2, 2)] / len(ps))} |")


def tabla_marcadores(preds):
    """Probabilidad media prevista de cada empate concreto frente a su frecuencia real, por temporada."""
    print("| Temporada | 0-0 previsto | 0-0 real | 1-1 previsto | 1-1 real | 2-2 previsto | 2-2 real |")
    print("|---|---|---|---|---|---|---|")
    grupos = defaultdict(list)
    for p in preds:
        grupos[p.temporada].append(p)
    grupos["Total"] = preds
    for t, ps in grupos.items():
        celdas = []
        for k in range(3):
            celdas += [pct(np.mean([matriz_base(p, PESO)[k, k] for p in ps])), pct(np.mean([p.real == (k, k) for p in ps]))]
        print(f"| {t} | " + " | ".join(celdas) + " |")
    n = len(preds)
    for k in range(2):
        prev = np.mean([matriz_base(p, PESO)[k, k] for p in preds])
        real = np.mean([p.real == (k, k) for p in preds])
        print(f"\n{k}-{k}: previsto {pct(prev)}, real {pct(real)}, z = {(real - prev) / np.sqrt(prev * (1 - prev) / n):+.1f}")
    print("\n(Previsto = mezcla 0,5; el modelo solo da casi lo mismo.) Frecuencia real en 2023/24 (sin predicción, es el "
          "primer año de entrenamiento): 0-0 8,2%, 1-1 13,4%.")


def tabla_tramos(preds, peso, nombre):
    print(f"\n**{nombre}**\n")
    print("| Tramo P(X) | n | P(X) media | Empates reales | Error típico |")
    print("|---|---|---|---|---|")
    pe = np.array([p_empate(p, peso) if peso is not None else p.p_mercado[1] for p in preds])
    re = np.array([signo(p.real) == 0 for p in preds], dtype=float)
    for a, b in zip(TRAMOS[:-1], TRAMOS[1:]):
        m = (pe >= a) & (pe < b)
        if m.sum() == 0:
            continue
        f = re[m].mean()
        print(f"| {pct(a)}–{pct(b)} | {m.sum()} | {pct(pe[m].mean())} | {pct(f)} | ±{pct(np.sqrt(f * (1 - f) / m.sum()))} |")
    # pendiente de calibración (regresión lineal del resultado sobre la probabilidad)
    pend = np.polyfit(pe, re, 1)[0]
    print(f"\nMedia prevista {pct(pe.mean())}, real {pct(re.mean())}; pendiente de calibración {pend:.2f} "
          f"(1 = bien; >1 = las diferencias reales entre partidos son mayores de lo que el modelo prevé; <1 = las exagera). Desv. típica de P(X): {pe.std():.3f}.")


def tabla_rho(preds):
    print("| Temporada | rho medio | mín | máx |")
    print("|---|---|---|---|")
    g = defaultdict(list)
    for p in preds:
        g[p.temporada].append(p.rho)
    for t, r in g.items():
        print(f"| {t} | {np.mean(r):.3f} | {min(r):.3f} | {max(r):.3f} |".replace(".", ","))


def efecto_rho(preds):
    """Cuánto añade rho a P(X): matriz con rho del ajuste frente a rho = 0 (Poisson independiente)."""
    con = np.mean([prob_1x2(matriz(p.lh, p.la, p.rho))[1] for p in preds])
    sin = np.mean([prob_1x2(matriz(p.lh, p.la, 0.0))[1] for p in preds])
    print(f"P(X) media con rho del ajuste {pct(con)}; con rho = 0 {pct(sin)}.")


NIVELES = (("bajo", 0.0, 0.23), ("medio", 0.23, 0.28), ("alto", 0.28, 1.0))


def tabla_riesgo(preds):
    """Propuesta de «riesgo de empate» para la web: P(X) de la mezcla en tres niveles."""
    from comun import temporada  # noqa: F401
    print("| Nivel (P(X) mezcla) | Temporada | n | % partidos | P(X) media | Empates reales |")
    print("|---|---|---|---|---|---|")
    for nombre, a, b in NIVELES:
        for t in ("2024/25", "2025/26", "2026/27", "Total"):
            ps = [p for p in preds if t == "Total" or p.temporada == t]
            q = [p for p in ps if a <= p_empate(p, PESO) < b]
            print(f"| {nombre} ({pct(a)}–{pct(b)}) | {t} | {len(q)} | {pct(len(q) / len(ps))} | "
                  f"{pct(np.mean([p_empate(p, PESO) for p in q]))} | {pct(np.mean([signo(p.real) == 0 for p in q]))} |")


def main():
    liga = preds_laliga()
    con_cuotas = [p for p in liga if p.p_mercado]
    print(f"# LaLiga ({len(liga)} partidos, {len(con_cuotas)} con cuotas)\n")
    print("## P(empate) media prevista frente a frecuencia real\n")
    tabla_temporadas(con_cuotas)
    print("\n## Empates concretos (2024/25–2026/27)\n")
    tabla_marcadores(con_cuotas)
    print("\n## Calibración por tramos (2024/25–2026/27)")
    tabla_tramos(con_cuotas, 1.0, "Modelo solo")
    tabla_tramos(con_cuotas, None, "Mercado solo")
    tabla_tramos(con_cuotas, PESO, "Mezcla 0,5")
    print("\n## Riesgo de empate en tres niveles (propuesta para la web)\n")
    tabla_riesgo(con_cuotas)
    print("\n## Rho de Dixon-Coles (ajuste semanal, modelo solo LaLiga)\n")
    tabla_rho(liga)
    efecto_rho(liga)

    espn = preds_espn()
    for comp, filtro in (("Champions, fase de liga/grupos", lambda p: p.competicion == "Champions" and p.ronda in ("league-phase", "group-stage")),
                         ("Champions, eliminatorias (a 90')", lambda p: p.competicion == "Champions" and p.ronda not in ("league-phase", "group-stage")),
                         ("Copa desde octavos (a 90')", lambda p: p.competicion == "Copa")):
        ps = [p for p in espn if filtro(p)]
        print(f"\n# {comp}: {len(ps)} partidos (modelo conjunto, sin cuotas históricas)\n")
        print("| Temporada | n | P(X) modelo | Real |")
        print("|---|---|---|---|")
        g = defaultdict(list)
        for p in ps:
            g[p.temporada].append(p)
        g["Total"] = ps
        for t, q in g.items():
            print(f"| {t} | {len(q)} | {pct(np.mean([p_empate(p, 1.0) for p in q]))} | "
                  f"{pct(np.mean([signo(p.real) == 0 for p in q]))} |")
        if len(ps) > 100:
            tabla_tramos(ps, 1.0, f"{comp}: tramos (modelo)")
    rhos = defaultdict(list)
    for p in espn:
        rhos[p.temporada].append(p.rho)
    print("\nRho del modelo conjunto por temporada: " + ", ".join(f"{t} {np.mean(r):.3f}" for t, r in rhos.items()))


if __name__ == "__main__":
    main()
