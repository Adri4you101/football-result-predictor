"""Do total goals fall short in the Champions League league phase? (weekly walk-forward, no future data)

Usage: .venv/bin/python -m experiments.blowouts.totals
"""
from datetime import date

import numpy as np
import pandas as pd

from frp.cli import ESPN, training
from frp.evaluation import _monday
from frp.kicktipp import best_prediction, points
from frp.model.dixon_coles import fit, lambdas, matrix
from frp.model.knockout import CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR, ROUNDS_WITHOUT_EXTRA_TIME, adjust_draws
from frp.sources.espn import kicktipp_result, load

SINCE = date(2024, 7, 1)
df = training()
df["date"] = pd.to_datetime(df["date"]).dt.date
everything = [p for p in load(ESPN / "Champions") if p.finished and p.start_utc.date() >= SINCE
              and p.round in ROUNDS_WITHOUT_EXTRA_TIME]
weeks = {}
for p in everything:
    weeks.setdefault(_monday(p.start_utc.date()), []).append(p)
rows = []
for monday in sorted(weeks):
    model = fit(df, ref_date=monday, xi=0.0019)
    for p in weeks[monday]:
        lh, la = lambdas(model, p.home, p.away, competition=p.competition, neutral=p.neutral)
        rows.append((monday, lh, la, model.rho, kicktipp_result(p)))

I, J = np.indices((11, 11))
T = I + J
SEASONS = (("24/25", lambda d: d < date(2025, 7, 1)), ("25/26", lambda d: date(2025, 7, 1) <= d < date(2026, 7, 1)),
           ("26/27", lambda d: d >= date(2026, 7, 1)), ("all", lambda d: True))


def mat(lh, la, rho, k=1.0):
    return adjust_draws(matrix(lh * k, la * k, rho), CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR)


print(f"{len(rows)} league-phase matches (Champions League) since {SINCE}\n")
print("1) Calibration (predicted → actual)")
for name, f in SEASONS:
    sub = [x for x in rows if f(x[0])]
    ms = [mat(lh, la, rho) for _, lh, la, rho, _ in sub]
    r = [x[4] for x in sub]
    def comp(pred, actual):
        return f"{np.mean(pred):.2f}→{np.mean(actual):.2f}" if pred[0] > 1 else f"{np.mean(pred):.0%}→{np.mean(actual):.0%}"
    print(f"  {name} ({len(sub)}): goals {comp([(m*T).sum() for m in ms], [a+b for a,b in r])} | "
          f">2.5 {comp([m[T>2].sum() for m in ms], [a+b>2 for a,b in r])} | "
          f">3.5 {comp([m[T>3].sum() for m in ms], [a+b>3 for a,b in r])} | "
          f"≤1 goal {comp([m[T<=1].sum() for m in ms], [a+b<=1 for a,b in r])} | "
          f"both score {comp([m[(I>0)&(J>0)].sum() for m in ms], [a>0 and b>0 for a,b in r])}")

print("\n2) Goals of the recommended score against actual goals")
for name, f in SEASONS:
    sub = [x for x in rows if f(x[0])]
    picks = [best_prediction(mat(lh, la, rho))[0] for _, lh, la, rho, _ in sub]
    print(f"  {name}: recommended {np.mean([a+b for a,b in picks]):.2f} goals, actual {np.mean([a+b for a,b in (x[4] for x in sub)]):.2f}; "
          "most recommended: " + ", ".join(f"{a}-{b} ({n})" for (a, b), n in pd.Series(picks).value_counts().head(4).items()))

print("\n3) Goal factor k (home and away λ ×k): exact-score log-likelihood (higher = better) and points")
for name, f in SEASONS:
    sub = [x for x in rows if f(x[0])]
    line = []
    for k in (1.0, 1.05, 1.1, 1.15, 1.2, 1.3):
        ll = np.mean([np.log(mat(lh, la, rho, k)[min(a, 10), min(b, 10)]) for _, lh, la, rho, (a, b) in sub])
        pts = np.mean([points(best_prediction(mat(lh, la, rho, k))[0], actual) for _, lh, la, rho, actual in sub])
        line.append(f"×{k}: {ll:.3f} / {pts:.2f}")
    print(f"  {name}: " + " | ".join(line))

print("\n4) Factor chosen with earlier seasons, measured on the next one (out of sample)")
ks = np.arange(0.9, 1.41, 0.025)
for train, test in (("24/25", "25/26"), ("24/25+25/26", "26/27")):
    fe = {"24/25": SEASONS[0][1], "24/25+25/26": lambda d: d < date(2026, 7, 1)}[train]
    fp = {"25/26": SEASONS[1][1], "26/27": SEASONS[2][1]}[test]
    sub_e = [x for x in rows if fe(x[0])]
    sub_p = [x for x in rows if fp(x[0])]
    k_ll = max(ks, key=lambda k: np.mean([np.log(mat(lh, la, rho, k)[min(a, 10), min(b, 10)]) for _, lh, la, rho, (a, b) in sub_e]))
    base = [points(best_prediction(mat(lh, la, rho))[0], r) for _, lh, la, rho, r in sub_p]
    with_k = [points(best_prediction(mat(lh, la, rho, k_ll))[0], r) for _, lh, la, rho, r in sub_p]
    d = np.array(with_k) - np.array(base)
    rng = np.random.default_rng(0)
    boot = [rng.choice(d, len(d)).mean() for _ in range(2000)]
    print(f"  k chosen in {train}: ×{k_ll:.3f} → in {test}: {np.mean(base):.3f} → {np.mean(with_k):.3f} pts "
          f"(diff {d.mean():+.3f}, 95% CI [{np.percentile(boot, 2.5):+.3f}; {np.percentile(boot, 97.5):+.3f}])")

print("\n5) Most frequent actual results and the \"add a goal\" alternative to the recommended score")
actuals = pd.Series([x[4] for x in rows]).value_counts()
print("  actual: " + ", ".join(f"{a}-{b} {n/len(rows):.1%}" for (a, b), n in actuals.head(8).items()))
for name, rule in (("recommended", lambda a, b: (a, b)), ("+1 to the winner (2-1→3-1)", lambda a, b: (a + (a > b), b + (b > a))),
                   ("+1 to each (2-1→3-2)", lambda a, b: (a + 1, b + 1))):
    pts = [points(rule(*best_prediction(mat(lh, la, rho))[0]), r) for _, lh, la, rho, r in rows]
    print(f"  {name}: {np.mean(pts):.3f} pts/match")
