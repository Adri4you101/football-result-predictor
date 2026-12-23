"""Adrián's "context" tendencies, measured against the market (2026-12-23).

1. "Scores anyway": some teams score more often than the odds expect (even when they lose), others concede more often.
   Signal for a team, from THIS SEASON's league matches before the match only: mean of (1[scored] − P(scored)) and
   (1[conceded] − P(conceded)), P from the production market matrix (1X2 + over/under 2.5). Also the last 5 only.
2. "Tired after Europe": the team played a Champions / Europa / Conference League match 1-4 days before.

Earlier seasons are only used to check whether the rule "follow this season's tendency" would have paid off, as if
applied every matchday with the data of that day. Each signal tilts the market matrix:
   scoring: P(home scores 0) ×e^(−β·s_home), P(away scores 0) ×e^(−β·s_away), renormalised,
   with s_home = (home's scoring residual + away's conceding residual) / 2, and the same for the away side;
   fatigue: the tired team's goals ×e^(−β) (m[i, j] ∝ m·e^(−β·i) for a tired home side).
β chosen on 2023/24-2025/26 by exact-score log-likelihood, measured on 2026/27 against β = 0 (production).
Also the raw question: is the current-season residual persistent (does it predict the next match's residual)?

Data: football-data.co.uk (LaLiga, Segunda and 11 European leagues, 2023/24-2026/27) and ESPN European dates
(experiments/tendencies/europe_dates.py). Writes docs/research/TENDENCIES.md (aggregates only).
Usage (from the repo root): PYTHONPATH=. .venv/bin/python experiments/tendencies/compare.py
"""
import difflib
import re
from collections import defaultdict
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.models.common import bootstrap_ci, season
from experiments.streaks.compare import predictions
from experiments.tendencies.europe_dates import load as europe_days
from frp.kicktipp import points
from frp.model.market import implied_probs, market_goals_matrix, prob_over25
from frp.teams import normalize
from frp.teams_europe import ESPN_TO_COUK

RAW = Path("data/raw")
OUT = Path("docs/research/TENDENCIES.md")
TEST = "2026/27"
MIN_MATCHES = 5
I, J = np.indices((11, 11))
COLS = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "AvgH", "AvgD", "AvgA", "Avg>2.5", "Avg<2.5"]


def load() -> pd.DataFrame:
    paths = sorted(RAW.glob("SP1_*.csv")) + sorted((RAW / "europe").glob("*.csv"))
    parts = []
    for p in paths:
        d = pd.read_csv(p, encoding="utf-8-sig", usecols=lambda c: c in COLS)
        d["league"] = p.stem.split("_")[0]
        parts.append(d)
    d = pd.concat(parts, ignore_index=True).dropna(subset=COLS)
    d["date"] = pd.to_datetime(d["Date"], dayfirst=True).dt.date
    d["season"] = d["date"].map(season)
    d = d.rename(columns={"HomeTeam": "home", "AwayTeam": "away", "FTHG": "hg", "FTAG": "ag"})
    d[["hg", "ag"]] = d[["hg", "ag"]].astype(int)
    d["home"], d["away"] = d["home"].str.strip(), d["away"].str.strip()
    return d.sort_values("date", kind="stable").reset_index(drop=True)


def market(d: pd.DataFrame) -> list[np.ndarray]:
    cols = [d[c].astype(float).to_numpy() for c in ("AvgH", "AvgD", "AvgA", "Avg>2.5", "Avg<2.5")]
    return [market_goals_matrix(implied_probs(h, x, a), prob_over25(o, u)) for h, x, a, o, u in zip(*cols)]


EXTRA = {"Brighton & Hove Albion": "Brighton", "West Ham United": "West Ham", "Nottingham Forest": "Nott'm Forest",
         "KAA Gent": "Gent", "Racing Genk": "Genk", "Sint-Truidense": "St Truiden", "NEC Nijmegen": "Nijmegen",
         "Stade Rennais": "Rennes", "Heart of Midlothian": "Hearts", "Istanbul Basaksehir": "Buyuksehyr",
         "Vitória de Guimaraes": "Guimaraes"}


