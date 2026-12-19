# Roadmap by phase

Single source of what's left to do. Each phase is resumed by naming it ("phase 3", "bar pool"…).
When starting a phase: write its plan in `docs/superpowers/plans/` and move it to "In progress" in `docs/PROGRESS.md`.

| Phase | What | Status | When |
|---|---|---|---|
| 1 | LaLiga: model, Kicktipp recommendation, website, daily deployment | ✅ Done (2026-12-07) | — |
| 2 | Champions League and Copa with extra time and penalties | ✅ Done (2026-12-07) | — |
| 3 | Lineups (predicted and confirmed) + Telegram alerts | ✅ Done (2026-12-08): lineups + Telegram alerts | — |
| 4 | Knockouts and Champions League fine-tuned | ✅ Done (2026-12-11): weight measured with BSD odds, knockouts rehearsed on real 2025/26 ties; only the live check is left | **Before the Copa round of 16 (January) and the Champions League knockouts (February)** |
| 5 | Log of your predictions and automatic comparison | First version done (2026-12-19): model log + `compare` + weekly Telegram; waiting for Adrián's private repo | — |
| 6 | Bar pool (Madrid + Barça exact scores + Cacereño 1X2) | ✅ Done (2026-12-08); the Cacereño model doesn't beat "always the home side" yet | — |
| 7 | Quality: security (Trivy) and technical debt | ✅ Done (2026-12-08), except 3 optional improvements | — |
| X | Flashscore-style match preview | Version 1 (LaLiga, 2026-12-08) and version 2 (Champions League/Copa + team news, 2026-12-19) done; minor review items left | — |

---

## Phase 3 — Lineups + Telegram
Chosen source: **BSD / Bzzoiro** (details in `docs/SOURCES.md`), with ESPN as fallback.
- [x] Adrián: sign up at sports.bzzoiro.com (free, no card); `BZZOIRO_API_KEY` in `.env` and in the Actions secrets.
- [x] Test with the key: `/api/v2/events/`, `/events/{id}/lineups/` (`lineup_status`: predicted/confirmed), `/events/{id}/odds/`, `/events/{id}/prediction/`; Copa rounds covered; BSD ↔ canonical name table.
- [x] "Usual XI" per team (starter in ≥60% of their last 10 matches, earlier matches only) and missing starters in attack/defence, with BSD's **predicted** or **confirmed** XI; absences with reason; all on the website (LaLiga and Champions League).
- [x] Measured the effect of absences on goals (103 matches of 2026/27, `experiments/lineups/estimate.py`): ×1.03 per missing attacker and ×1.02 per missing defender, **no effect distinguishable from zero** → λ isn't adjusted by hand; lineups come in through **BSD's odds**, fresher than co.uk's.
- [ ] Repeat the measurement at the end of the season (~2× matches) and, if there's an effect, adjust λ for absences (weighting by player importance).
- [x] (Phase 3 review) BSD odds against co.uk: on 151 LaLiga matches BSD's 1X2 is slightly better (log-loss −0.007 [−0.019, +0.002]); using them is at least as good (`docs/research/KNOCKOUT_ODDS.md`).
- [x] (Phase 3 review) The **confirmed** XI arrives with the check every 10' in the hour before the match.
- [ ] (Phase 3 review) Tests of the BSD odds integration in `_predict_laliga`/`_predict_espn` and JS of `lineupBlock`; close the httpx client.
- [x] Telegram bot (@BotFather: token + chat id) with an alert when the XI comes out and the recommended score changes.
- [x] ~~External cron~~: the Actions `schedule` every 10' with a dependency-free pre-check is enough (GitHub's typical 5–15' delay leaves margin: XIs come out ~1 h before).
- [x] The Actions cron failed on the first day (1 of ~70 runs, the daily one 12 h late): external trigger with cron-job.org + `workflow_dispatch` (`modo=avisos|completo`), see `docs/ALERTS.md`.
- [x] Adrián: create the fine-grained token (Actions: read/write, this repo only) and the two tasks on cron-job.org (done 2026-12-10; test dispatch OK).
- [ ] Measure BSD's own predictions as another "on trial" model.

## Phase 4 — Knockouts and Champions League fine-tuned (deadline: January)
- [x] JS mirror of `final_matrix` so the adjustment buttons work in knockouts with extra time.
- [x] Champions League league phase: P(draw) overestimated (20% predicted, 14% actual). Multiplying the diagonal by ×0.8 improves the out-of-sample log-loss (only changes the % shown).
- [x] Calibrate the Champions League model/odds weight: measured with BSD's odds of 90 finished 2026/27 matches; no weight beats 0.5 beyond noise, so it stays (`docs/research/KNOCKOUT_ODDS.md`). Repeat at the end of the league phase and after the knockouts.
- [x] Dry run of the knockouts with real 2025/26 ties (Copa single matches, semi-final legs, final; Champions League round of 16 legs, a second leg with extra time, final): `experiments/knockouts/dry_run.py`, also a test. Found and fixed: ESPN marks finals as not neutral.
- [x] Foreign co.uk leagues (E0, D1, I1, F1…) in the joint model to rate European opponents better (co.uk ↔ ESPN name table).
- [ ] Goals in the Champions League league phase (`docs/research/CHAMPIONS_GOALS.md`): the total falls ~3–6% short and there are more 4+ goal matches than predicted, but no correction improves the points. Repeat at the end of 2026/27; if ×1.025–1.05 holds, apply it to the Champions League level.
- [ ] Check live the Copa round of 16 (January) and the first Champions League knockout (February) with `docs/KNOCKOUT_CHECKLIST.md`.

