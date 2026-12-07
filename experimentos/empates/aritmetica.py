"""2. Aritmética de puntos esperados: ¿cuándo un empate maximiza los puntos esperados?

Uso: .venv/bin/python experimentos/empates/aritmetica.py
"""
from collections import Counter

import numpy as np

from comun import PESO, matriz_base, preds_laliga, signo
from frp.kicktipp import mejor_pronostico, puntos_esperados
from frp.modelo.dixon_coles import matriz
from frp.modelo.mercado import prob_1x2

RHO = -0.02  # rho típico del ajuste semanal (ver calibracion.py)


def mejor_empate(m):
    return max(((k, k) for k in range(4)), key=lambda s: puntos_esperados(s, m))


def mapa():
    """Para λ totales y equilibrios dados, qué marcador recomienda y cuánto le falta al mejor empate."""
    totales = [1.8, 2.2, 2.6, 3.0, 3.4]
    ratios = [1.0, 1.1, 1.2, 1.35, 1.5]  # λ local / λ visitante
    print("Pronóstico recomendado (y desventaja del mejor empate en puntos esperados) según λ total y λ local/λ visitante, rho = −0,02\n")
    print("| λ total \\ ratio | " + " | ".join(f"{r:.2f}".replace(".", ",") for r in ratios) + " |")
    print("|---|" + "---|" * len(ratios))
    for t in totales:
        celdas = []
        for r in ratios:
            la = t / (1 + r)
            lh = t - la
            m = matriz(lh, la, RHO)
            best, ep = mejor_pronostico(m)
            e = mejor_empate(m)
            px = prob_1x2(m)[1]
            falta = max(ep - puntos_esperados(e, m), 0.0)
            celdas.append(f"{best[0]}-{best[1]} (X {px:.0%}; {e[0]}-{e[1]} −{falta:.2f})".replace(".", ","))
        print(f"| {t:.1f} | ".replace(".", ",") + " | ".join(celdas) + " |")


def umbral_teorico():
    """Partido perfectamente simétrico (λ local = λ visitante): con qué λ y P(X) gana el empate."""
    print("\nPartido simétrico (λ local = λ visitante = λ):\n")
    print("| λ cada uno | P(X) | P(1-1) | P(0-0) | Recomendado | PE recomendado | PE 1-1 | PE 1-0 | PE 2-1 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for lam in (0.6, 0.8, 1.0, 1.2, 1.4, 1.6):
        m = matriz(lam, lam, RHO)
        b, ep = mejor_pronostico(m)
        print(f"| {lam:.1f} | {prob_1x2(m)[1]:.1%} | {m[1, 1]:.1%} | {m[0, 0]:.1%} | {b[0]}-{b[1]} | {ep:.3f} | "
              f"{puntos_esperados((1, 1), m):.3f} | {puntos_esperados((1, 0), m):.3f} | {puntos_esperados((2, 1), m):.3f} |"
              .replace(".", ","))


def en_partidos_reales():
    preds = [p for p in preds_laliga() if p.p_mercado]
    gaps, pxs, cnt = [], [], Counter()
    for p in preds:
        m = matriz_base(p, PESO)
        b, ep = mejor_pronostico(m)
        e = mejor_empate(m)
        gaps.append(ep - puntos_esperados(e, m))
        pxs.append(prob_1x2(m)[1])
        cnt[b] += 1
    gaps, pxs = np.array(gaps), np.array(pxs)
    print(f"\nLaLiga 2024/25–2026/27, mezcla 0,5 ({len(preds)} partidos):")
    print(f"- Recomienda empate en {np.mean(gaps <= 1e-9):.1%}. Marcadores recomendados: "
          + ", ".join(f"{a}-{b} {c}" for (a, b), c in cnt.most_common(8)))
    for u in (0.02, 0.05, 0.10, 0.20):
        print(f"- Al mejor empate le faltan ≤{u:.2f} puntos esperados en el {np.mean(gaps <= u):.1%} de los partidos")
    print(f"- P(X) máxima prevista: {pxs.max():.1%}; partidos con P(X) ≥ 30%: {np.mean(pxs >= 0.30):.1%}")
    # ¿cuánta P(X) haría falta? Para cada partido, factor por el que habría que multiplicar la diagonal
    # para que el empate fuera el recomendado
    fact = []
    for p in preds:
        m0 = matriz_base(p, PESO)
        for k in np.arange(1.0, 2.51, 0.05):
            m = m0.copy()
            m[np.diag_indices_from(m)] *= k
            m /= m.sum()
            if signo(mejor_pronostico(m)[0]) == 0:
                fact.append(k)
                break
        else:
            fact.append(np.inf)
    fact = np.array(fact)
    print("- Factor sobre la diagonal necesario para que el empate sea el recomendado: "
          + ", ".join(f"≤{k:.2f}: {np.mean(fact <= k + 1e-9):.0%}" for k in (1.0, 1.1, 1.2, 1.3, 1.5)))
    gp = [p for p, g in zip(preds, gaps) if g <= 0.05]
    print(f"- Partidos con desventaja del empate ≤0,05: {len(gp)}; empates reales en ellos {np.mean([signo(p.real) == 0 for p in gp]):.1%}, "
          f"P(X) media prevista {np.mean([prob_1x2(matriz_base(p, PESO))[1] for p in gp]):.1%}")


if __name__ == "__main__":
    mapa()
    umbral_teorico()
    en_partidos_reales()