def _clean(s: str) -> str:
    s = s.lower()
    s = re.sub(r"\b(fc|cf|ac|sc|afc|fk|sk|bk|if|cd|ud|rc|sv|vfb|vfl|tsg|1\.|as|ss|ssc|club|sporting|real)\b", " ", s)
    return re.sub(r"[^a-z]", "", s)


def map_espn(espn_names: set[str], couk: set[str]) -> dict[str, str]:
    """ESPN European name -> co.uk name of a team in our leagues (hand table first, then a strict similarity)."""
    def norm(x):
        try:
            return normalize(x)
        except Exception:
            return None
    out, cleaned = {}, {_clean(c): c for c in couk}
    canonical = {norm(c): c for c in couk if norm(c)}  # Spanish clubs: co.uk and ESPN names share a canonical one
    for e in espn_names:
        if EXTRA.get(e) in couk:
            out[e] = EXTRA[e]
        elif e in ESPN_TO_COUK and ESPN_TO_COUK[e] in couk:
            out[e] = ESPN_TO_COUK[e]
        elif norm(e) in canonical:
            out[e] = canonical[norm(e)]
        elif e in couk:
            out[e] = e
        else:
            m = difflib.get_close_matches(_clean(e), list(cleaned), n=2, cutoff=0.85)
            if len(m) == 1 or (len(m) == 2 and difflib.SequenceMatcher(None, _clean(e), m[0]).ratio() == 1):
                out[e] = cleaned[m[0]]
    return out


def signals(d: pd.DataFrame, mats: list[np.ndarray]) -> pd.DataFrame:
    """Per match, this season's pre-match scoring / conceding residuals of both teams (all and last 5)."""
    p_hs = np.array([1 - m[0, :].sum() for m in mats])
    p_as = np.array([1 - m[:, 0].sum() for m in mats])
    hist = defaultdict(list)  # (season, team) -> [(scored_res, conceded_res)]
    rows = []
    for k, r in enumerate(d.itertuples(index=False)):
        def sig(team):
            h = hist[(r.season, team)]
            if len(h) < MIN_MATCHES:
                return (np.nan,) * 4
            a, b = np.array(h).T
            return a.mean(), b.mean(), a[-5:].mean(), b[-5:].mean()
        rows.append((*sig(r.home), *sig(r.away)))
        hs, as_ = float(r.hg > 0), float(r.ag > 0)
        hist[(r.season, r.home)].append((hs - p_hs[k], as_ - p_as[k]))
        hist[(r.season, r.away)].append((as_ - p_as[k], hs - p_hs[k]))
    cols = ["h_sc", "h_co", "h_sc5", "h_co5", "a_sc", "a_co", "a_sc5", "a_co5"]
    out = pd.DataFrame(rows, columns=cols)
    out["p_hs"], out["p_as"] = p_hs, p_as
    return out


def fatigue(d: pd.DataFrame) -> pd.DataFrame:
    days = europe_days()
    couk = set(d["home"]) | set(d["away"])
    names = map_espn({t for _, t in days}, couk)
    played = defaultdict(set)
    for day, t in days:
        if t in names:
            played[names[t]].add(day)

    def tired(team, day):
        return any((day - timedelta(days=k)) in played[team] for k in range(1, 5))
    f = pd.DataFrame({"h_tired": [tired(r.home, r.date) for r in d.itertuples()],
                      "a_tired": [tired(r.away, r.date) for r in d.itertuples()]})
    unmapped = sorted({t for _, t in days} - set(names))
    return f, names, unmapped


def tilt_scoring(m, sh, sa, beta):
    m = m.copy()
    m[0, :] *= np.exp(-beta * sh)
    m[:, 0] *= np.exp(-beta * sa)
    return m / m.sum()


def tilt_goals(m, bh, ba):
    m = m * np.exp(bh * I + ba * J)
    return m / m.sum()


