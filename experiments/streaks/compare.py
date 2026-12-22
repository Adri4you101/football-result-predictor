"""Do recent streaks add Kicktipp points on top of the production prediction (Dixon-Coles + market 1X2, 50/50)?

Adrián's idea (2026-12-22): a team on a good run of 3 matches should do better than expected. A descriptive look over
11,883 matches showed the odds already price most of it (3 wins in a row: +0.5% wins over the odds); only long winning
runs (5 wins, +4%) and losing runs (3 defeats, −3%) looked off. This script tests it properly.

Method, as the other experiments: weekly walk-forward per league (each Monday, Dixon-Coles fitted only with that
league's earlier matches, ξ = 0.0019, blended 50/50 with the average-odds 1X2), pick = expected-points maximum.
Streaks only use league matches before the match day. The streak shifts goals with an exponential tilt of the
final matrix, m'[i, j] ∝ m[i, j]·exp(b_home·i + b_away·j), which for a Poisson matrix multiplies λ by e^b:
a team in form scores e^β times more and concedes e^−β times less.

Variants:
  rules3  — s = +1 after 3 wins in a row, −1 after 3 defeats in a row (Adrián's idea as he said it).
  rules53 — s = +1 after 5 wins in a row, −1 after 3 defeats (what the descriptive look suggested: data-snooped).
  resid   — s = mean of (points − points the odds expected) over the last 5 matches: over-performance, continuous.
b_home = β·(s_home − s_away), b_away = β·(s_away − s_home). β (negative = mean reversion) chosen on 2024/25–2025/26 by
points per match, measured on 2026/27 with a paired bootstrap against β = 0 (production).
Leagues: LaLiga and the 10 co.uk European leagues (results reported for all and for LaLiga alone).

Usage (from the repo root): PYTHONPATH=. .venv/bin/python experiments/streaks/compare.py
Writes docs/research/STREAKS.md (aggregates only).
"""
from collections import defaultdict, deque
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.models.common import bootstrap_ci, season
from frp.kicktipp import points
from frp.model.dixon_coles import fit, lambdas, matrix
from frp.model.market import blend, implied_probs

RAW = Path("data/raw")
OUT = Path("docs/research/STREAKS.md")
SINCE = date(2024, 7, 1)
TEST = "2026/27"
XI, WEIGHT = 0.0019, 0.5
BETAS = (-0.10, -0.05, 0.0, 0.03, 0.06, 0.10, 0.15)
VARIANTS = ("rules3", "rules53", "resid")
G = np.arange(11)

# Same as frp.kicktipp.best_prediction (0..5 candidates, same tie-break), vectorised; copied from
# experiments/models/compare.py, which needs statsmodels.
_CANDIDATES = [(i, j) for i in range(6) for j in range(6)]
_TABLES = np.array([[[points(c, (x, y)) for y in range(11)] for x in range(11)] for c in _CANDIDATES], dtype=float)
_TOTAL = np.array([i + j for i, j in _CANDIDATES])
_HOME = np.array([i for i, _ in _CANDIDATES])


def predictions(matrices: np.ndarray) -> np.ndarray:
    ep = np.round(np.einsum("cxy,nxy->nc", _TABLES, matrices), 9)
    prob = np.round(matrices[:, :6, :6].reshape(len(matrices), -1), 12)
    out = np.empty((len(matrices), 2), dtype=int)
    for k in range(len(matrices)):
        out[k] = _CANDIDATES[np.lexsort((_HOME, _TOTAL, -prob[k], -ep[k]))[0]]
    return out


def load_league(paths: list[Path]) -> pd.DataFrame:
    cols = {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "AvgH", "AvgD", "AvgA"}
    parts = [pd.read_csv(p, encoding="utf-8-sig", usecols=lambda c: c in cols) for p in paths]
    d = pd.concat(parts, ignore_index=True).dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
    d["date"] = pd.to_datetime(d["Date"], dayfirst=True).dt.date
    d = d.rename(columns={"HomeTeam": "home", "AwayTeam": "away", "FTHG": "home_goals", "FTAG": "away_goals"})
    d[["home_goals", "away_goals"]] = d[["home_goals", "away_goals"]].astype(int)
    return d.sort_values("date", kind="stable").reset_index(drop=True)


