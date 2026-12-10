"""1 and 5. Calibration of P(draw): model, market and blend, by season and by bands. Rho over time.
Champions League and Copa at 90'.

Usage: .venv/bin/python experiments/draws/calibration.py
"""
from collections import Counter, defaultdict

import numpy as np

from common import WEIGHT, base_matrix, espn_preds, laliga_preds, sign
from frp.model.dixon_coles import matrix
from frp.model.market import prob_1x2

BANDS = [0.0, 0.20, 0.23, 0.26, 0.29, 0.32, 1.0]


def pct(x):
    return f"{x:.1%}"


def p_draw(p, weight):
    return prob_1x2(base_matrix(p, weight))[1]


def seasons_table(preds):
    print("| Season | n | Model | Market | Blend 0.5 | Actual | Actual 0-0 | Actual 1-1 | Actual 2-2 |")
    print("|---|---|---|---|---|---|---|---|---|")
    groups = defaultdict(list)
    for p in preds:
        groups[p.season].append(p)
    groups["Total"] = preds
    for t, ps in groups.items():
        mod = np.mean([p_draw(p, 1.0) for p in ps])
        mkt = np.mean([p.p_market[1] for p in ps if p.p_market])
        bl = np.mean([p_draw(p, WEIGHT) for p in ps])
        act = np.mean([sign(p.actual) == 0 for p in ps])
        c = Counter(p.actual for p in ps)
        print(f"| {t} | {len(ps)} | {pct(mod)} | {pct(mkt)} | {pct(bl)} | {pct(act)} | "
              f"{pct(c[(0, 0)] / len(ps))} | {pct(c[(1, 1)] / len(ps))} | {pct(c[(2, 2)] / len(ps))} |")


def scores_table(preds):
    """Mean predicted probability of each specific draw against its actual frequency, by season."""
    print("| Season | 0-0 predicted | 0-0 actual | 1-1 predicted | 1-1 actual | 2-2 predicted | 2-2 actual |")
    print("|---|---|---|---|---|---|---|")
    groups = defaultdict(list)
    for p in preds:
        groups[p.season].append(p)
    groups["Total"] = preds
    for t, ps in groups.items():
        cells = []
        for k in range(3):
            cells += [pct(np.mean([base_matrix(p, WEIGHT)[k, k] for p in ps])), pct(np.mean([p.actual == (k, k) for p in ps]))]
        print(f"| {t} | " + " | ".join(cells) + " |")
    n = len(preds)
    for k in range(2):
        pred = np.mean([base_matrix(p, WEIGHT)[k, k] for p in preds])
        act = np.mean([p.actual == (k, k) for p in preds])
        print(f"\n{k}-{k}: predicted {pct(pred)}, actual {pct(act)}, z = {(act - pred) / np.sqrt(pred * (1 - pred) / n):+.1f}")
    print("\n(Predicted = blend 0.5; the model alone gives almost the same.) Actual frequency in 2023/24 (no prediction, it's the "
          "first training year): 0-0 8.2%, 1-1 13.4%.")


def bands_table(preds, weight, name):
    print(f"\n**{name}**\n")
    print("| P(X) band | n | Mean P(X) | Actual draws | Standard error |")
    print("|---|---|---|---|---|")
    pe = np.array([p_draw(p, weight) if weight is not None else p.p_market[1] for p in preds])
    re = np.array([sign(p.actual) == 0 for p in preds], dtype=float)
    for a, b in zip(BANDS[:-1], BANDS[1:]):
        m = (pe >= a) & (pe < b)
        if m.sum() == 0:
            continue
        f = re[m].mean()
        print(f"| {pct(a)}–{pct(b)} | {m.sum()} | {pct(pe[m].mean())} | {pct(f)} | ±{pct(np.sqrt(f * (1 - f) / m.sum()))} |")
    # calibration slope (linear regression of the outcome on the probability)
    slope = np.polyfit(pe, re, 1)[0]
    print(f"\nMean predicted {pct(pe.mean())}, actual {pct(re.mean())}; calibration slope {slope:.2f} "
          f"(1 = good; >1 = the real differences between matches are larger than the model predicts; <1 = it exaggerates them). Std. dev. of P(X): {pe.std():.3f}.")


