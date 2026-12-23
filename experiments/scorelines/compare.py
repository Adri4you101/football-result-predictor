"""Why are the picks almost always 1-0 / 2-1 / 1-2? And would bolder scores pay more? (Adrián, 2026-12-23)

Each match is predicted only with its own pre-match odds (1X2 + over/under 2.5, the production "market goals"
model), so there is nothing to fit and no future data. Strategies are compared on the same matches with a paired
bootstrap. Writes docs/research/SCORELINES.md.

Usage: .venv/bin/python -m experiments.scorelines.compare
"""
from collections import Counter
from pathlib import Path

import numpy as np

from frp.kicktipp import best_prediction, expected_points, points
from frp.model.market import implied_probs, market_goals_matrix
from frp.sources.couk import load_matches

RAW = Path("data/raw")
LEAGUES = {"LaLiga": sorted(RAW.glob("SP1_*.csv")), "Premier": sorted((RAW / "europe").glob("E0_*.csv"))}
OUT = Path("docs/research/SCORELINES.md")
rng = np.random.default_rng(7)


def ranked(m, max_goals=5):
    return sorted(((expected_points((i, j), m), (i, j)) for i in range(max_goals + 1) for j in range(max_goals + 1)),
                  reverse=True)


def sign(s):
    return (s[0] > s[1]) - (s[0] < s[1])


def strategies(m):
    best, _ = best_prediction(m)
    r = ranked(m)
    likely = tuple(int(x) for x in np.unravel_index(np.argmax(m[:6, :6]), (6, 6)))
    common = {(1, 0), (2, 1), (0, 1), (1, 2)}
    no_common = next(s for _, s in r if s not in common)
    same_tend = [s for _, s in r if sign(s) == sign(best)]
    margin2 = next((s for s in same_tend if abs(s[0] - s[1]) >= 2), best) if sign(best) else best
    more_goals = next((s for s in same_tend if sum(s) >= sum(best) + 1), best)
    return {"production (max expected points)": best, "most likely score": likely,
            "never 1-0/2-1/0-1/1-2": no_common, "favourite by 2+ (2-0, 3-1…)": margin2,
            "one goal more, same result": more_goals}


rows = []
for league, paths in LEAGUES.items():
    df = load_matches(paths) if league == "LaLiga" else load_matches(paths, normalizer=str.strip)
    for f in df.itertuples():
        p = implied_probs(f.odds_1, f.odds_x, f.odds_2)
        if p is None or not (f.odds_over25 > 1 and f.odds_under25 > 1):
            continue
        po = (1 / f.odds_over25) / (1 / f.odds_over25 + 1 / f.odds_under25)
        m = market_goals_matrix(p, po)
        if m is None:
            continue
        actual = (int(f.home_goals), int(f.away_goals))
        picks = strategies(m)
        rows.append((league, actual, picks, {k: points(v, actual) for k, v in picks.items()}))

names = list(rows[0][2])
lines = ["# Why 1-0 and 2-1? Bolder scores against the production pick", "",
         "Generated with `experiments/scorelines/compare.py`. Every LaLiga and Premier League match since 2023/24 with "
         "average pre-match 1X2 and over/under 2.5 odds (football-data.co.uk), predicted with the production market "
         "model from its own odds only (nothing fitted, no future data). Kicktipp: win 2/3/6, draw 3/6.", ""]
for league in ["LaLiga", "Premier", "both"]:
    sub = [r for r in rows if league == "both" or r[0] == league]
    n = len(sub)
    res = Counter(r[1] for r in sub)
    lines += [f"## {league} ({n} matches)", "",
              "Most frequent real results: " + ", ".join(f"{a}-{b} {c / n:.1%}" for (a, b), c in res.most_common(8)), ""]
    prod = np.array([r[3][names[0]] for r in sub], float)
    lines += ["| Strategy | Pts/match | Δ vs production [95% CI] | Exact | Most common picks |", "|---|---|---|---|---|"]
    for k in names:
        pts = np.array([r[3][k] for r in sub], float)
        d = pts - prod
        boots = [d[rng.integers(0, n, n)].mean() for _ in range(2000)]
        lo, hi = np.percentile(boots, [2.5, 97.5])
        exact = np.mean([r[2][k] == r[1] for r in sub])
        picks = Counter(r[2][k] for r in sub)
        top = ", ".join(f"{a}-{b} {c / n:.0%}" for (a, b), c in picks.most_common(4))
        delta = "–" if k == names[0] else f"{d.mean():+.3f} [{lo:+.3f}; {hi:+.3f}]"
        lines.append(f"| {k} | {pts.mean():.3f} | {delta} | {exact:.1%} | {top} |")
    lines.append("")
OUT.write_text("\n".join(lines) + "\n")
print("\n".join(lines))
