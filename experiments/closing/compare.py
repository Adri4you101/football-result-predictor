"""How many Kicktipp points do closing odds give over the odds the app sees days before the match?

co.uk's average odds (AvgH/D/A) are collected on Friday afternoon for weekend matches (Tuesday for midweek ones),
which is roughly when the app predicts. Its closing odds (AvgCH/D/A, Pinnacle PSCH/D/A) are taken just before
kick-off: they already price the confirmed line-ups and late news. If they give clearly more points, the practical
lever is to fill in Kicktipp as late as possible with the app recomputed on fresh odds.

Method, as the other experiments: weekly walk-forward per league since July 2024 (Dixon-Coles fitted only with that
league's earlier matches, ξ = 0.0019), blended 50/50 with the 1X2 odds, pick = expected-points maximum. The same
model is blended with the early odds (production) and with the closing ones. Also the model weight 0.3 with closing
odds (sharper odds may deserve more weight) and Pinnacle's closing odds. Paired bootstrap of the difference with
production, plus exact-score log-likelihood (less noisy than points) and 1X2 log-loss.

Usage (from the repo root): PYTHONPATH=. .venv/bin/python experiments/closing/compare.py
Writes docs/research/CLOSING_ODDS.md (aggregates only).
"""
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.models.common import bootstrap_ci, season
from experiments.streaks.compare import SINCE, WEIGHT, XI, predictions
from frp.kicktipp import points
from frp.model.dixon_coles import fit, lambdas, matrix
from frp.model.market import blend, implied_probs

