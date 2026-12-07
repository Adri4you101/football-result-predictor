"""3. Correcciones candidatas para los empates, evaluadas con el backtest temporal.

Protocolo (como `cmd_backtest`): el parámetro de cada variante se elige en 2025/26 (puntos/partido; desempate
log-loss) y se mide fuera de muestra en 2026/27. 2024/25 tampoco se usa para elegir: sirve de segunda
comprobación fuera de muestra. Diferencias frente a la base con intervalo bootstrap del 95% (pareado por partido).

Uso: .venv/bin/python experimentos/empates/correcciones.py
"""
import math

import numpy as np
from scipy.stats import poisson

from comun import (CABECERA, PESO, bootstrap_dif, fila, matriz_base, medir, preds_laliga, puntos_por_partido)
from frp.kicktipp import mejor_pronostico, puntos
from frp.modelo.dixon_coles import matriz
from frp.modelo.mercado import mezclar, prob_1x2

N = 11
MAXG = 5
_PICKS = [(i, j) for i in range(MAXG + 1) for j in range(MAXG + 1)]
_T = np.array([[[puntos(pk, (i, j)) for j in range(N)] for i in range(N)] for pk in _PICKS], dtype=float).reshape(len(_PICKS), -1)
_DIAG = np.eye(N, dtype=bool)


def mejor(m: np.ndarray, bonus_empate: float = 0.0):
    """Igual que kicktipp.mejor_pronostico (mismo desempate), vectorizado; `bonus_empate` suma puntos
    ficticios a los pronósticos de empate (regla de umbral sobre la desventaja en puntos esperados)."""
    ep = np.round(_T @ m.ravel(), 9)
    if bonus_empate:
        ep = ep + bonus_empate * np.array([i == j for i, j in _PICKS])
    clave = min(range(len(_PICKS)), key=lambda k: (-ep[k], -round(float(m[_PICKS[k]]), 12), sum(_PICKS[k]), _PICKS[k][0]))
    return _PICKS[clave]


# ---------- transformaciones de la matriz ----------

def inflar_diagonal(m, k):
    """Diagonal-inflated (Karlis-Ntzoufras con D ∝ diagonal actual): multiplica los empates por k."""
    m = m.copy()
    m[_DIAG] *= k
    return m / m.sum()


def inflar_00_11(m, k00, k11):
    m = m.copy()
    m[0, 0] *= k00
    m[1, 1] *= k11
    return m / m.sum()


def pasar_00_a_11(m, f):
    m = m.copy()
    mover = f * m[0, 0]
    m[0, 0] -= mover
    m[1, 1] += mover
    return m


def fijar_px(m, px):
    """Pone P(X) = px conservando la forma dentro de cada bloque y el reparto local/visitante."""
    p1, x, p2 = prob_1x2(m)
    i, j = np.indices(m.shape)
    out = m.copy()
    out[i == j] *= px / x
    out[i > j] *= (1 - px) / (p1 + p2)
    out[i < j] *= (1 - px) / (p1 + p2)
    return out / out.sum()


def mezcla_x_mercado(p, peso_x):
    """Como la mezcla 0,5 pero P(X) con su propio peso del modelo (0 = P(X) del mercado)."""
    m = matriz_base(p, PESO)
    if not p.p_mercado:
        return m
    px_mod = prob_1x2(matriz(p.lh, p.la, p.rho))[1]
    return fijar_px(m, peso_x * px_mod + (1 - peso_x) * p.p_mercado[1])


def logit(x):
    return math.log(x / (1 - x))


def recalibrar_px(m, a, b):
    """logit P'(X) = a + b·logit P(X)."""
    px = prob_1x2(m)[1]
    return fijar_px(m, 1 / (1 + math.exp(-(a + b * logit(px)))))


def poisson_bivariante(lh, la, c, n=N):
    """Poisson bivariante (Karlis-Ntzoufras 2003) con covarianza λ3 = c·min(λh, λa); medias λh y λa."""
    l3 = c * min(lh, la)
    l1, l2 = lh - l3, la - l3
    g = np.arange(n)
    p1, p2, p3 = poisson.pmf(g, l1), poisson.pmf(g, l2), poisson.pmf(g, l3)
    m = np.zeros((n, n))
    for k in range(n):
        m[k:, k:] += p3[k] * np.outer(p1[: n - k], p2[: n - k])
    return m / m.sum()


