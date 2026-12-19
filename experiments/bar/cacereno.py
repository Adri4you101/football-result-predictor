"""Bar pool: which 1X2 rule gets Primera RFEF group 1 right most often? Walk-forward (the model is fitted each week
with earlier matches only). Rules with a parameter choose it on 2025-26 and are measured on 2026-27.
Usage: .venv/bin/python experiments/bar/cacereno.py"""
from datetime import date

import numpy as np

from frp.cli import rfef_data
from frp.evaluation import predictions
from frp.model.market import prob_1x2

_, df = rfef_data()
sign = lambda s: 0 if s[0] > s[1] else 1 if s[0] == s[1] else 2  # noqa: E731
preds = predictions(df, since=date(2025, 10, 13), xi=0.0019)  # 2025-26 starts at the end of August, incomplete
rows = [(p.date, np.array(prob_1x2(p.matrix)), sign(p.actual)) for p in preds]
dates = [p.date for p in preds]
sel = [r for r, d in zip(rows, dates) if d < date(2026, 7, 1)]
test = [r for r, d in zip(rows, dates) if d >= date(2026, 7, 1)]
print(f"matches: selection {len(sel)}, test {len(test)}")
for name, part in (("2025-26", sel), ("2026-27", test)):
    a = np.array([r[2] for r in part])
    print(f"  {name} outcome rates 1/X/2: {np.mean(a == 0):.3f} / {np.mean(a == 1):.3f} / {np.mean(a == 2):.3f}")


def acc(rule, part):
    return np.mean([rule(p) == r for _, p, r in part])


rules = {"model argmax": lambda p: int(np.argmax(p)), "always 1": lambda p: 0}
for name, rule in rules.items():
    print(f"{name:40s} sel {acc(rule, sel):.3f}  test {acc(rule, test):.3f}")

# "1 unless the away side is a clear favourite": P2 - P1 > m
best = max(np.arange(-0.1, 0.41, 0.02), key=lambda m: acc(lambda p: 2 if p[2] - p[0] > m else 0, sel))
print(f"{'1 unless P2-P1 > %.2f' % best:40s} sel {acc(lambda p: 2 if p[2] - p[0] > best else 0, sel):.3f}  "
      f"test {acc(lambda p: 2 if p[2] - p[0] > best else 0, test):.3f}")
# draw boost: add d to P(X) (lower leagues draw more than the model thinks)
best_d = max(np.arange(0, 0.21, 0.01), key=lambda d: acc(lambda p: int(np.argmax(p + [0, d, 0])), sel))
r = lambda p: int(np.argmax(p + [0, best_d, 0]))  # noqa: E731
print(f"{'argmax with P(X)+%.2f' % best_d:40s} sel {acc(r, sel):.3f}  test {acc(r, test):.3f}")
# home boost: add h to P(1)
best_h = max(np.arange(0, 0.31, 0.01), key=lambda h: acc(lambda p: int(np.argmax(p + [h, 0, 0])), sel))
r = lambda p: int(np.argmax(p + [best_h, 0, 0]))  # noqa: E731
print(f"{'argmax with P(1)+%.2f' % best_h:40s} sel {acc(r, sel):.3f}  test {acc(r, test):.3f}")
# both
grid = [(h, d) for h in np.arange(0, 0.31, 0.02) for d in np.arange(0, 0.21, 0.02)]
bh, bd = max(grid, key=lambda g: acc(lambda p: int(np.argmax(p + [g[0], g[1], 0])), sel))
r = lambda p: int(np.argmax(p + [bh, bd, 0]))  # noqa: E731
print(f"{'argmax with P(1)+%.2f, P(X)+%.2f' % (bh, bd):40s} sel {acc(r, sel):.3f}  test {acc(r, test):.3f}")
n = len(test)
print(f"(1 match in the test = {1 / n:.3f}; standard error of an accuracy ≈ {np.sqrt(0.45 * 0.55 / n):.3f})")

# calibration on the test season and sensitivity of the "1 unless the away side is a clear favourite" rule
P = np.array([p for _, p, _ in test])
print(f"\nmean predicted 1/X/2 (2026-27): {P.mean(0).round(3)}")
picks = np.array([int(np.argmax(p)) for p in P])
print(f"model picks 1/X/2: {np.mean(picks == 0):.2f} / {np.mean(picks == 1):.2f} / {np.mean(picks == 2):.2f}")
for m in (0.0, 0.05, 0.10, 0.15, 0.20, 0.30):
    print(f"  1 unless P2-P1 > {m:.2f}: test {acc(lambda p: 2 if p[2] - p[0] > m else 0, test):.3f}")