RAW = Path("data/raw")
OUT = Path("docs/research/CLOSING_ODDS.md")
ODDS = {"open": ("AvgH", "AvgD", "AvgA"), "close": ("AvgCH", "AvgCD", "AvgCA"), "pinnacle": ("PSCH", "PSCD", "PSCA")}
COLS = {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", *[c for v in ODDS.values() for c in v]}


def load(paths):
    d = pd.concat([pd.read_csv(p, encoding="utf-8-sig", usecols=lambda c: c in COLS) for p in paths], ignore_index=True)
    for c in COLS - set(d.columns):
        d[c] = np.nan
    d = d.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
    d["date"] = pd.to_datetime(d["Date"], dayfirst=True).dt.date
    d = d.rename(columns={"HomeTeam": "home", "AwayTeam": "away", "FTHG": "home_goals", "FTAG": "away_goals"})
    d[["home_goals", "away_goals"]] = d[["home_goals", "away_goals"]].astype(int)
    return d.sort_values("date", kind="stable").reset_index(drop=True)


def run_league(d):
    """Matrices per variant for the matches since SINCE that have both early and closing average odds."""
    ok = d[[*ODDS["open"], *ODDS["close"]]].notna().all(axis=1)
    target = d[(d["date"] >= SINCE) & ok]
    rows, out = [], {k: [] for k in ("production (early odds)", "closing odds", "closing odds, model weight 0.3",
                                     "Pinnacle closing odds", "early odds alone", "closing odds alone")}
    for monday, week in target.groupby(target["date"].map(lambda x: x - timedelta(days=x.weekday())), sort=True):
        model = fit(d, ref_date=monday, xi=XI)
        for r in week.itertuples(index=True):
            if r.home not in model.attack or r.away not in model.attack:
                continue
            row = d.loc[r.Index]
            p = {k: implied_probs(*(float(row[c]) for c in cols)) for k, cols in ODDS.items()}
            if p["open"] is None or p["close"] is None:
                continue
            m = matrix(*lambdas(model, r.home, r.away), model.rho)
            out["production (early odds)"].append(blend(m, p["open"], WEIGHT))
            out["closing odds"].append(blend(m, p["close"], WEIGHT))
            out["closing odds, model weight 0.3"].append(blend(m, p["close"], 0.3))
            out["Pinnacle closing odds"].append(blend(m, p["pinnacle"] or p["close"], WEIGHT))
            out["early odds alone"].append(blend(m, p["open"], 0.0))
            out["closing odds alone"].append(blend(m, p["close"], 0.0))
            rows.append(r.Index)
    return d.loc[rows], {k: np.array(v) for k, v in out.items()}


def scores(mats, actual):
    picks = predictions(mats)
    pts = np.array([points((int(p[0]), int(p[1])), (int(a[0]), int(a[1]))) for p, a in zip(picks, actual)], float)
    h, a = np.minimum(actual[:, 0], 10), np.minimum(actual[:, 1], 10)
    loglik = np.log(np.maximum(mats[np.arange(len(mats)), h, a], 1e-12))
    sign = np.sign(actual[:, 0] - actual[:, 1])
    p1x2 = np.stack([np.tril(m, -1).sum() for m in mats]), np.array([np.trace(m) for m in mats]), \
        np.stack([np.triu(m, 1).sum() for m in mats])
    p_res = np.where(sign > 0, p1x2[0], np.where(sign == 0, p1x2[1], p1x2[2]))
    exact = (picks[:, 0] == actual[:, 0]) & (picks[:, 1] == actual[:, 1])
    return {"pts": pts, "loglik": loglik, "logloss": -np.log(np.maximum(p_res, 1e-12)), "exact": exact.astype(float)}


def main():
    files = {"SP1": sorted(RAW.glob("SP1_*.csv"))}
    for p in sorted((RAW / "europe").glob("*.csv")):
        files.setdefault(p.stem.split("_")[0], []).append(p)
    parts = []
    for lg, paths in files.items():
        m, mats = run_league(load(paths))
        parts.append((m.assign(league=lg, season=m["date"].map(season)), mats))
        print(lg, len(m), flush=True)
    matches = pd.concat([p[0] for p in parts], ignore_index=True)
    variants = {k: np.concatenate([p[1][k] for p in parts]) for k in parts[0][1]}
    actual = matches[["home_goals", "away_goals"]].to_numpy()
    s = {k: scores(v, actual) for k, v in variants.items()}
    base = "production (early odds)"
    groups = {"all leagues, all seasons": np.ones(len(matches), bool),
              "LaLiga": (matches.league == "SP1").to_numpy(), "Premier League": (matches.league == "E0").to_numpy()}
    for se in sorted(matches.season.unique()):
        groups[f"all leagues, {se}"] = (matches.season == se).to_numpy()
    lines = ["| Group | Matches | Variant | Pts/match | Δ pts/match vs production [95% CI] | Exact % | "
             "Δ exact-score log-lik [95% CI] | 1X2 log-loss |", "|---|---|---|---|---|---|---|---|"]
    for g, mask in groups.items():
        for k in variants:
            dp = s[k]["pts"][mask] - s[base]["pts"][mask]
            dl = s[k]["loglik"][mask] - s[base]["loglik"][mask]
            ci_p = "—" if k == base else f"{dp.mean():+.3f} [{bootstrap_ci(dp)[0]:+.3f}; {bootstrap_ci(dp)[1]:+.3f}]"
            ci_l = "—" if k == base else f"{dl.mean():+.4f} [{bootstrap_ci(dl)[0]:+.4f}; {bootstrap_ci(dl)[1]:+.4f}]"
            lines.append(f"| {g} | {mask.sum()} | {k} | {s[k]['pts'][mask].mean():.3f} | {ci_p} | "
                         f"{100 * s[k]['exact'][mask].mean():.1f} | {ci_l} | {s[k]['logloss'][mask].mean():.4f} |")
    md = ["# Closing odds against the early odds (experiment)", "",
          "Generated with `experiments/closing/compare.py`. LaLiga, Segunda and 10 European co.uk leagues since July "
          "2024, weekly walk-forward Dixon-Coles blended with the 1X2 odds. \"Early\" = co.uk's average odds collected "
          "on Friday afternoon (Tuesday for midweek), about when the app predicts; \"closing\" = average odds just "
          "before kick-off. Matches with both.", "", *lines, ""]
    OUT.write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