# ---------- variantes: nombre -> (rejilla, fmat(p, θ), fpick(p, m, θ) | None) ----------

def variantes():
    base = lambda p, t: matriz_base(p, PESO)
    return {
        "Inflar diagonal ×k": ([1.0, 1.05, 1.1, 1.15, 1.2, 1.25, 1.3, 1.4, 1.5],
                               lambda p, k: inflar_diagonal(matriz_base(p, PESO), k), None),
        "Inflar 0-0 y 1-1 por separado (k00, k11)": (
            [(a, b) for a in (0.6, 0.7, 0.8, 0.9, 1.0) for b in (1.0, 1.1, 1.2, 1.3, 1.4)],
            lambda p, t: inflar_00_11(matriz_base(p, PESO), *t), None),
        "Inflar solo 1-1 ×k11": ([1.0, 1.1, 1.2, 1.3, 1.4, 1.5],
                                 lambda p, k: inflar_00_11(matriz_base(p, PESO), 1.0, k), None),
        "Pasar masa de 0-0 a 1-1 (fracción f; P(X) igual)": (
            [0.0, 0.1, 0.2, 0.3, 0.4, 0.5], lambda p, f: pasar_00_a_11(matriz_base(p, PESO), f), None),
        "Rho fijo": ([-0.15, -0.10, -0.05, 0.0, 0.05, 0.10],
                     lambda p, r: matriz_base(p, PESO, rho=r), None),
        "Poisson bivariante λ3 = c·min(λ)": (
            [0.0, 0.05, 0.1, 0.15, 0.2, 0.3],
            lambda p, c: mezclar(poisson_bivariante(p.lh, p.la, c), p.p_mercado, PESO), None),
        "P(X) con peso propio del modelo (0 = cuotas)": (
            [0.0, 0.25, 0.5, 0.75, 1.0], lambda p, w: mezcla_x_mercado(p, w), None),
        "Recalibrar P(X): logit' = a + b·logit": (
            [(a, b) for b in (1.0, 1.25, 1.5, 1.75, 2.0) for a in (-0.1, 0.0, 0.1, 0.2)],
            # logit' = logit(0,25) + b·(logit P(X) − logit(0,25)) + a: b > 1 separa más los partidos
            # alrededor de 25% (la pendiente de calibración medida es 1,4–1,7); a desplaza la media
            lambda p, t: recalibrar_px(matriz_base(p, PESO), t[0] - (t[1] - 1) * logit(0.25), t[1]), None),
        "Umbral: empate si P(X) ≥ t": (
            [0.27, 0.28, 0.29, 0.30, 0.31, 0.32, 0.33, 1.0], base,
            lambda p, m, t: (max(((k, k) for k in range(3)), key=lambda s: _T[_PICKS.index(s)] @ m.ravel())
                             if prob_1x2(m)[1] >= t else mejor(m))),
        "Bonus a empates: empate si le faltan ≤ δ puntos esperados": (
            [0.0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.15], base, lambda p, m, d: mejor(m, d)),
    }


def fmt_t(t) -> str:
    return str(t).replace(", ", "; ").replace(".", ",")


def ll_marcador(preds, fmat):
    return -np.mean([math.log(max(fmat(p)[p.real], 1e-12)) for p in preds])