def rho_table(preds):
    print("| Season | mean rho | min | max |")
    print("|---|---|---|---|")
    g = defaultdict(list)
    for p in preds:
        g[p.season].append(p.rho)
    for t, r in g.items():
        print(f"| {t} | {np.mean(r):.3f} | {min(r):.3f} | {max(r):.3f} |")


def rho_effect(preds):
    """How much rho adds to P(X): matrix with the fitted rho against rho = 0 (independent Poisson)."""
    with_rho = np.mean([prob_1x2(matrix(p.lh, p.la, p.rho))[1] for p in preds])
    without = np.mean([prob_1x2(matrix(p.lh, p.la, 0.0))[1] for p in preds])
    print(f"Mean P(X) with the fitted rho {pct(with_rho)}; with rho = 0 {pct(without)}.")


LEVELS = (("low", 0.0, 0.23), ("medium", 0.23, 0.28), ("high", 0.28, 1.0))


def risk_table(preds):
    """Proposed "draw risk" for the website: P(X) of the blend in three levels."""
    print("| Level (blend P(X)) | Season | n | % matches | Mean P(X) | Actual draws |")
    print("|---|---|---|---|---|---|")
    for name, a, b in LEVELS:
        for t in ("2024/25", "2025/26", "2026/27", "Total"):
            ps = [p for p in preds if t == "Total" or p.season == t]
            q = [p for p in ps if a <= p_draw(p, WEIGHT) < b]
            print(f"| {name} ({pct(a)}–{pct(b)}) | {t} | {len(q)} | {pct(len(q) / len(ps))} | "
                  f"{pct(np.mean([p_draw(p, WEIGHT) for p in q]))} | {pct(np.mean([sign(p.actual) == 0 for p in q]))} |")


def main():
    league = laliga_preds()
    with_odds = [p for p in league if p.p_market]
    print(f"# LaLiga ({len(league)} matches, {len(with_odds)} with odds)\n")
    print("## Mean predicted P(draw) against actual frequency\n")
    seasons_table(with_odds)
    print("\n## Specific draws (2024/25–2026/27)\n")
    scores_table(with_odds)
    print("\n## Calibration by bands (2024/25–2026/27)")
    bands_table(with_odds, 1.0, "Model alone")
    bands_table(with_odds, None, "Market alone")
    bands_table(with_odds, WEIGHT, "Blend 0.5")
    print("\n## Draw risk in three levels (proposal for the website)\n")
    risk_table(with_odds)
    print("\n## Dixon-Coles rho (weekly fit, LaLiga-only model)\n")
    rho_table(league)
    rho_effect(league)

    espn = espn_preds()
    for comp, filt in (("Champions, league/group phase", lambda p: p.competition == "Champions" and p.round in ("league-phase", "group-stage")),
                       ("Champions, knockouts (at 90')", lambda p: p.competition == "Champions" and p.round not in ("league-phase", "group-stage")),
                       ("Copa from the round of 16 (at 90')", lambda p: p.competition == "Copa")):
        ps = [p for p in espn if filt(p)]
        print(f"\n# {comp}: {len(ps)} matches (joint model, no historical odds)\n")
        print("| Season | n | Model P(X) | Actual |")
        print("|---|---|---|---|")
        g = defaultdict(list)
        for p in ps:
            g[p.season].append(p)
        g["Total"] = ps
        for t, q in g.items():
            print(f"| {t} | {len(q)} | {pct(np.mean([p_draw(p, 1.0) for p in q]))} | "
                  f"{pct(np.mean([sign(p.actual) == 0 for p in q]))} |")
        if len(ps) > 100:
            bands_table(ps, 1.0, f"{comp}: bands (model)")
    rhos = defaultdict(list)
    for p in espn:
        rhos[p.season].append(p.rho)
    print("\nJoint model rho by season: " + ", ".join(f"{t} {np.mean(r):.3f}" for t, r in rhos.items()))


if __name__ == "__main__":
    main()