def score(mats, d):
    act = d[["hg", "ag"]].to_numpy()
    mats = np.array(mats)
    picks = predictions(mats)
    pts = np.array([points((int(p[0]), int(p[1])), (int(a[0]), int(a[1]))) for p, a in zip(picks, act)], float)
    ll = np.log(np.maximum(mats[np.arange(len(d)), np.minimum(act[:, 0], 10), np.minimum(act[:, 1], 10)], 1e-12))
    return pts, ll


def persistence(d, s):
    """Slope of (this match's scoring residual) on (pre-match signal), with a bootstrap CI."""
    out = {}
    for name, sh, sa in (("season", ("h_sc", "a_co"), ("a_sc", "h_co")), ("last 5", ("h_sc5", "a_co5"), ("a_sc5", "h_co5"))):
        x = np.concatenate([(s[sh[0]] + s[sh[1]]) / 2, (s[sa[0]] + s[sa[1]]) / 2])
        y = np.concatenate([(d["hg"] > 0) - s["p_hs"], (d["ag"] > 0) - s["p_as"]])
        ok = ~np.isnan(x)
        x, y = x[ok], y[ok]
        rng = np.random.default_rng(0)
        slope = lambda idx: np.polyfit(x[idx], y[idx], 1)[0]  # noqa: E731
        boots = [slope(rng.integers(0, len(x), len(x))) for _ in range(400)]
        out[name] = (len(x), slope(np.arange(len(x))), np.percentile(boots, 2.5), np.percentile(boots, 97.5))
    return out


