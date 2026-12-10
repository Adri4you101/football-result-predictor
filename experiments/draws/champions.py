"""5. Champions League, league phase (no extra time: the 90' result is what scores). The joint model
overestimates draws: would deflating the diagonal gain anything? Choose k in 2025/26 and measure in 2026/27
(and 2024/25). Model only: ESPN doesn't keep past odds.

Usage: .venv/bin/python experiments/draws/champions.py
"""
import math

import numpy as np

from common import HEADER, bootstrap_diff, espn_preds, measure, points_per_match, row
from corrections import best, inflate_diagonal
from frp.model.dixon_coles import matrix

LEAGUE_PHASE = ("league-phase", "group-stage")


def main():
    ps = [p for p in espn_preds() if p.competition == "Champions" and p.round in LEAGUE_PHASE]
    by_s = {t: [p for p in ps if p.season == t] for t in ("2024/25", "2025/26", "2026/27")}
    base = lambda p: matrix(p.lh, p.la, p.rho)
    pick = lambda p, m: best(m)
    print(f"# Champions League, league phase ({len(ps)} matches; result at 90' = what scores)\n")
    print(HEADER)
    for t, q in by_s.items():
        print(row(f"Base {t}", measure(q, base, pick)))
    goals = np.mean([sum(p.actual) for p in ps])
    print(f"\nActual goals per match {goals:.2f}; predicted {np.mean([p.lh + p.la for p in ps]):.2f}")
    print("\nChoice of k (×diagonal) in 2025/26:\n")
    print(HEADER.replace("Variant", "k"))
    res = {}
    for k in (0.6, 0.7, 0.8, 0.9, 1.0, 1.1):
        f = lambda p, k=k: inflate_diagonal(base(p), k)
        res[k] = measure(by_s["2025/26"], f, pick)
        ll = -np.mean([math.log(f(p)[p.actual]) for p in by_s["2025/26"]])
        print(row(str(k), res[k]) + f" score ll {ll:.4f}")
    for crit, key in (("points", lambda k: (round(res[k].pts, 9), -res[k].logloss)), ("1X2 log-loss", lambda k: -res[k].logloss)):
        k = max(res, key=key)
        f = lambda p, k=k: inflate_diagonal(base(p), k)
        print(f"\nChosen by {crit}: k = {k}. Out of sample:\n")
        print(HEADER)
        for t in ("2026/27", "2024/25"):
            q = by_s[t]
            print(row(t, measure(q, f, pick)))
            d = bootstrap_diff(points_per_match(q, f, pick), points_per_match(q, base, pick))
            print(f"Δ points/match {t}: {d[0]:+.3f} [{d[1]:+.3f}, {d[2]:+.3f}]")


if __name__ == "__main__":
    main()
