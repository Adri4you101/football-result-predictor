"""4. Impact on Adrián's real predictions: how many points would he have won or lost by applying draw rules
instead of his own prediction? Only prints aggregates (the data is private and not versioned).

Usage: .venv/bin/python experiments/draws/user.py /path/to/my_predictions.csv
"""
import csv
import sys
from datetime import date

from frp.cli import ESPN, history, training
from frp.evaluation import espn_predictions, evaluated_matrix, predictions
from frp.kicktipp import best_prediction, expected_points, points
from frp.model.market import prob_1x2
from frp.sources.espn import load

from common import WEIGHT, sign
from corrections import best

PATH = "data/private/my_predictions.csv"  # relative to the repo root; ignored by git


def pair(s):
    return tuple(map(int, s.split("-")))


def best_draw(m):
    return max(((k, k) for k in range(4)), key=lambda s: expected_points(s, m))


def load_rows(path):
    mine = list(csv.DictReader(open(path)))
    league = {(p.home, p.away): p for p in predictions(history(), since=date(2026, 8, 1))}
    ucl_all = [p for p in load(ESPN / "Champions") if p.start_utc.date() >= date(2026, 9, 1)]
    ucl = {(p.home, p.away): p for p in espn_predictions(training(), ucl_all, since=date(2026, 9, 1))}
    rows, unmatched = [], 0
    for f in mine:
        p = (league if f["competition"] == "LaLiga" else ucl).get((f["home"], f["away"]))
        if p is None or pair(f["result"]) != p.actual:
            unmatched += 1
            continue
        m = evaluated_matrix(p, WEIGHT)
        mg = 9 if p.extra_time else 5
        rows.append(dict(comp=f["competition"], you=pair(f["prediction"]), actual=p.actual, m=m,
                         mod=best_prediction(m, max_goals=mg)[0], px=prob_1x2(m)[1], ko=p.extra_time is not None))
    return rows, unmatched


def main():
    rows, unmatched = load_rows(sys.argv[1] if len(sys.argv) > 1 else PATH)
    print(f"Matched {len(rows)} predictions (unmatched: {unmatched})\n")
    rules = {
        "If the model recommends a draw, pick its draw": lambda x: x["mod"] if sign(x["mod"]) == 0 else x["you"],
        "If draw risk is high (P(X) ≥ 28%), pick the best draw": lambda x: best_draw(x["m"]) if x["px"] >= 0.28 else x["you"],
        "If risk is high (≥ 28%) and the best draw is ≤ 0.08 expected points behind, pick it": (
            lambda x: best(x["m"], 0.08) if x["px"] >= 0.28 and sign(best(x["m"], 0.08)) == 0 else x["you"]),
        "If the best draw is ≤ 0.08 expected points behind, pick it (bonus)": (
            lambda x: best(x["m"], 0.08) if not x["ko"] and sign(best(x["m"], 0.08)) == 0 else x["you"]),
        "His draws with low risk (P(X) < 23%) → the model's score": (
            lambda x: x["mod"] if sign(x["you"]) == 0 and x["px"] < 0.23 else x["you"]),
        "All his draws → the model's score": lambda x: x["mod"] if sign(x["you"]) == 0 else x["you"],
        "Always follow the model": lambda x: x["mod"],
    }
    for comp in ("LaLiga", "Champions"):
        F = [x for x in rows if x["comp"] == comp]
        n = len(F)
        pt = sum(points(x["you"], x["actual"]) for x in F)
        your_draws = [x for x in F if sign(x["you"]) == 0]
        print(f"## {comp}: {n} matches, {pt} points ({pt / n:.2f}/match)\n")
        print(f"- Actual draws: {sum(sign(x['actual']) == 0 for x in F)} ({sum(sign(x['actual']) == 0 for x in F) / n:.0%}); "
              f"Adrián picks a draw {len(your_draws)} times ({len(your_draws) / n:.0%}), gets {sum(sign(x['actual']) == 0 for x in your_draws)} right "
              f"and scores {sum(points(x['you'], x['actual']) for x in your_draws)} points with them "
              f"({sum(points(x['you'], x['actual']) for x in your_draws) / max(len(your_draws), 1):.2f}/prediction); "
              f"the model picks a draw {sum(sign(x['mod']) == 0 for x in F)} times.")
        if your_draws:
            print(f"- Model's mean P(X) in the matches where Adrián picked a draw: {sum(x['px'] for x in your_draws) / len(your_draws):.0%} "
                  f"(overall mean {sum(x['px'] for x in F) / n:.0%}).")
        high = [x for x in F if x["px"] >= 0.28]
        print(f"- Matches with high risk (≥ 28%): {len(high)}; actual draws in them {sum(sign(x['actual']) == 0 for x in high)}; "
              f"Adrián picked a draw in {sum(sign(x['you']) == 0 for x in high)}.\n")
        print("| Rule applied to his predictions | Changes | Points | Δ vs Adrián | Pts/match |")
        print("|---|---|---|---|---|")
        for name, r in rules.items():
            new = [r(x) for x in F]
            p2 = sum(points(a, x["actual"]) for a, x in zip(new, F))
            changes = sum(a != x["you"] for a, x in zip(new, F))
            print(f"| {name} | {changes} | {p2} | {p2 - pt:+d} | {p2 / n:.2f} |")
        print()


if __name__ == "__main__":
    main()
