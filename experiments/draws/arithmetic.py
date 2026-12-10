"""2. Expected-points arithmetic: when does a draw maximise expected points?

Usage: .venv/bin/python experiments/draws/arithmetic.py
"""
from collections import Counter

import numpy as np

from common import WEIGHT, base_matrix, laliga_preds, sign
from frp.kicktipp import best_prediction, expected_points
from frp.model.dixon_coles import matrix
from frp.model.market import prob_1x2

RHO = -0.02  # typical rho of the weekly fit (see calibration.py)


def best_draw(m):
    return max(((k, k) for k in range(4)), key=lambda s: expected_points(s, m))


def grid():
    """For given total λ and balances, which score it recommends and how far behind the best draw is."""
    totals = [1.8, 2.2, 2.6, 3.0, 3.4]
    ratios = [1.0, 1.1, 1.2, 1.35, 1.5]  # λ home / λ away
    print("Recommended prediction (and expected-points shortfall of the best draw) by total λ and λ home/λ away, rho = −0.02\n")
    print("| total λ \\ ratio | " + " | ".join(f"{r:.2f}" for r in ratios) + " |")
    print("|---|" + "---|" * len(ratios))
    for t in totals:
        cells = []
        for r in ratios:
            la = t / (1 + r)
            lh = t - la
            m = matrix(lh, la, RHO)
            best, ep = best_prediction(m)
            e = best_draw(m)
            px = prob_1x2(m)[1]
            gap = max(ep - expected_points(e, m), 0.0)
            cells.append(f"{best[0]}-{best[1]} (X {px:.0%}; {e[0]}-{e[1]} −{gap:.2f})")
        print(f"| {t:.1f} | " + " | ".join(cells) + " |")


def theoretical_threshold():
    """Perfectly symmetric match (λ home = λ away): at which λ and P(X) the draw wins."""
    print("\nSymmetric match (λ home = λ away = λ):\n")
    print("| λ each | P(X) | P(1-1) | P(0-0) | Recommended | EP recommended | EP 1-1 | EP 1-0 | EP 2-1 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for lam in (0.6, 0.8, 1.0, 1.2, 1.4, 1.6):
        m = matrix(lam, lam, RHO)
        b, ep = best_prediction(m)
        print(f"| {lam:.1f} | {prob_1x2(m)[1]:.1%} | {m[1, 1]:.1%} | {m[0, 0]:.1%} | {b[0]}-{b[1]} | {ep:.3f} | "
              f"{expected_points((1, 1), m):.3f} | {expected_points((1, 0), m):.3f} | {expected_points((2, 1), m):.3f} |")


def in_real_matches():
    preds = [p for p in laliga_preds() if p.p_market]
    gaps, pxs, cnt = [], [], Counter()
    for p in preds:
        m = base_matrix(p, WEIGHT)
        b, ep = best_prediction(m)
        e = best_draw(m)
        gaps.append(ep - expected_points(e, m))
        pxs.append(prob_1x2(m)[1])
        cnt[b] += 1
    gaps, pxs = np.array(gaps), np.array(pxs)
    print(f"\nLaLiga 2024/25–2026/27, blend 0.5 ({len(preds)} matches):")
    print(f"- Recommends a draw in {np.mean(gaps <= 1e-9):.1%}. Recommended scores: "
          + ", ".join(f"{a}-{b} {c}" for (a, b), c in cnt.most_common(8)))
    for u in (0.02, 0.05, 0.10, 0.20):
        print(f"- The best draw is ≤{u:.2f} expected points behind in {np.mean(gaps <= u):.1%} of matches")
    print(f"- Highest predicted P(X): {pxs.max():.1%}; matches with P(X) ≥ 30%: {np.mean(pxs >= 0.30):.1%}")
    # how much P(X) would be needed? For each match, the factor the diagonal would have to be multiplied by
    # for the draw to be the recommended pick
    fact = []
    for p in preds:
        m0 = base_matrix(p, WEIGHT)
        for k in np.arange(1.0, 2.51, 0.05):
            m = m0.copy()
            m[np.diag_indices_from(m)] *= k
            m /= m.sum()
            if sign(best_prediction(m)[0]) == 0:
                fact.append(k)
                break
        else:
            fact.append(np.inf)
    fact = np.array(fact)
    print("- Diagonal factor needed for the draw to be recommended: "
          + ", ".join(f"≤{k:.2f}: {np.mean(fact <= k + 1e-9):.0%}" for k in (1.0, 1.1, 1.2, 1.3, 1.5)))
    gp = [p for p, g in zip(preds, gaps) if g <= 0.05]
    print(f"- Matches where the draw is ≤0.05 behind: {len(gp)}; actual draws in them {np.mean([sign(p.actual) == 0 for p in gp]):.1%}, "
          f"mean predicted P(X) {np.mean([prob_1x2(base_matrix(p, WEIGHT))[1] for p in gp]):.1%}")


if __name__ == "__main__":
    grid()
    theoretical_threshold()
    in_real_matches()