## Phase 5 — Prediction log and comparison
- [x] Record what you enter in Kicktipp: CSV in a private repo, checked out by the workflow (`docs/PREDICTIONS.md`); not on the public website, to keep it private.
- [x] Automatic comparison you vs model vs "on trial" per week and competition: `python -m frp compare`, Telegram on Mondays; model picks in `data/model_log.csv`.
- [ ] Adrián: private repo + token + `PRIVATE_REPO_TOKEN` secret + `PRIVATE_REPO` variable.
- [ ] Calibrate the adjustment buttons' factors with the log.
- [ ] **End of season:** decide whether "1X2 odds + over/under 2.5" replaces production (daily tracking in `docs/EVALUATION.md`) and repeat `experiments/draws/corrections.py` with the full 2026/27 (0-0 too high / 1-1 too low bias).

## Phase 6 — Bar pool
Source: **TheSportsDB** for Primera RFEF group 1 (details in `docs/SOURCES.md`).
- [x] Download the season matchday by matchday with `eventsround` respecting ~30 req/min; cache in `data/raw/rfef/`; check previous seasons and the time zone of `strTime`.
- [x] Model for Cacereño's 1X2: Dixon-Coles with Primera RFEF group 1 only (no odds).
- [x] "Bar" tab: Madrid and Barça exact scores for the weekend (Saturday and Sunday) + Cacereño 1X2; all three at once, so the most likely outcome of each is chosen.

- [ ] (Phase 6 review) Warn if the name "Cacereño" stops appearing in the season (TheSportsDB could rename it).
- [ ] (Phase 6 review) Cache the LaLiga fit and the RFEF backtest (today they're repeated in `predict` and `backtest`).
- [ ] (Phase 6 review) Second reference from the plan for the RFEF ("the most frequent result to date").
- [ ] Improve Cacereño's 1X2 (today 41.3% against 43.3% for "always the home side", 2026/27 season): more history (2025-26 comes incomplete), the league's own home advantage, or simply recommend "1" unless there's a clear favourite.

## Phase 7 — Quality
- [x] **Trivy** in CI, pinned by SHA to v0.35.0 (the only version not affected by the March 2026 attack): dependencies frozen with `pip freeze`, secrets and configuration.
- [x] Remove `.DS_Store` and `*.egg-info/` from the repo and add them to `.gitignore`.
- [x] Website list: date as well as the day (the 10-day window can repeat "Sat 21:00").
- [x] `predicciones.yml`: `git pull --rebase` before the bot's push; also deploy on a push to `main` with changes in `site/`; don't publish `site/test/`.
- [x] Download only the current season + fixtures each day; `download()` with atomic write.
- [x] Drop odds ≤ 1.0 in `upcoming_odds` (parity with JS).
- [x] Accept `ABNORMAL_TERMINATION_IN_LNSRCH` if the gradient is small.
- [x] Close the `httpx.Client`; clear error if a fixtures row has no time; "It beats X by N pts" with the unrounded value.
- [x] ESPN: save `_days_without_matches.txt` even if the download is interrupted.
- [ ] ESPN: parallel download for the first history (only affects the first download; little value).
- [ ] (Phase 7 review) Projected gradient check when rho hits its bound (±0.25); today rho is around −0.05 and it doesn't happen.
- [ ] (Phase 7 review) Also validate that a downloaded CSV isn't truncated (compare the number of rows with the previous copy).
- [ ] (Phase 7 review) Website: clear the view when switching tabs while loading (today, an instant with the previous tab's data).
- [x] Website: check the hash after `await load` (quick tab switch).
- [x] Fit the joint model only once for the Champions League and Copa.
- [ ] (Phase 4 review) Strength per league, not just goal level: today Celtic or Olympiacos come out close to the elite because each league's level raises or lowers both teams' goals equally; try a strength shift per league.
- [x] (Phase 4 review) Season change: when adding "2728" to `EUROPEAN_SEASONS`, also refresh the previous one for a few days so the last matchdays aren't lost.
- [x] (Phase 4 review) Strengthen `test_copa_filter_does_not_remove_foreign_leagues` (Copa-only team next to foreign-league teams) and `test_adjust_draws` (don't repeat the implementation's formula).
- [ ] (Phase 4 review) Keep an eye on the repo size because of the European CSVs that are updated every day.

## Phase X — Flashscore-style match preview
Idea: in each match's detail, a preview written like Flashscore's, **generated by us from data** (without copying Flashscore/Opta texts or scraping). Reference example: the Sevilla–Málaga preview Adrián shared (structure, not content).
- [x] **Headline**: each team's situation (position, streak, objective).
- [x] **Current form**: latest results, streaks (winless, unbeaten, home/away), comparison with previous seasons, midweek Copa matches.
- [x] **Head-to-head (H2H)**: latest meetings, streaks at that ground.
- [x] **Key stats and streaks** in LaLiga with the co.uk CSVs (goals per half, shots on target, corners, over 2.5, both teams score).
- [x] Preview for the Champions League and Copa (2026-12-19): with the joint model's results (all competitions); no shots/corners outside LaLiga.
- [ ] (Phase X review) Head-to-head tie-break in the standings once both legs have been played (today: points, difference, goals).
- [ ] (Phase X review) More variety in the key stats (today shots on target and corners dominate) and better wording for streaks that look contradictory ("4 without a win" and "5 unbeaten away").
- [ ] (Phase X review) JS test of `previewBlock` (escaping, no H2H, no stats).
- [x] **Absences and usual starters out** in a "Team news" block (BSD lineup), every competition.
- [ ] Key players by stats (goals, assists) — BSD player stats, not done.
- [x] **Win probability** with our 1X2 and the Kicktipp recommendation.
- [x] Text generated with templates that pick the most striking data (no cost; no paid LLM).
