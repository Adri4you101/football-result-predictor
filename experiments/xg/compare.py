"""Does training the LaLiga model on xG (or a goals/xG mix) give more Kicktipp points than training on goals?

Same weekly walk-forward as `python -m frp backtest`: each week the model is fitted only with earlier matches;
the pick is the expected-points maximum of the model/market blend (production weight 0.5). The mix α is chosen on
2025/26 and measured on 2026/27 (paired bootstrap against goals). The actual results are always the real goals.
Writes docs/research/XG.md (aggregates only). Needs data/raw/bsd/xg/LaLiga.csv (experiments/xg/download.py).
Usage: python experiments/xg/compare.py"""
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from frp.cli import history
from frp.evaluation import Prediction, _monday, split
from frp.kicktipp import best_prediction, points
from frp.model.dixon_coles import fit, lambdas, matrix
from frp.model.market import blend, implied_probs, prob_1x2
from frp.sources.bsd import similarity

XG = Path("data/raw/bsd/xg/LaLiga.csv")
OUT = Path("docs/research/XG.md")
SINCE, CUTOFF = date(2025, 7, 1), date(2026, 7, 1)
ALPHAS = (1.0, 0.7, 0.5, 0.3, 0.0)  # weight of the real goals in the training target (1 = production)


def with_xg(hist: pd.DataFrame) -> pd.DataFrame:
    """co.uk matches with BSD's xG (same day ±1 and most similar names, as the lineups pairing)."""
    bsd = pd.read_csv(XG)
    bsd["date"] = pd.to_datetime(bsd["date"]).dt.date
    for c in ("xg_home", "xg_away"):  # BSD can send xG as text
        bsd[c] = pd.to_numeric(bsd[c], errors="coerce")
    bsd = bsd.dropna(subset=["xg_home", "xg_away"])
    by_day: dict = {}
    for r in bsd.itertuples():
        by_day.setdefault(r.date, []).append(r)
    xh, xa, est = [], [], []
    for f in hist.itertuples():
        cands = [r for k in (-1, 0, 1) for r in by_day.get(f.date + pd.Timedelta(days=k), [])]
        best = max(cands, key=lambda r: min(similarity(f.home, r.home), similarity(f.away, r.away)), default=None)
        ok = best is not None and min(similarity(f.home, best.home), similarity(f.away, best.away)) >= 0.55
        xh.append(best.xg_home if ok else np.nan)
        xa.append(best.xg_away if ok else np.nan)
        est.append(bool(best.estimated) if ok and best.estimated == best.estimated else None)
    return hist.assign(xg_home=pd.Series(xh, index=hist.index, dtype=float),
                       xg_away=pd.Series(xa, index=hist.index, dtype=float), xg_estimated=est)


def training(df: pd.DataFrame, alpha: float, real_only: bool = False, rescale: bool = False) -> pd.DataFrame:
    has = df["xg_home"].notna() & df["xg_away"].notna()
    if real_only:
        has &= df["xg_estimated"] != True  # noqa: E712
    if rescale:  # xG scaled so that, over each season, it adds up to the goals actually scored
        df = df.copy()
        season = df["date"].map(lambda d: d.year if d.month >= 7 else d.year - 1)
        for side in ("home", "away"):
            ratio = df[has].groupby(season[has])[f"{side}_goals"].sum() / df[has].groupby(season[has])[f"xg_{side}"].sum()
            df.loc[has, f"xg_{side}"] = df.loc[has, f"xg_{side}"] * season[has].map(ratio)
    out = df.astype({"home_goals": float, "away_goals": float})
    out.loc[has, "home_goals"] = alpha * df.loc[has, "home_goals"] + (1 - alpha) * df.loc[has, "xg_home"]
    out.loc[has, "away_goals"] = alpha * df.loc[has, "away_goals"] + (1 - alpha) * df.loc[has, "xg_away"]
    return out