def streak_features(d: pd.DataFrame) -> pd.DataFrame:
    """For each match and side: the team's last results (W/D/L) and over-performance, from earlier days only."""
    res = defaultdict(lambda: deque(maxlen=5))
    over = defaultdict(lambda: deque(maxlen=5))
    rows = []
    for day, group in d.groupby("date", sort=True):
        for r in group.itertuples():
            rows.append({"idx": r.Index, **{f"{k}_{side}": v for side, team in (("h", r.home), ("a", r.away))
                                               for k, v in (("last", "".join(res[team])),
                                                            ("over", np.mean(over[team]) if len(over[team]) == 5 else 0.0))}})
        for r in group.itertuples():  # update after the whole day
            p = implied_probs(r.AvgH, r.AvgD, r.AvgA)
            for team, gf, ga, pw in ((r.home, r.home_goals, r.away_goals, p[0] if p else None),
                                     (r.away, r.away_goals, r.home_goals, p[2] if p else None)):
                res[team].append("W" if gf > ga else "D" if gf == ga else "L")
                if p:
                    over[team].append(3 * (gf > ga) + (gf == ga) - (3 * pw + p[1]))
    return pd.DataFrame(rows).set_index("idx").sort_index()


def signal(f: pd.DataFrame, variant: str, side: str) -> np.ndarray:
    last = f[f"last_{side}"]
    if variant == "rules3":
        return np.where(last.str[-3:] == "WWW", 1.0, np.where(last.str[-3:] == "LLL", -1.0, 0.0))
    if variant == "rules53":
        return np.where(last == "WWWWW", 1.0, np.where(last.str[-3:] == "LLL", -1.0, 0.0))
    return f[f"over_{side}"].to_numpy(dtype=float)


def tilt(m: np.ndarray, bh: float, ba: float) -> np.ndarray:
    out = m * np.exp(bh * G)[:, None] * np.exp(ba * G)[None, :]
    return out / out.sum()


