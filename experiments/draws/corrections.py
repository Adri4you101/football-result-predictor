"""3. Candidate corrections for draws, evaluated with the temporal backtest.

Protocol (like `cmd_backtest`): each variant's parameter is chosen in 2025/26 (points/match; tie-break
log-loss) and measured out of sample in 2026/27. 2024/25 isn't used for choosing either: it's a second
out-of-sample check. Differences against the base with a 95% bootstrap interval (paired by match).

Usage: .venv/bin/python experiments/draws/corrections.py
"""
import math

import numpy as np
from scipy.stats import poisson

from common import HEADER, WEIGHT, base_matrix, bootstrap_diff, laliga_preds, measure, points_per_match, row
from frp.kicktipp import best_prediction, points
from frp.model.dixon_coles import matrix
from frp.model.market import blend, prob_1x2

N = 11
MAXG = 5
_PICKS = [(i, j) for i in range(MAXG + 1) for j in range(MAXG + 1)]
_T = np.array([[[points(pk, (i, j)) for j in range(N)] for i in range(N)] for pk in _PICKS], dtype=float).reshape(len(_PICKS), -1)
_DIAG = np.eye(N, dtype=bool)


def best(m: np.ndarray, draw_bonus: float = 0.0):
    """Same as kicktipp.best_prediction (same tie-break), vectorised; `draw_bonus` adds fictitious
    points to draw predictions (threshold rule on the expected-points shortfall)."""
    ep = np.round(_T @ m.ravel(), 9)
    if draw_bonus:
        ep = ep + draw_bonus * np.array([i == j for i, j in _PICKS])
    key = min(range(len(_PICKS)), key=lambda k: (-ep[k], -round(float(m[_PICKS[k]]), 12), sum(_PICKS[k]), _PICKS[k][0]))
    return _PICKS[key]


# ---------- matrix transformations ----------

def inflate_diagonal(m, k):
    """Diagonal-inflated (Karlis-Ntzoufras with D ∝ current diagonal): multiplies draws by k."""
    m = m.copy()
    m[_DIAG] *= k
    return m / m.sum()


def inflate_00_11(m, k00, k11):
    m = m.copy()
    m[0, 0] *= k00
    m[1, 1] *= k11
    return m / m.sum()


def move_00_to_11(m, f):
    m = m.copy()
    moved = f * m[0, 0]
    m[0, 0] -= moved
    m[1, 1] += moved
    return m


def set_px(m, px):
    """Sets P(X) = px keeping the shape within each block and the home/away split."""
    p1, x, p2 = prob_1x2(m)
    i, j = np.indices(m.shape)
    out = m.copy()
    out[i == j] *= px / x
    out[i > j] *= (1 - px) / (p1 + p2)
    out[i < j] *= (1 - px) / (p1 + p2)
    return out / out.sum()


def market_x_blend(p, weight_x):
    """Like the 0.5 blend but P(X) with its own model weight (0 = the market's P(X))."""
    m = base_matrix(p, WEIGHT)
    if not p.p_market:
        return m
    px_mod = prob_1x2(matrix(p.lh, p.la, p.rho))[1]
    return set_px(m, weight_x * px_mod + (1 - weight_x) * p.p_market[1])


def logit(x):
    return math.log(x / (1 - x))


def recalibrate_px(m, a, b):
    """logit P'(X) = a + b·logit P(X)."""
    px = prob_1x2(m)[1]
    return set_px(m, 1 / (1 + math.exp(-(a + b * logit(px)))))


def bivariate_poisson(lh, la, c, n=N):
    """Bivariate Poisson (Karlis-Ntzoufras 2003) with covariance λ3 = c·min(λh, λa); means λh and λa."""
    l3 = c * min(lh, la)
    l1, l2 = lh - l3, la - l3
    g = np.arange(n)
    p1, p2, p3 = poisson.pmf(g, l1), poisson.pmf(g, l2), poisson.pmf(g, l3)
    m = np.zeros((n, n))
    for k in range(n):
        m[k:, k:] += p3[k] * np.outer(p1[: n - k], p2[: n - k])
    return m / m.sum()