def walk_forward(df: pd.DataFrame, train: pd.DataFrame) -> list[Prediction]:
    out = []
    target = df[df["date"] >= SINCE]
    for monday, week in target.groupby(target["date"].map(_monday), sort=True):
        model = fit(train, ref_date=monday)
        for f in week.itertuples():
            lh, la = lambdas(model, f.home, f.away)
            out.append(Prediction(f.date, f.home, f.away, matrix(lh, la, model.rho),
                                  implied_probs(f.odds_1, f.odds_x, f.odds_2), (int(f.home_goals), int(f.away_goals))))
    return out


def pts(preds, weight=0.5):
    return np.array([points(best_prediction(blend(p.matrix, p.p_market, weight))[0], p.actual) for p in preds], float)


def logloss(preds, weight):
    out = []
    for p in preds:
        pr = prob_1x2(blend(p.matrix, p.p_market, weight))
        k = 0 if p.actual[0] > p.actual[1] else 1 if p.actual[0] == p.actual[1] else 2
        out.append(-np.log(max(pr[k], 1e-9)))
    return float(np.mean(out))


def main() -> None:
    hist = history()
    hist["date"] = pd.to_datetime(hist["date"]).dt.date
    df = with_xg(hist)
    cov = df[df["date"] >= date(2023, 7, 1)]
    covered = cov["xg_home"].notna()
    lines = ["# xG in the LaLiga model (experiment)", "",
             f"Generated with `experiments/xg/compare.py`. BSD per-match xG paired with {int(covered.sum())} of "
             f"{len(cov)} LaLiga matches since 2023/24 ({covered.mean():.0%}); "
             f"{int((cov.loc[covered, 'xg_estimated'] == True).sum())} of them with xG estimated by BSD.",  # noqa: E712
             "",
             "Training target = α·goals + (1−α)·xG (α = 1 is production). Weekly walk-forward; pick = expected-points "
             "maximum of the 50/50 model/market blend; results are always the real goals.", "",
             "| Variant | 2025/26 pts/match | 2026/27 pts/match | 2026/27 log-loss (blend) | 2026/27 pts, model only |",
             "|---|---|---|---|---|"]
    results = {}
    both = cov[covered]
    corr = np.corrcoef(np.r_[both["xg_home"], both["xg_away"]], np.r_[both["home_goals"], both["away_goals"]])[0, 1]
    lines[3:3] = [f"Calibration of BSD's xG: {both['xg_home'].mean():.2f} home and {both['xg_away'].mean():.2f} away per "
                  f"match, against {both['home_goals'].mean():.2f} and {both['away_goals'].mean():.2f} real goals; "
                  f"correlation xG–goals per team and match {corr:.2f}.", ""]
    variants = [(f"α = {a}", a, False, False) for a in ALPHAS] + [
        ("α = 0.5, only BSD's real (not estimated) xG", 0.5, True, False),
        ("α = 0.5, xG rescaled to the season's goals", 0.5, False, True),
        ("α = 0.0, xG rescaled to the season's goals", 0.0, False, True)]
    for name, a, real, rescale in variants:
        preds = walk_forward(df, training(df, a, real, rescale))
        sel, test = split(preds, CUTOFF)
        results[name] = (sel, test)
        lines.append(f"| {name} | {pts(sel).mean():.3f} | {pts(test).mean():.3f} | {logloss(test, 0.5):.4f} | "
                     f"{pts(test, 1.0).mean():.3f} |")
        print(lines[-1])
    chosen = max((n for n, *_ in variants), key=lambda n: pts(results[n][0]).mean())
    base = pts(results["α = 1.0"][1])
    new = pts(results[chosen][1])
    d = new - base
    rng = np.random.default_rng(0)
    boot = [rng.choice(d, len(d)).mean() for _ in range(5000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    lines += ["", f"**Chosen on 2025/26: {chosen}.** Out of sample (2026/27, {len(d)} matches): "
              f"{new.mean():.3f} vs {base.mean():.3f} pts/match with goals, difference {d.mean():+.3f} "
              f"[95% CI {lo:+.3f}; {hi:+.3f}].", ""]
    OUT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines[-3:]))


if __name__ == "__main__":
    main()
