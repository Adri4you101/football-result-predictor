"""Does the "1X2 odds + over/under 2.5" model give more Kicktipp points than production, on many leagues?

The trial model (`frp.model.market.market_goals_matrix`) has no fitted parameters: a Dixon-Coles whose P(1), P(2)
and P(over 2.5) reproduce the average odds. So every match is out of sample for it. Until now it was only measured on
LaLiga (141 test matches, +0.26 pts/match in 2026/27, flat in the earlier seasons). Here: LaLiga + 10 European leagues
since July 2024, weekly walk-forward for production (Dixon-Coles per league, ξ = 0.0019, 50/50 with the 1X2 odds).

Variants: production, trial, and "half": the mean of both matrices (team goal tendencies from Dixon-Coles plus the
market's goal line). Paired bootstrap of the difference with production, per season and pooled.

Usage (from the repo root): PYTHONPATH=. .venv/bin/python experiments/overunder/compare.py
Writes docs/research/OVER_UNDER.md (aggregates only).
"""
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.models.common import bootstrap_ci, season
from experiments.streaks.compare import SINCE, WEIGHT, XI, predictions
from frp.kicktipp import points
from frp.model.dixon_coles import fit, lambdas, matrix
from frp.model.market import blend, implied_probs, market_goals_matrix, prob_over25

RAW = Path("data/raw")
OUT = Path("docs/research/OVER_UNDER.md")
COLS = {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "AvgH", "AvgD", "AvgA", "Avg>2.5", "Avg<2.5"}


def load(paths):
    d = pd.concat([pd.read_csv(p, encoding="utf-8-sig", usecols=lambda c: c in COLS) for p in paths], ignore_index=True)
    d = d.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
    d["date"] = pd.to_datetime(d["Date"], dayfirst=True).dt.date
    d = d.rename(columns={"HomeTeam": "home", "AwayTeam": "away", "FTHG": "home_goals", "FTAG": "away_goals",
                          "Avg>2.5": "over", "Avg<2.5": "under"})
    d[["home_goals", "away_goals"]] = d[["home_goals", "away_goals"]].astype(int)
    return d.sort_values("date", kind="stable").reset_index(drop=True)


def run_league(d):
    ok = d[["AvgH", "AvgD", "AvgA", "over", "under"]].notna().all(axis=1)
    target = d[(d["date"] >= SINCE) & ok]
    rows, prod, trial = [], [], []
    for monday, week in target.groupby(target["date"].map(lambda x: x - timedelta(days=x.weekday())), sort=True):
        model = fit(d, ref_date=monday, xi=XI)
        for r in week.itertuples():
            if r.home not in model.attack or r.away not in model.attack:
                continue
            p = implied_probs(r.AvgH, r.AvgD, r.AvgA)
            t = market_goals_matrix(p, prob_over25(r.over, r.under))
            if p is None or t is None:
                continue
            prod.append(blend(matrix(*lambdas(model, r.home, r.away), model.rho), p, WEIGHT))
            trial.append(t)
            rows.append(r.Index)
    return d.loc[rows], np.array(prod), np.array(trial)


def pts(mats, actual):
    picks = predictions(mats)
    return np.array([points((int(p[0]), int(p[1])), (int(a[0]), int(a[1]))) for p, a in zip(picks, actual)], float)


def main():
    files = {"SP1": sorted(RAW.glob("SP1_*.csv"))}
    for p in sorted((RAW / "europe").glob("*.csv")):
        if p.stem.split("_")[0] != "SP2":
            files.setdefault(p.stem.split("_")[0], []).append(p)
    parts = []
    for lg, paths in files.items():
        d = load(paths)
        m, prod, trial = run_league(d)
        parts.append((m.assign(league=lg, season=m["date"].map(season)), prod, trial))
        print(lg, len(m), flush=True)
    matches = pd.concat([p[0] for p in parts], ignore_index=True)
    prod = np.concatenate([p[1] for p in parts])
    trial = np.concatenate([p[2] for p in parts])
    actual = matches[["home_goals", "away_goals"]].to_numpy()
    variants = {"production": prod, "trial (1X2 + over/under odds)": trial, "half (mean of both)": (prod + trial) / 2}
    scores = {k: pts(v, actual) for k, v in variants.items()}
    groups = {"all leagues, all seasons": np.ones(len(matches), bool), "LaLiga, all seasons": (matches.league == "SP1").to_numpy()}
    for s in sorted(matches.season.unique()):
        groups[f"all leagues, {s}"] = (matches.season == s).to_numpy()
    lines = ["| Group | Matches | Production pts/match | Variant | Δ pts/match [95% CI] |", "|---|---|---|---|---|"]
    for g, mask in groups.items():
        for k in list(variants)[1:]:
            diff = scores[k][mask] - scores["production"][mask]
            lo, hi = bootstrap_ci(diff)
            lines.append(f"| {g} | {mask.sum()} | {scores['production'][mask].mean():.3f} | {k} | "
                         f"{diff.mean():+.3f} [{lo:+.3f}; {hi:+.3f}] |")
    md = ["# Over/under 2.5 odds in the prediction (experiment)", "",
          "Generated with `experiments/overunder/compare.py`. LaLiga + 10 European leagues since July 2024, production "
          "walk-forward against the parameter-free trial model (1X2 + over/under 2.5 average odds) and the mean of both.",
          "", *lines, ""]
    OUT.write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