# ---------- variants: name -> (grid, fmat(p, θ), fpick(p, m, θ) | None) ----------

def variants():
    base = lambda p, t: base_matrix(p, WEIGHT)
    return {
        "Inflate diagonal ×k": ([1.0, 1.05, 1.1, 1.15, 1.2, 1.25, 1.3, 1.4, 1.5],
                                lambda p, k: inflate_diagonal(base_matrix(p, WEIGHT), k), None),
        "Inflate 0-0 and 1-1 separately (k00, k11)": (
            [(a, b) for a in (0.6, 0.7, 0.8, 0.9, 1.0) for b in (1.0, 1.1, 1.2, 1.3, 1.4)],
            lambda p, t: inflate_00_11(base_matrix(p, WEIGHT), *t), None),
        "Inflate only 1-1 ×k11": ([1.0, 1.1, 1.2, 1.3, 1.4, 1.5],
                                  lambda p, k: inflate_00_11(base_matrix(p, WEIGHT), 1.0, k), None),
        "Move mass from 0-0 to 1-1 (fraction f; same P(X))": (
            [0.0, 0.1, 0.2, 0.3, 0.4, 0.5], lambda p, f: move_00_to_11(base_matrix(p, WEIGHT), f), None),
        "Fixed rho": ([-0.15, -0.10, -0.05, 0.0, 0.05, 0.10],
                      lambda p, r: base_matrix(p, WEIGHT, rho=r), None),
        "Bivariate Poisson λ3 = c·min(λ)": (
            [0.0, 0.05, 0.1, 0.15, 0.2, 0.3],
            lambda p, c: blend(bivariate_poisson(p.lh, p.la, c), p.p_market, WEIGHT), None),
        "P(X) with its own model weight (0 = odds)": (
            [0.0, 0.25, 0.5, 0.75, 1.0], lambda p, w: market_x_blend(p, w), None),
        "Recalibrate P(X): logit' = a + b·logit": (
            [(a, b) for b in (1.0, 1.25, 1.5, 1.75, 2.0) for a in (-0.1, 0.0, 0.1, 0.2)],
            # logit' = logit(0.25) + b·(logit P(X) − logit(0.25)) + a: b > 1 spreads matches further apart
            # around 25% (the measured calibration slope is 1.4–1.7); a shifts the mean
            lambda p, t: recalibrate_px(base_matrix(p, WEIGHT), t[0] - (t[1] - 1) * logit(0.25), t[1]), None),
        "Threshold: draw if P(X) ≥ t": (
            [0.27, 0.28, 0.29, 0.30, 0.31, 0.32, 0.33, 1.0], base,
            lambda p, m, t: (max(((k, k) for k in range(3)), key=lambda s: _T[_PICKS.index(s)] @ m.ravel())
                             if prob_1x2(m)[1] >= t else best(m))),
        "Draw bonus: draw if it's ≤ δ expected points behind": (
            [0.0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.15], base, lambda p, m, d: best(m, d)),
    }


def fmt_t(t) -> str:
    return str(t).replace(", ", "; ")


def score_ll(preds, fmat):
    return -np.mean([math.log(max(fmat(p)[p.actual], 1e-12)) for p in preds])


