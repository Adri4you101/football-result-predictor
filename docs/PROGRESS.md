# Progress

## Current status
**Phase:** phase 1 (LaLiga) in production since 2026-12-07: https://adri4you101.github.io/football-result-predictor/ (daily `predictions` workflow at 06:17 UTC, with the football-data.org token).

## Done
- 2026-12-19 — Phase 5 (first version): `data/model_log.csv` keeps the model's last pick before each match (updated by every `predict`, rebuilt from the website's git history since 7 Dec: 56 matches); `python -m frp compare` crosses it with Adrián's private CSV and the results (co.uk / ESPN, Kicktipp scoring) and gives you vs model vs "on trial" per week and competition. Adrián's picks live in a private repo checked out by the workflow into `data/private/`; the summary goes to Telegram on Mondays and is never printed in the public logs. Setup in `docs/PREDICTIONS.md`.
- 2026-12-19 — Alerts keep checking until kick-off. BSD sometimes marks a provisional XI as confirmed and fixes it minutes later: Zaragoza–Barcelona (15 Dec) went from Livaković and a different Zaragoza XI at 19:02 to the real one at 19:12, but the alert had already gone out and the match was never checked again (likely the same with Real Ávila–Real Madrid, alerted with Diomande, no later check). Now `data/alerts.json` stores the XI sent, alerted matches are rechecked every 10' until kick-off (website refreshed too), and a "⚠️ XI corrected" message lists who comes in and out. Old entries (plain start time) count as done.
- 2026-12-19 — Lineup fixes (`frp/lineups.py`): (1) with a confirmed XI, players BSD still lists as absent but who are starting are dropped from the absences (BSD's list goes stale: Valverde, Cancelo, M. Gómez, R. Terrats… shown as injured while in the XI, 13 cases since 12 Dec); (2) two players of the same team sharing a short name show their full name (Osasuna's Rubén and Raúl García were both "R. García", so the XI looked duplicated).
- 2026-12-18 — Session handoff written (`docs/HANDOFF.md`); private pool notes (pairs, standings) in `data/private/POOL_NOTES.md`, not versioned.
- 2026-12-17 — "For your partner" block: next best score with the same tendency (`partner` in the JSON, `partner_score` / `partnerScore`) with its cost, plus the "split it" options when another tendency is almost as good.
- 2026-12-17 — "Split it" tag and "Match to split with your partner" block (`split` in the JSON, `split_options` / `splitOptions`): other tendencies within 0.05 expected points of the best. Today: Getafe–Levante (1-1) and Cádiz–Sporting (1-2 / 2-1).
- 2026-12-15 — The Copa is now scored at 90' (draws possible, no extra time or penalties); Champions League unchanged. Copa backtest at 90' (66 matches): 62.1% 1X2, 10.6% exact, 1.82 pts/match (fixed 2-1: 0.79; fixed 1-1: 0.55). Not comparable with the earlier 2.12, which scored who went through.
- 2026-12-07 — Model comparison (experiments branch, `experiments/models/`, report in `docs/research/MODELS.md`): weekly walk-forward 2024/25–2026/27 with baseline, Dixon-Coles, market (1X2 and 1X2 + over/under 2.5), bivariate Poisson, negative binomial, SARIMAX and ensemble. Nothing significantly beats the current blend (all three seasons: best alternative +0.03 pts/match, CI [−0.06; +0.12]); the market-only 1X2 is better calibrated though. Bivariate and negative binomial degenerate into Poisson; SARIMAX worse. ML/DL/Bayesian ruled out by Adrián. No changes in `frp/`.
- 2026-12-07 — Draws research (`docs/research/DRAWS.md`, scripts in `experiments/draws/`): P(X) well calibrated on average in LaLiga (25.5% predicted, 25.0% actual over 901 matches); recommending few draws is Kicktipp arithmetic. 0-0 overestimated and 1-1 underestimated (z ≈ ±3), but none of 9 corrections improves out-of-sample points beyond noise. Model unchanged; "draw risk" indicator proposed for the website.
- 2026-12-07 — Project definition with Adrián, mobile sketches approved (matchday list + match detail, in green), design document written and reviewed. Repo created.
- 2026-12-07 — Phase 2 (branch `fase-2-champions-copa`): Champions League and Copa from ESPN, joint model, extra time and penalties as in Kicktipp (shootout goals are added). Backtest after penalties: Champions League 468 matches, 59.8% 1X2, 1.61 pts/match (fixed 2-1: 1.41); Copa from the round of 16 34 matches, 2.26 pts/match (small sample). After the review: ESPN isolated (doesn't take LaLiga down), correct first leg by round and date, 90' score of extra-time matches rebuilt from the goal minutes, Copa minnows with a lower-division prior and without their matches against each other.
- 2026-12-07 — Final review: the backtest used Pinnacle closing odds (not available in production) and chose and measured the weight on the same matches. Fixed: `Avg` odds; weight chosen in 2025/26 (0.5) and measured out of sample in 2026/27: 56.0% 1X2, 13.5% exact, 1.79 pts/match (odds only 1.86; naive 1.74).
- 2026-12-07 — Task 10: `tests`, `security` (gitleaks) and `predictions` workflows (daily 06:17 UTC + manual → GitHub Pages).
- 2026-12-07 — Task 9: mobile website in `site/` (list + detail + adjustment chips), no build step, with a strict CSP. Tested at 390×844.
- 2026-12-07 — Task 8: `python -m frp predict` generates `site/data/laliga.json` (atomic write). Without a token it uses `fixtures.csv` as fallback fixtures (current week only); with a token, football-data.org (10 days).
- 2026-12-07 — Task 7: temporal backtest over 521 matches (since Jul-2025). 50/50 model-market blend: 53.7% 1X2, 14.8% exact, 1.80 pts/match (naive 1.70; Adrián ≈1.8 estimated). See `docs/EVALUATION.md`.
- 2026-12-07 — Task 6: implied probabilities from the odds (without margin) and blend with the model keeping the shape of the scores.
- 2026-12-07 — Task 5: own Dixon-Coles model (analytical gradient, ~10 ms per fit). With real data: home advantage 0.25, rho −0.04, Barça the best attack.
- 2026-12-07 — Task 4: upcoming matches from football-data.org (drops postponed ones) and odds from `fixtures.csv`.
- 2026-12-07 — Task 3: loading of the co.uk history (1,281 LaLiga matches 2023/24–2026/27, all with odds) and team name normalisation.
- 2026-12-07 — Task 2: Kicktipp scoring and best prediction by expected points (tie-break: most likely, fewest goals).
- 2026-12-07 — Task 1: Python skeleton (`frp`), safe key reading, gitleaks (pre-commit + CI), source probe. co.uk checked; the rest waits for keys.

- 2026-12-07 — Improvements from the research: the website shows the odds' 1X2 (better calibrated), a draw-risk indicator in LaLiga (low <23% / medium / high ≥28%, with what picking 1-1 costs) and the prediction of the "1X2 odds + over/under 2.5" trial model; its tracking against production is updated daily in `docs/EVALUATION.md`.

- 2026-12-08 — Phase 4, task 1: Champions League league-phase draws ×0.8, then ×0.6 after task 3 (Champions League backtest: log-loss 0.927 → 0.919, 1X2 59.8% → 60.0%, points unchanged at 1.61).
- 2026-12-08 — Phase 4, task 2: JS mirror of the after-extra-time-and-penalties matrix (exact parity with Python); the adjustment buttons now work in knockouts; the JSON carries `knockout.extra_time`.
- 2026-12-08 — Phase 4, task 3: 10 foreign co.uk leagues (E0, D1, I1, F1, N1, P1, B1, T1, SC0, G1; 2023/24-2026/27) in the joint model, with a hand-made ESPN ↔ co.uk name table. Champions League backtest after penalties (468 matches): 1X2 60.0% → 61.5%, exact 6.6% → 7.7%, points 1.61 → 1.68, log-loss 0.920 → 0.890. Copa: log-loss 0.662 → 0.654 (34 matches, points within noise).
- 2026-12-08 — Phase 4 reviewed and on `main`: test that stops a Champions League club being split into two identities (list of clubs from leagues not included), European downloads validated and isolated per league, Champions League league-phase draw factor re-chosen ×0.6. Pending in phase 4: calibrate the Champions League and Copa model/odds weight when there are saved odds, and the live test in January/February.
- 2026-12-08 — Phase 7 (quality): Trivy in CI (vulnerabilities, secrets and configuration; every push and on Mondays), `.DS_Store`/`egg-info` removed, validated and atomic downloads that only refresh the current and previous seasons, odds ≤ 1 dropped, fixtures rows without a time skipped, abnormal optimizer stop accepted if the gradient is small, ESPN empty-days index saved even if the download is interrupted, joint model fitted once, website with the date in the list and no race when switching tabs, workflow with `pull --rebase`, deploy when the website changes and without publishing the tests.
- 2026-12-08 — Phase 6 (bar pool): Primera RFEF group 1 from TheSportsDB (471 matches, 2025-26 incomplete on the free plan), own model for Cacereño's 1X2, "Bar" tab with the most likely exact score for Madrid and Barça (Saturday/Sunday) and the probability of getting all three. Honest: the RFEF model's 1X2 gets 41.3% right against 43.3% for "the home side always wins" (150 matches of 2026/27), and the website says so. Review: empty matchdays are requested again every week (season change), honest warnings ("already played", "no pending match"), an RFEF failure doesn't take Madrid and Barça down.
- 2026-12-08 — Phase X, version 1: Flashscore-style preview in the detail of each LaLiga match (headline with positions and favourite, form and streaks of each team, head-to-head, key stats chosen by rarity against the league average, probabilities), generated with templates and the co.uk CSVs.
- 2026-12-15 — Copa round of 32 added to the Kicktipp rounds (16 matches, 15–17 Dec), with extra time and penalties. Teams outside LaLiga and the European leagues (Segunda and below) are only rated from their Copa results, so matches between them without odds (e.g. Cádiz–Sporting) are less reliable.
- 2026-12-15 — Segunda División (co.uk SP2) in the Copa model. Copa backtest (66 matches from the round of 32, 2024/25–2026/27): 1X2 72.7% → 74.2%, exact 9.1% → 10.6%, points 2.08 → 2.12, log-loss 0.610 → 0.583. It doesn't help the Champions League (1.64 → 1.61 points), so that model stays without it (two fits per run). Copa matches between a minnow and any rated side (Segunda included) now stay in the fit; only minnow-vs-minnow ones are dropped. Cádiz–Sporting went from 78/22 to 49/51.

## Summary of the night of 7 to 8 December
Done and merged into `main`, each with tests, independent review and fixes: **phase 4** (knockouts fine-tuned),
**phase 7** (quality), **phase 6** (bar pool) and **phase X v1** (LaLiga preview). Pending on Adrián:
**phase 3** (BSD key + Telegram bot) and **phase 5** (where to store his predictions). The minor review items
are in `docs/PHASES.md`.

- 2026-12-08 — Phase 3 (lineups, without Telegram): BSD integrated for LaLiga and the Champions League (and Copa when there are matches). Matches paired by time and name (18/18 in this week's Champions League). On the website: predicted/confirmed XI, missing usual starters and absences with reason. BSD's odds (fresher, they reflect absences and lineups) replace co.uk/ESPN's in the blend. Measured: absences don't move goals distinguishably from the model with the current data, so there's no automatic manual adjustment.
- 2026-12-08 — Phase 3, Telegram alerts: `predictions` checks every 10' (09:00–20:59 UTC) whether any LaLiga/Champions League/Copa match starts in less than 1 h without an alert (`python -m frp.alerts`, nothing to install: seconds). If so, `python -m frp alert` recomputes, publishes the website and, when the XI is **confirmed**, sends a message (recommended score, whether it changed from before, 1X2 and missing usual starters) and records it in `data/alerts.json` so it isn't checked again. No external cron and no GitHub token.

- 2026-12-08 — Research on goals in the Champions League league phase (`docs/research/CHAMPIONS_GOALS.md`): the model predicts 3.33 goals per match and 3.43 happen; 4+ goal matches and thrashings are underestimated (41% → 47% and 23% → 28%). No adjustment (raising goals, separating favourite and underdog, adding a goal to the recommended score) improves out-of-sample points. Model unchanged; repeated at the end of the season.

- 2026-12-09 — The alerts didn't arrive on 8 Dec because GitHub barely launched the scheduled runs. `predicciones.yml` accepts `workflow_dispatch` with `modo=avisos|completo` so it can be triggered from cron-job.org (`docs/ALERTS.md`).

- 2026-12-10 — Whole project translated into English (branch `english`): modules, functions, CLI commands (`update`, `predict`, `backtest`, `alert`), JSON keys of the website, website texts, Telegram messages, tests, experiments and docs. Stored data migrated (`data/config.json`, RFEF and ESPN caches, `data/raw/europe/`, `data/private/my_predictions.csv`). Same 175 Python tests and 7 JS tests passing; the backtest gives exactly the same 107 numbers as before. The workflow file `predicciones.yml` and its `modo` input stay in Spanish for cron-job.org (see `docs/DECISIONS.md`). The first run after the merge re-downloads the season's BSD lineups (the cache file names changed).

- 2026-12-10 — cron-job.org set up: fine-grained token and the two tasks (lineups every 10' 10:00–22:50 and daily 07:17, Europe/Madrid). Test dispatch received by GitHub: `check` ran in 5 s and `predict` was skipped (no match in the next hour).

- 2026-12-11 — First real Telegram alert received (confirmed XI before Elche–Sevilla): cron-job.org → GitHub Actions → Telegram works end to end.

- 2026-12-11 — Phase 4 finished except the live check: Champions League model/odds weight measured with BSD's odds of 90 finished matches (stays at 0.5, no weight beats it beyond noise); BSD odds at least as good as co.uk's in LaLiga; knockout dry run with 9 real 2025/26 ties (single matches, both legs, extra time, finals), now a test; fixed finals not being neutral (ESPN marks them as home games). Checklist for January/February in `docs/KNOCKOUT_CHECKLIST.md`.

- 2026-12-14 — Two incidents fixed. (1) The website stayed on "Loading…" in Spain: GitHub Pages' Madrid CDN nodes served an empty `laliga.json` for hours; the site now requests the JSON with a query that changes every 5 minutes and retries once if it isn't valid. (2) The daily backtest failed since 12 Dec: one week of the joint model stopped far from the optimum after an overflowing trial step (triggered by making finals neutral); `log λ` is now capped inside the objective (parameters identical in the other 100 weeks).

## Next (updated 2026-12-18)
Start a new session by reading `docs/HANDOFF.md` (state, how things run, open items).
1. **Live check of knockouts**: Copa round of 16 (January) and Champions League knockouts (February), with `docs/KNOCKOUT_CHECKLIST.md`.
2. **Phase 5**: Adrián creates the private repo, token, secret and variable (`docs/PREDICTIONS.md`); then calibrate the adjustment buttons with the log.
3. Optional, offered to Adrián: add his partner to the Telegram chat; track rivals' picks for late-season contrarian play; BTTS button.
4. End of season: repeat the Champions League goals study, the absences measurement (phase 3) and review the "1X2 odds + over/under 2.5" trial model.
5. Minor items per phase in `docs/PHASES.md`.

## Blockers / pending on Adrián
- Phase 5: create the private picks repo + token (`docs/PREDICTIONS.md`).
- Whether his partner joins the Telegram alerts chat.

## Adrián's baseline (Kicktipp, as of 2026-12-07)
1X2 60% · exact 11.7% · difference 12.9% · 2nd in the league. Details in the design, §1.
