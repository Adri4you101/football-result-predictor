# Phase 4 (knockouts and Champions League fine-tuned): plan

> Execution: superpowers:executing-plans, on the `fase-4-eliminatorias` branch. Global constraints of phases 1-2
> (€0 cost, no keys in the repo, temporal validation, TDD, `PROGRESS.md` in every commit).

**Goal:** have the Champions League and Copa ready for the knockouts (January and February): manual adjustments also
with extra time, a well-calibrated Champions League draw % and European opponents rated better.

## Task 1: Champions League league-phase draws
- `frp/model/knockout.py`: `CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR = 0.8` and
  `adjust_draws(m: np.ndarray, factor: float) -> np.ndarray` (diagonal × factor, renormalises).
- `frp/evaluation.match_matrix` applies it to the 90' matrix in the Champions League when `round` is in
  `ROUNDS_WITHOUT_EXTRA_TIME` (league phase and the old group stage). Origin: `docs/research/DRAWS.md` (20% predicted
  against 14% actual; improves the out-of-sample log-loss).
- Tests: `test_adjust_draws` (diagonal ×0.8, sums to 1, proportional off the diagonal);
  `test_champions_league_phase_has_fewer_draws` (P(X) of a league-phase match < that of the same match as a Copa tie at 90').

## Task 2: manual adjustments in knockouts (JS mirror of `final_matrix`)
- JSON: `knockout.extra_time` = difference that leads to extra time (int) or `null`.
- `site/calc.js`: `finalMatrix(m90, lh, la, d, max = 15)` and `SHOOTOUTS`, an exact mirror of Python.
- `site/app.js`: `compute()` applies `finalMatrix` if there can be extra time (blending with the 90' odds first) and looks for the best
  score up to 9 goals; the chips and the "It beats X by N pts" line are re-enabled in knockouts.
- Tests: JS ↔ Python parity in `site/test/calc.test.mjs` (values of `final_matrix` computed in Python for a
  single match and a second leg with d = 2); `test_knockout_json` checks `extra_time`.

## Task 3: foreign leagues in the joint model
- `frp/sources/europe.py`: download and load co.uk `E0, D1, I1, F1, N1, P1, B1, T1, SC0, G1` (2023/24-2026/27) into
  `data/raw/europe/`; `competition` = league code.
- co.uk ↔ ESPN name table (`frp/teams_europe.py`): automatic pairing by name similarity between the
  ESPN Champions League teams and each league's, with manual corrections; a test requires every 2024-2027
  Champions League team from those leagues to be paired.
- `cli.training()` adds the European leagues; the joint model gives them their own `level`.
- Validation: Champions League backtest after penalties before/after (today 1.61 pts/match, 59.8% 1X2, log-loss 0.927).
  Kept only if it improves the log-loss and doesn't worsen the points; otherwise it's documented and dropped.

## Out of this phase
- Calibrating the Champions League and Copa model/odds weight: there are only ~18 matches with saved odds; it'll be done with more data.
- Live test of the Copa round of 16 (January) and the first Champions League knockout (February).