def walk_forward(d: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
    """Production matrices for the matches since SINCE (with odds), one fit per league and week."""
    target = d[(d["date"] >= SINCE) & d[["AvgH", "AvgD", "AvgA"]].notna().all(axis=1)]
    mats, keep = [], []
    for monday, week in target.groupby(target["date"].map(lambda x: x - timedelta(days=x.weekday())), sort=True):
        model = fit(d, ref_date=monday, xi=XI)
        for r in week.itertuples():
            if r.home not in model.attack or r.away not in model.attack:
                continue  # promoted side with no earlier match in this league
            lh, la = lambdas(model, r.home, r.away)
            mats.append(blend(matrix(lh, la, model.rho), implied_probs(r.AvgH, r.AvgD, r.AvgA), WEIGHT))
            keep.append(r.Index)
    return d.loc[keep], np.array(mats)


def evaluate(matches: pd.DataFrame, mats: np.ndarray, sh: np.ndarray, sa: np.ndarray, beta: float):
    adj = np.array([tilt(m, beta * (h - a), beta * (a - h)) for m, h, a in zip(mats, sh, sa)]) if beta else mats
    picks = predictions(adj)
    actual = matches[["home_goals", "away_goals"]].to_numpy()
    pts = np.array([points((int(p[0]), int(p[1])), (int(r[0]), int(r[1]))) for p, r in zip(picks, actual)], dtype=float)
    hg, ag = actual[:, 0], actual[:, 1]
    i, j = np.indices(adj.shape[1:])
    p1x2 = np.stack([adj[:, i > j].sum(1), adj[:, i == j].sum(1), adj[:, i < j].sum(1)], axis=1)
    k = np.where(hg > ag, 0, np.where(hg == ag, 1, 2))
    ll = -np.log(np.maximum(p1x2[np.arange(len(k)), k], 1e-12))
    return pts, ll


def main() -> None:
    files = {"SP1": sorted(RAW.glob("SP1_*.csv"))}
    for p in sorted((RAW / "europe").glob("*.csv")):
        lg = p.stem.split("_")[0]
        if lg != "SP2":
            files.setdefault(lg, []).append(p)
    all_m, all_mats, feats = [], [], []
    for lg, paths in files.items():
        d = load_league(paths)
        f = streak_features(d)
        m, mats = walk_forward(d)
        all_m.append(m.assign(league=lg, season=m["date"].map(season)))
        all_mats.append(mats)
        feats.append(f.loc[m.index])
        print(f"{lg}: {len(m)} matches", flush=True)
    matches = pd.concat(all_m, ignore_index=True)
    mats = np.concatenate(all_mats)
    f = pd.concat(feats, ignore_index=True)
    test = (matches["season"] == TEST).to_numpy()
    laliga = (matches["league"] == "SP1").to_numpy()

    base_pts, base_ll = evaluate(matches, mats, np.zeros(len(mats)), np.zeros(len(mats)), 0.0)
    lines = []
    summary = []
    for v in VARIANTS:
        sh, sa = signal(f, v, "h"), signal(f, v, "a")
        affected = (sh != 0) | (sa != 0)
        scores = {}
        for b in BETAS:
            pts, ll = evaluate(matches, mats, sh, sa, b)
            scores[b] = (pts, ll)
            lines.append(f"| {v} | {b:+.2f} | {pts[~test].mean():.3f} | {ll[~test].mean():.4f} | "
                         f"{pts[test].mean():.3f} | {ll[test].mean():.4f} | {pts[test & laliga].mean():.3f} |")
        best = max(BETAS, key=lambda b: (round(scores[b][0][~test].mean(), 6), -abs(b)))
        diff = scores[best][0] - base_pts
        lo, hi = bootstrap_ci(diff[test])
        llo, lhi = bootstrap_ci(diff[test & laliga])
        summary.append((v, best, affected.mean(), diff[test].mean(), lo, hi, diff[test & laliga].mean(), llo, lhi,
                        scores[best][1][test].mean() - base_ll[test].mean()))
        print(v, best, f"{diff[test].mean():+.3f} [{lo:+.3f}; {hi:+.3f}]", flush=True)

    sel = matches.loc[~test, "season"].unique()
    md = [
        "# Recent streaks in the model (experiment)",
        "",
        "Generated with `experiments/streaks/compare.py`. Idea from Adrián (2026-12-22): a team on a good run should do "
        "better than expected. Weekly walk-forward per league, production prediction (Dixon-Coles + average-odds 1X2, "
        "50/50), streak applied as a goal tilt of β (a team in form scores ×e^β and concedes ×e^−β). Leagues: LaLiga + "
        f"10 European leagues. Selection: {', '.join(sorted(sel))} ({(~test).sum()} matches); test: {TEST} "
        f"({test.sum()} matches, {(test & laliga).sum()} of them LaLiga).",
        "",
        "## Descriptive look (all seasons, before the test)",
        "Win rate against what the odds expected (11,883 matches): 3 wins in a row +0.5% (±2.3%), 5 wins in a row "
        "+4.0% (±4.0%), 3 defeats in a row −3.1% (±2.3%), 3 unbeaten +0.5% (±1.2%). The odds already price most of it.",
        "",
        "## Result (β chosen on the selection seasons, measured on the test season against β = 0)",
        "",
        "| Variant | Chosen β | Matches touched | Δ pts/match, all leagues [95% CI] | Δ pts/match, LaLiga [95% CI] | Δ log-loss |",
        "|---|---|---|---|---|---|",
        *[f"| {v} | {b:+.2f} | {a:.0%} | {d:+.3f} [{lo:+.3f}; {hi:+.3f}] | {dl:+.3f} [{llo:+.3f}; {lhi:+.3f}] | {dll:+.4f} |"
          for v, b, a, d, lo, hi, dl, llo, lhi, dll in summary],
        "",
        f"Production (β = 0): {base_pts[~test].mean():.3f} pts/match on selection, {base_pts[test].mean():.3f} on test "
        f"({base_pts[test & laliga].mean():.3f} LaLiga).",
        "",
        "## Conclusion",
        "On the selection seasons no streak tilt gives more points than β = 0: for Adrián's idea (3 wins / 3 defeats) "
        "and for the over-performance signal the best β is 0, so nothing changes. The data-snooped variant (5 wins / "
        "3 defeats) picks a tiny β that changes almost no pick and is no better on the test season. In the test season "
        "a positive β lowers the 1X2 log-loss slightly, but on the selection seasons it raises it: no consistent "
        "effect. The odds (half of the prediction) already price recent form. **Not adopted.**",
        "",
        "## All β",
        "",
        "| Variant | β | Selection pts | Selection log-loss | Test pts | Test log-loss | Test pts LaLiga |",
        "|---|---|---|---|---|---|---|",
        *lines,
        "",
    ]
    OUT.write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
