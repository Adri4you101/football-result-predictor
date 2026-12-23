"""Big favourites (Madrid, Barça, Man City…): do they win by more than the model thinks, and would 2-0 / 3-1 / 3-0
pay more than the production pick? (Adrián, 2026-12-23)

Same data and model as compare.py (each match predicted only from its own pre-match 1X2 + over/under 2.5 odds).
Appends a section to docs/research/SCORELINES.md.

Usage: .venv/bin/python -m experiments.scorelines.favourites
"""
from collections import Counter
from pathlib import Path

import numpy as np

from frp.kicktipp import best_prediction, points
from frp.model.market import implied_probs, market_goals_matrix
from frp.sources.couk import load_matches

RAW = Path("data/raw")
OUT = Path("docs/research/SCORELINES.md")
BANDS = ((0.55, 0.65), (0.65, 0.75), (0.75, 1.01))
rng = np.random.default_rng(3)
I, J = np.indices((11, 11))


def ci(d):
    n = len(d)
    b = [d[rng.integers(0, n, n)].mean() for _ in range(2000)]
    lo, hi = np.percentile(b, [2.5, 97.5])
    return f"{d.mean():+.3f} [{lo:+.3f}; {hi:+.3f}]"


rows = []
for league, paths, norm in (("LaLiga", sorted(RAW.glob("SP1_*.csv")), None),
                            ("Premier", sorted((RAW / "europe").glob("E0_*.csv")), str.strip)):
    df = load_matches(paths) if norm is None else load_matches(paths, normalizer=norm)
    for f in df.itertuples():
        p = implied_probs(f.odds_1, f.odds_x, f.odds_2)
        if p is None or not (f.odds_over25 > 1 and f.odds_under25 > 1):
            continue
        po = (1 / f.odds_over25) / (1 / f.odds_over25 + 1 / f.odds_under25)
        m = market_goals_matrix(p, po)
        if m is None:
            continue
        home_fav = p[0] >= p[2]
        fav_p = max(p[0], p[2])
        a = (int(f.home_goals), int(f.away_goals))
        # everything from the favourite's side: margin > 0 = favourite won by that much
        margin = (a[0] - a[1]) if home_fav else (a[1] - a[0])
        diff = (I - J) if home_fav else (J - I)
        best = best_prediction(m)[0]
        fav = (lambda s: s) if home_fav else (lambda s: (s[1], s[0]))  # (fav goals, other goals) -> (home, away)
        picks = {"production": best, "2-0": fav((2, 0)), "3-1": fav((3, 1)), "3-0": fav((3, 0)), "2-1": fav((2, 1)),
                 "1-0": fav((1, 0))}
        rows.append(dict(league=league, fav_p=fav_p, margin=margin, actual=a, m=m, diff=diff,
                         best_fav=(best if home_fav else (best[1], best[0])),
                         pts={k: points(v, a) for k, v in picks.items()}))

lines = ["", "## Big favourites: winning margin and bolder picks", "",
         "Generated with `experiments/scorelines/favourites.py`. Matches grouped by the favourite's win probability "
         "(from the odds). \"Predicted\" = what the production model expected; \"actual\" = what happened. "
         "Points: the production pick against always picking that score for the favourite (Δ, paired 95% CI).", ""]
for league in ("LaLiga", "Premier", "both"):
    lines += [f"### {league}", "",
              "| Favourite's win probability | Matches | Wins by 1 (pred → actual) | Wins by 2 | Wins by 3+ | Production picks (favourite first) | Production pts | 1-0 | 2-1 | 2-0 | 3-1 | 3-0 |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for lo, hi in BANDS:
        sub = [r for r in rows if (league == "both" or r["league"] == league) and lo <= r["fav_p"] < hi]
        if len(sub) < 20:
            continue
        def share(cond_pred, cond_act):
            return f"{np.mean([r['m'][cond_pred(r['diff'])].sum() for r in sub]):.0%} → {np.mean([cond_act(r['margin']) for r in sub]):.0%}"
        top = ", ".join(f"{a}-{b} {c / len(sub):.0%}" for (a, b), c in Counter(r["best_fav"] for r in sub).most_common(3))
        prod = np.array([r["pts"]["production"] for r in sub], float)
        alts = [ci(np.array([r["pts"][k] for r in sub], float) - prod) for k in ("1-0", "2-1", "2-0", "3-1", "3-0")]
        lines.append(f"| {lo:.0%}–{min(hi, 1):.0%} | {len(sub)} | {share(lambda d: d == 1, lambda x: x == 1)} | "
                     f"{share(lambda d: d == 2, lambda x: x == 2)} | {share(lambda d: d >= 3, lambda x: x >= 3)} | {top} | "
                     f"{prod.mean():.2f} | " + " | ".join(alts) + " |")
    lines.append("")
with OUT.open("a") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines))