def main():
    everything = [p for p in laliga_preds() if p.p_market]
    t24 = [p for p in everything if p.season == "2024/25"]
    sel = [p for p in everything if p.season == "2025/26"]
    ev = [p for p in everything if p.season == "2026/27"]
    outside = t24 + ev  # everything not used for choosing
    fbase = lambda p: base_matrix(p, WEIGHT)
    pick_base = lambda p, m: best(m)
    # check: the vectorised best matches frp.kicktipp
    assert all(best(fbase(p)) == best_prediction(fbase(p))[0] for p in everything[:120])

    print("# Candidate corrections (LaLiga, 0.5 blend as base)\n")
    print(HEADER)
    for name, ps in (("Base 2024/25", t24), ("Base 2025/26", sel), ("Base 2026/27", ev)):
        print(row(name, measure(ps, fbase, pick_base)))
    print(f"\nExact-score log-loss (base): 2025/26 {score_ll(sel, fbase):.4f}, 2026/27 {score_ll(ev, fbase):.4f}")
    pb = {id(x): points_per_match(x, fbase, pick_base) for x in (ev, t24, outside)}

    summary = []
    for name, (grid, fm, fp) in variants().items():
        print(f"\n## {name}\n\nSelection in 2025/26 (score ll = exact-score log-loss):\n")
        print(HEADER.replace("Variant", "Parameter") + " score ll |")
        res = {}
        for t in grid:
            fmat = lambda p, t=t: fm(p, t)
            fpick = (lambda p, m, t=t: fp(p, m, t)) if fp else pick_base
            r = measure(sel, fmat, fpick)
            res[t] = (r, score_ll(sel, fmat))
            print(row(fmt_t(t), r) + f" {res[t][1]:.4f} |")
        criteria = [("points", lambda t: (round(res[t][0].pts, 9), -res[t][0].logloss))]
        if fp is None:  # picking rules don't change the probabilities: they're only chosen by points
            criteria.append(("score ll", lambda t: -res[t][1]))
        for crit, key in criteria:
            best_t = max(grid, key=key)
            fmat = lambda p, t=best_t: fm(p, t)
            fpick = (lambda p, m, t=best_t: fp(p, m, t)) if fp else pick_base
            r_ev, r_24 = measure(ev, fmat, fpick), measure(t24, fmat, fpick)
            d_ev = bootstrap_diff(points_per_match(ev, fmat, fpick), pb[id(ev)])
            d_24 = bootstrap_diff(points_per_match(t24, fmat, fpick), pb[id(t24)])
            d_f = bootstrap_diff(points_per_match(outside, fmat, fpick), pb[id(outside)])
            print(f"\nChosen by {crit}: {fmt_t(best_t)}. Out of sample:\n")
            print(HEADER)
            print(row("2026/27", r_ev))
            print(row("2024/25", r_24))
            print(f"\nΔ points/match against the base: 2026/27 {d_ev[0]:+.3f} [{d_ev[1]:+.3f}, {d_ev[2]:+.3f}]; "
                  f"2024/25 {d_24[0]:+.3f} [{d_24[1]:+.3f}, {d_24[2]:+.3f}]; together {d_f[0]:+.3f} [{d_f[1]:+.3f}, {d_f[2]:+.3f}]. "
                  f"score ll 2026/27 {score_ll(ev, fmat):.4f} (base {score_ll(ev, fbase):.4f})")
            summary.append((f"{name} [{crit}]", best_t, res[best_t][0], r_ev, d_ev, d_24, d_f,
                            score_ll(outside, fmat)))

    rb, rs = measure(ev, fbase, pick_base), measure(sel, fbase, pick_base)
    print("\n# Summary\n")
    print("Parameter chosen in 2025/26 by the criterion in brackets. Δ = points/match difference against the "
          "base with 95% bootstrap CI. \"Outside\" = 2024/25 + 2026/27 (521 matches, none used for choosing).\n")
    print("| Variant [criterion] | Parameter | Pts 25/26 | Pts 26/27 | Δ 26/27 | Δ 24/25 | Δ outside (521) | 1X2 26/27 | "
          "Exact 26/27 | Picks draw 26/27 | Score ll outside |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    print(f"| Base (0.5 blend) | – | {rs.pts:.3f} | {rb.pts:.3f} | – | – | – | {rb.hit:.1%} | {rb.exact:.1%} | "
          f"{rb.picks_draw:.1%} | {score_ll(outside, fbase):.4f} |")
    ci = lambda d: f"{d[0]:+.3f} [{d[1]:+.2f}, {d[2]:+.2f}]"
    for name, t, r_s, r_e, de, d24, df, llf in summary:
        print(f"| {name} | {fmt_t(t)} | {r_s.pts:.3f} | {r_e.pts:.3f} | {ci(de)} | {ci(d24)} | {ci(df)} | {r_e.hit:.1%} | "
              f"{r_e.exact:.1%} | {r_e.picks_draw:.1%} | {llf:.4f} |")


if __name__ == "__main__":
    main()