def main():
    d = load()
    mats = market(d)
    ok = [m is not None for m in mats]
    d = d[ok].reset_index(drop=True)
    mats = [m for m in mats if m is not None]
    s = signals(d, mats)
    f, names, unmapped = fatigue(d)
    test = (d["season"] == TEST).to_numpy()
    base_pts, base_ll = score(mats, d)
    lines = [f"# Team tendencies against the market (experiment)", "",
             "Generated with `experiments/tendencies/compare.py`. Signals from the current season only; earlier seasons",
             "only check whether following them would have paid off. Reference: production's market matrix (1X2 +",
             f"over/under 2.5 average odds). {len(d)} matches, {test.sum()} in the test season ({TEST}).", ""]

    # 1. persistence
    lines += ["## 1. Does a team's \"scores anyway\" residual so far this season predict the next match?", "",
              "Slope of (scored − P(scored)) in the next match on the pre-match signal (own scoring residual and the",
              "rival's conceding residual, averaged). 1 = the tendency carries over fully, 0 = the odds already price it.", "",
              "| Signal | Team-matches | Slope [95% CI] |", "|---|---|---|"]
    for k, (n, b, lo, hi) in persistence(d, s).items():
        lines.append(f"| {k} | {n} | {b:+.3f} [{lo:+.3f}; {hi:+.3f}] |")

    # 2. scoring tilt, beta on selection, measured on test
    lines += ["", "## 2. Scoring tilt: chosen on 2023/24-2025/26, measured on 2026/27", "",
              "| Signal | β | Selection Δ log-lik | Test Δ log-lik [95% CI] | Test Δ pts/match [95% CI] |", "|---|---|---|---|---|"]
    for name, cols in (("season", ("h_sc", "a_co", "a_sc", "h_co")), ("last 5", ("h_sc5", "a_co5", "a_sc5", "h_co5"))):
        sh = ((s[cols[0]] + s[cols[1]]) / 2).fillna(0).to_numpy()
        sa = ((s[cols[2]] + s[cols[3]]) / 2).fillna(0).to_numpy()
        best = None
        for beta in (-1.0, -0.5, 0.5, 1.0, 1.5, 2.0, 3.0):
            ms = [tilt_scoring(m, a, b, beta) for m, a, b in zip(mats, sh, sa)]
            pts, ll = score(ms, d)
            sel = (ll - base_ll)[~test].mean()
            if best is None or sel > best[1]:
                best = (beta, sel, pts, ll)
        beta, sel, pts, ll = best
        a, b = bootstrap_ci((ll - base_ll)[test])
        c, e = bootstrap_ci((pts - base_pts)[test])
        lines.append(f"| {name} | {beta:+.1f} | {sel:+.4f} | {(ll - base_ll)[test].mean():+.4f} [{a:+.4f}; {b:+.4f}] | "
                     f"{(pts - base_pts)[test].mean():+.3f} [{c:+.3f}; {e:+.3f}] |")

    # 3. fatigue
    res_h = np.array([(1.0 if r.hg > r.ag else 0.0) for r in d.itertuples()]) - np.array([m[I > J].sum() for m in mats])
    res_a = np.array([(1.0 if r.ag > r.hg else 0.0) for r in d.itertuples()]) - np.array([m[I < J].sum() for m in mats])
    gh = d["hg"].to_numpy() - np.array([(m * I).sum() for m in mats])
    ga = d["ag"].to_numpy() - np.array([(m * J).sum() for m in mats])
    lines += ["", "## 3. Tired after a European match (1-4 days before)", "",
              f"European team names matched to our leagues: {len(names)} (not matched, mostly clubs from other leagues: {len(unmapped)}).", "",
              "| Who is tired | Matches | Wins − odds' P(win) [95% CI] | Goals − odds' expected [95% CI] |", "|---|---|---|---|"]
    for label, mask, res, g in (("home side", f["h_tired"] & ~f["a_tired"], res_h, gh),
                                ("away side", f["a_tired"] & ~f["h_tired"], res_a, ga)):
        mask = mask.to_numpy()
        a, b = bootstrap_ci(res[mask])
        c, e = bootstrap_ci(g[mask])
        lines.append(f"| {label} | {mask.sum()} | {res[mask].mean():+.3f} [{a:+.3f}; {b:+.3f}] | {g[mask].mean():+.3f} [{c:+.3f}; {e:+.3f}] |")
    cur = (d["season"] == TEST).to_numpy()
    for label, mask, res in (("home side", f["h_tired"] & ~f["a_tired"], res_h), ("away side", f["a_tired"] & ~f["h_tired"], res_a)):
        mask = mask.to_numpy() & cur
        a, b = bootstrap_ci(res[mask])
        lines.append(f"| {label}, {TEST} only | {mask.sum()} | {res[mask].mean():+.3f} [{a:+.3f}; {b:+.3f}] | |")
    for lg in ("SP1",):
        for label, mask, res in (("home side", f["h_tired"] & ~f["a_tired"], res_h), ("away side", f["a_tired"] & ~f["h_tired"], res_a)):
            mask = (mask & (d["league"] == lg)).to_numpy()
            a, b = bootstrap_ci(res[mask])
            lines.append(f"| {label}, LaLiga only | {mask.sum()} | {res[mask].mean():+.3f} [{a:+.3f}; {b:+.3f}] | |")
    bh_all = -f["h_tired"].to_numpy().astype(float)
    ba_all = -f["a_tired"].to_numpy().astype(float)
    best = None
    for beta in (-0.1, 0.05, 0.1, 0.15, 0.2):
        ms = [tilt_goals(m, beta * x, beta * y) for m, x, y in zip(mats, bh_all, ba_all)]
        pts, ll = score(ms, d)
        sel = (ll - base_ll)[~test].mean()
        if best is None or sel > best[1]:
            best = (beta, sel, pts, ll)
    beta, sel, pts, ll = best
    a, b = bootstrap_ci((ll - base_ll)[test])
    c, e = bootstrap_ci((pts - base_pts)[test])
    lines += ["", f"Fatigue tilt (tired side's goals ×e^−β): β chosen {beta:+.2f}, selection Δ log-lik {sel:+.4f}; test Δ log-lik "
              f"{(ll - base_ll)[test].mean():+.4f} [{a:+.4f}; {b:+.4f}], Δ pts/match {(pts - base_pts)[test].mean():+.3f} [{c:+.3f}; {e:+.3f}].", ""]
    OUT.write_text("\n".join(lines))
    print("\n".join(lines))
    print("UNMAPPED sample:", unmapped[:60])
    print("MAPPED sample:", sorted(names.items())[:200])


if __name__ == "__main__":
    main()
