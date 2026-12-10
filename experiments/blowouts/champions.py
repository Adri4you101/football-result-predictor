"""Does the model fall short on goals/thrashings in the Champions League league phase? (weekly walk-forward)

Measures calibration (total goals, difference ≥3) and the Kicktipp points if the λ are scaled by a factor
(both teams or only the favourite). Usage: .venv/bin/python -m experiments.blowouts.champions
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
FACTORS = (0.9, 1.0, 1.1, 1.2, 1.3, 1.5)

df = training()
df["date"] = pd.to_datetime(df["date"]).dt.date
everything = [p for p in load(ESPN / "Champions") if p.finished and p.start_utc.date() >= SINCE
              and p.round in ROUNDS_WITHOUT_EXTRA_TIME]
rows = []
weeks = {}
for p in everything:
    weeks.setdefault(_monday(p.start_utc.date()), []).append(p)
for monday in sorted(weeks):
    model = fit(df, ref_date=monday, xi=0.0019)
    for p in weeks[monday]:
        lh, la = lambdas(model, p.home, p.away, competition=p.competition, neutral=p.neutral)
        rows.append((monday, lh, la, model.rho, kicktipp_result(p)))

i, j = np.indices((11, 11))
print(f"{len(rows)} league-phase matches since {SINCE}")
for season, filt in (("2024/25", lambda d: d < date(2025, 7, 1)), ("2025/26", lambda d: date(2025, 7, 1) <= d < date(2026, 7, 1)),
                     ("2026/27", lambda d: d >= date(2026, 7, 1)), ("all", lambda d: True)):
    sub = [f for f in rows if filt(f[0])]
    if not sub:
        continue
    m = [adjust_draws(matrix(lh, la, rho), CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR) for _, lh, la, rho, _ in sub]
    actuals = [r for *_, r in sub]
    goals_pred = np.mean([(x * (i + j)).sum() for x in m])
    goals_act = np.mean([a + b for a, b in actuals])
    g3_pred = np.mean([x[np.abs(i - j) >= 3].sum() for x in m])
    g3_act = np.mean([abs(a - b) >= 3 for a, b in actuals])
    print(f"\n{season}: {len(sub)} matches | goals predicted {goals_pred:.2f} actual {goals_act:.2f} | "
          f"P(diff≥3) predicted {g3_pred:.1%} actual {g3_act:.1%}")
    for mode in ("both", "favourite"):
        line = []
        for k in FACTORS:
            pts = []
            for (_, lh, la, rho, actual) in sub:
                if mode == "both":
                    a, b = lh * k, la * k
                else:
                    a, b = (lh * k, la) if lh >= la else (lh, la * k)
                x = adjust_draws(matrix(a, b, rho), CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR)
                pts.append(points(best_prediction(x)[0], actual))
            line.append(f"×{k}: {np.mean(pts):.3f}")
        print(f"  points ({mode}): " + " | ".join(line))

# Pull favourite and underdog further apart without changing the total much: λ_h·r^s, λ_a·r^-s with r = √(λ_h/λ_a)
print("\nFavourite/underdog separation (s): diff≥3 calibration and points, by season")
for s in (0.0, 0.2, 0.4, 0.6, 0.8):
    res = []
    for season, filt in (("24/25", lambda d: d < date(2025, 7, 1)), ("25/26", lambda d: date(2025, 7, 1) <= d < date(2026, 7, 1)),
                         ("26/27", lambda d: d >= date(2026, 7, 1)), ("all", lambda d: True)):
        sub = [f for f in rows if filt(f[0])]
        pts, g3 = [], []
        for (_, lh, la, rho, actual) in sub:
            r = (lh / la) ** 0.5
            x = adjust_draws(matrix(lh * r ** s, la * r ** -s, rho), CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR)
            pts.append(points(best_prediction(x)[0], actual))
            g3.append(x[np.abs(i - j) >= 3].sum())
        res.append(f"{season} {np.mean(pts):.3f} (diff≥3 {np.mean(g3):.1%})")
    print(f"  s={s}: " + " | ".join(res))
