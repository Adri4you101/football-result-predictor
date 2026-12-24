# Results tab and drift alarm — design

Date: 2026-12-24. Asked by Adrián: "compare what we predicted with what happened, adjust when we've gone off, and
keep each match's stats (shots on target, chances…) to know how it went". He chose: **a "Results" tab on the website
+ the drift alarm** (no Monday Telegram summary).

## Why

- He wants the model to **get better over time** by learning from its own mistakes.
- He wants to see, match by match, whether a miss was **bad luck or a real error** (e.g. pick 2-1, result 0-0, xG
  2.4–0.3 = unlucky).
- Anti-goal: chasing single results. One miss must never move the model; only a repeated, measured bias may.

## What exists (build on it)

- `data/model_log.csv` (`frp/picklog.py`): the last pick published before each match, frozen at kick-off (LaLiga,
  Champions League, Copa; 60 rows since 7 Dec). **The Premier League is not logged.**
- Daily `backtest`: re-chooses the model/market weight with temporal validation; `docs/EVALUATION.md`.
- Match stats already downloaded daily and versioned: co.uk `SP1_*.csv` / `E0_*.csv` carry FTHG/FTAG, HS/AS (shots),
  HST/AST (on target), HC/AC (corners), HY/AY/HR/AR (cards), **HxG/AxG** (xG). ESPN's cached scoreboards carry no
  stats; its free `summary?event=<id>` endpoint has a boxscore (shots, on target, possession…).
- BSD stats exist but its licence forbids showing raw data: **not used** for the tab.

## Part 1 — Results tab

**Data** (`frp/results.py`, run at the end of `predict`, writes `site/data/results.json`):
- One entry per logged match that has finished: competition, round/date, teams, our frozen pick, the 1X2 we gave,
  the actual result (Kicktipp's: at 90' for Copa, after extra time + penalties for Champions knockouts), the points
  (`frp.kicktipp.points`), and stats when available:
  - LaLiga / Premier League: co.uk shots, on target, corners, xG (paired by date ±1 day and canonical names).
  - Champions League / Copa: ESPN `summary` boxscore (shots, on target, possession), cached per event in
    `data/raw/espn/summary/` (gitignored like the rest of the raw ESPN cache, only finished matches, once each).
  - Missing stats → the row shows the result and points only.
- **Verdict** per match, from xG when there is xG, else from shots on target (rule fixed here, tested):
  - points > 0 → "✓" (with "exact" when 6);
  - missed, and the stat favours the side we picked by a clear margin (xG ≥ 0.5, or on-target ≥ 3) → "unlucky";
  - missed, and the stat favours the actual result's side by that margin → "model wrong";
  - otherwise → "tight".
- Per round and season totals: points, points per match, tendency hits, exact hits.

**Website**: a "Results" tab (en/es) after Bar. List of rounds, most recent first; each match row = crests, teams,
pick → result, points badge, verdict tag. Tapping a match opens a small detail with the stats as two-sided bars
(home | away). Desktop uses the same list/detail split as the other tabs. Old rounds collapse after the latest 3.

**Premier League**: added to `picklog.COMPETITIONS` now (Boxing Day picks frozen before 26 Dec 12:30 UTC); its
results stay in the tab after the Premier tab goes on 27 Dec.

## Part 2 — Drift alarm

**What it checks** (weekly, Mondays, inside the full run; `frp/drift.py`): on every finished match of the current
season with the production prediction (LaLiga walk-forward as in the backtest, ≈170 matches now, plus logged
Champions / Copa / Premier picks), predicted vs actual:
1. total goals per match;
2. draw rate;
3. home-win rate;
4. points per match vs the expected points the model claimed.

**When it acts**: a bias counts only if its 95% bootstrap CI excludes 0 **and** a correction fixes it out of sample:
the correction (a goals factor on λ, or the existing draw factor) is chosen on the first two thirds of the season's
matches and must improve exact-score log-likelihood on the last third. Only then is it written to `data/config.json`
(`goal_factor`, `draw_factor`, per competition, both 1.0 by default) and applied by Python **and** the website's JS
mirror (`calc.js`). Corrections are bounded (0.85–1.15) and re-checked weekly: if the bias disappears, back to 1.0.

**What he hears**: a Telegram message only when something changes ("LaLiga: the model expected 2.71 goals per
match and there were 2.48 over 168 matches; goals ×0.95 from today"); a line in `docs/EVALUATION.md` every week
either way ("no clear bias").

## Non-goals

- No per-team "it failed with Betis" corrections (the team model already re-fits daily with every result).
- No new paid source; no BSD raw stats on the website; Adrián's own picks stay private (not in the tab).

## Builder's calls (mine)

- Verdict thresholds (xG 0.5, on target 3) and the correction bounds are starting values, documented in
  `docs/DECISIONS.md`.
- Results JSON rebuilt fully each run (small: hundreds of rows).
- The two parts ship separately: tab first (visible, includes the Premier logging), alarm second.