def main():
    todos = [p for p in preds_laliga() if p.p_mercado]
    t24 = [p for p in todos if p.temporada == "2024/25"]
    sel = [p for p in todos if p.temporada == "2025/26"]
    ev = [p for p in todos if p.temporada == "2026/27"]
    fuera = t24 + ev  # todo lo que no se usa para elegir
    fbase = lambda p: matriz_base(p, PESO)
    pick_base = lambda p, m: mejor(m)
    # comprobación: el mejor vectorizado coincide con frp.kicktipp
    assert all(mejor(fbase(p)) == mejor_pronostico(fbase(p))[0] for p in todos[:120])

    print("# Correcciones candidatas (LaLiga, mezcla 0,5 como base)\n")
    print(CABECERA)
    for nombre, ps in (("Base 2024/25", t24), ("Base 2025/26", sel), ("Base 2026/27", ev)):
        print(fila(nombre, medir(ps, fbase, pick_base)))
    print(f"\nLog-loss del marcador exacto (base): 2025/26 {ll_marcador(sel, fbase):.4f}, 2026/27 {ll_marcador(ev, fbase):.4f}")
    pb = {id(x): puntos_por_partido(x, fbase, pick_base) for x in (ev, t24, fuera)}

    resumen = []
    for nombre, (rejilla, fm, fp) in variantes().items():
        print(f"\n## {nombre}\n\nSelección en 2025/26 (ll marcador = log-loss del marcador exacto):\n")
        print(CABECERA.replace("Variante", "Parámetro") + " ll marcador |")
        res = {}
        for t in rejilla:
            fmat = lambda p, t=t: fm(p, t)
            fpick = (lambda p, m, t=t: fp(p, m, t)) if fp else pick_base
            r = medir(sel, fmat, fpick)
            res[t] = (r, ll_marcador(sel, fmat))
            print(fila(fmt_t(t), r) + f" {res[t][1]:.4f} |".replace(".", ","))
        criterios = [("puntos", lambda t: (round(res[t][0].pts, 9), -res[t][0].logloss))]
        if fp is None:  # las reglas de elección no cambian las probabilidades: solo se eligen por puntos
            criterios.append(("ll marcador", lambda t: -res[t][1]))
        for crit, clave in criterios:
            mejor_t = max(rejilla, key=clave)
            fmat = lambda p, t=mejor_t: fm(p, t)
            fpick = (lambda p, m, t=mejor_t: fp(p, m, t)) if fp else pick_base
            r_ev, r_24 = medir(ev, fmat, fpick), medir(t24, fmat, fpick)
            d_ev = bootstrap_dif(puntos_por_partido(ev, fmat, fpick), pb[id(ev)])
            d_24 = bootstrap_dif(puntos_por_partido(t24, fmat, fpick), pb[id(t24)])
            d_f = bootstrap_dif(puntos_por_partido(fuera, fmat, fpick), pb[id(fuera)])
            print(f"\nElegido por {crit}: {fmt_t(mejor_t)}. Fuera de muestra:\n")
            print(CABECERA)
            print(fila("2026/27", r_ev))
            print(fila("2024/25", r_24))
            print(f"\nΔ puntos/partido frente a la base: 2026/27 {d_ev[0]:+.3f} [{d_ev[1]:+.3f}, {d_ev[2]:+.3f}]; "
                  f"2024/25 {d_24[0]:+.3f} [{d_24[1]:+.3f}, {d_24[2]:+.3f}]; juntas {d_f[0]:+.3f} [{d_f[1]:+.3f}, {d_f[2]:+.3f}]. "
                  f"ll marcador 2026/27 {ll_marcador(ev, fmat):.4f} (base {ll_marcador(ev, fbase):.4f})")
            resumen.append((f"{nombre} [{crit}]", mejor_t, res[mejor_t][0], r_ev, d_ev, d_24, d_f,
                            ll_marcador(fuera, fmat)))

    rb, rs = medir(ev, fbase, pick_base), medir(sel, fbase, pick_base)
    print("\n# Resumen\n")
    print("Parámetro elegido en 2025/26 por el criterio entre corchetes. Δ = diferencia de puntos/partido frente a la "
          "base con IC bootstrap del 95%. «Fuera» = 2024/25 + 2026/27 (521 partidos, ninguno usado para elegir).\n")
    print("| Variante [criterio] | Parámetro | Pts 25/26 | Pts 26/27 | Δ 26/27 | Δ 24/25 | Δ fuera (521) | 1X2 26/27 | "
          "Exactos 26/27 | Pone empate 26/27 | ll marcador fuera |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    print(f"| Base (mezcla 0,5) | – | {rs.pts:.3f} | {rb.pts:.3f} | – | – | – | {rb.acierto:.1%} | {rb.exactos:.1%} | "
          f"{rb.pone_empate:.1%} | {ll_marcador(fuera, fbase):.4f} |".replace(".", ","))
    ic = lambda d: f"{d[0]:+.3f} [{d[1]:+.2f}, {d[2]:+.2f}]"
    for nombre, t, r_s, r_e, de, d24, df, llf in resumen:
        print(f"| {nombre} | @@ | {r_s.pts:.3f} | {r_e.pts:.3f} | {ic(de)} | {ic(d24)} | {ic(df)} | {r_e.acierto:.1%} | "
              f"{r_e.exactos:.1%} | {r_e.pone_empate:.1%} | {llf:.4f} |".replace(".", ",").replace("@@", fmt_t(t)))


if __name__ == "__main__":
    main()
