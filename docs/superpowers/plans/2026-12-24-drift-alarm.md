# Drift Alarm Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every Monday, check whether the LaLiga production model is biased in a repeated, measurable way (goals, draws, home wins, points vs expected points), and only when a correction is proven out of sample, apply it (goal factor on λ, draw factor) and tell Adrián on Telegram.

**Architecture:** `frp/drift.py` rebuilds the season's production matrices from the backtest walk-forward (`frp.evaluation.predictions` + market goals params), measures the biases with bootstrap CIs, picks `(goal_factor, draw_factor)` on the first two thirds of the season and keeps it only if it improves exact-score log-likelihood on the last third and the matching bias is significant. The factors live in `data/config.json` (LaLiga only), are applied in `frp.prediction._entry` (λ × goal factor before the blend, draws × factor after it) and mirrored in the website's `matchMatrix`. A new `python -m frp drift [--telegram]` runs in the Monday branch of the workflow.

**Tech Stack:** Python 3.12 (numpy), plain ES modules, pytest, node:test.

**Spec:** `docs/superpowers/specs/2026-12-24-results-and-drift-design.md` (Part 2).

## Global Constraints

- One miss never moves the model: a factor changes only if the bias's 95% bootstrap CI excludes 0 **and** the factor chosen on the first 2/3 of the season improves exact-score log-lik on the last 1/3.
- Factors bounded to [0.85, 1.15], grid step 0.025; default 1.0; re-checked weekly, back to 1.0 when the bias goes.
- LaLiga only (production matrices exist there); Champions League / Copa / Premier League are reported (draw and home-win rates from the logged 1X2) but never corrected.
- `backtest` must keep the drift factors when it rewrites `data/config.json`; Champions and Copa never inherit LaLiga's factors.
- Telegram only when a factor changes; `docs/EVALUATION.md` gets the weekly lines either way. No keys printed.

## Review Focus

1. Fewer than 60 finished matches in the season → no correction, report says "too few matches".
2. `data/config.json` written by an older version (no factor keys) → factors read as 1.0.
3. A factor that was applied and the bias then disappears → back to 1.0 and a Telegram message saying so.
4. Website gap line ("it beats X by …") after a draw factor ≠ 1 → JS matrix equals Python's (`draw_factor` in the match JSON).
5. Monday run with no Telegram secrets → report printed, exit 0, config still written.

---

### Task 1: Factors in config and in the prediction (Python + JS mirror)

**Files:** `frp/config.py` (`_DEFAULTS` gains `goal_factor`/`draw_factor` = 1.0; not inherited from LaLiga), `frp/cli.py` (`cmd_backtest` merges into the existing config; `_predict_laliga` passes `cfg["goal_factor"], cfg["draw_factor"]` to `predict`), `frp/prediction.py` (`predict(..., goal_factor=1.0, draw_factor=1.0)` → `_entry`), `site/app.js` (`matchMatrix` applies `adjustDraws(m, p.draw_factor)` after the blend when present). Tests: `tests/test_config.py`, `tests/test_prediction.py`, `site/test/calc.test.mjs` or a new JS test.

**Interfaces:** `_entry(..., goal_factor=1.0, draw_factor=1.0)`: λ home/away × `goal_factor` (market or model λ) before `matrix`/`blend`; after the blend at 90', `adjust_draws(m, draw_factor)` if ≠ 1; JSON gains `"draw_factor"` only when ≠ 1 and `"lambda"` holds the corrected λ; shown 1X2 = the matrix's when `draw_factor` ≠ 1.

- [ ] Tests: `test_factors_default_to_one_and_are_not_inherited` (config with LaLiga factors 0.95 → Champions 1.0); `test_backtest_keeps_drift_factors` (write config with factors, run the merge helper, factors kept); `test_entry_applies_goal_and_draw_factors` (same inputs, factors 1.1/1.1 → more total goals and higher draw probability; JSON `draw_factor` 1.1; factors 1.0 → identical to today's output, no `draw_factor` key); JS: a match JSON with `draw_factor` rebuilt by the mirror gives the same best-pick expected points as Python's (fixture from Python test output).
- [ ] RED, implement, GREEN, full suites, commit.

### Task 2: `frp/drift.py` — measure, choose, decide

**Files:** create `frp/drift.py`; test `tests/test_drift.py`.

**Interfaces:**
- `season_rows(preds) -> list[Row]` where `Row = (date, lh, la, rho, p_market, actual)` from `Prediction`s with market goals params (others skipped).
- `row_matrix(row, goal_factor, draw_factor, model_weight=0.5) -> np.ndarray`: `matrix(lh·g, la·g, rho)` → `blend(·, p_market, w)` → `adjust_draws(·, d)` (exactly `_entry`'s order).
- `biases(rows) -> dict[str, (mean, lo, hi)]` for `goals` (actual − predicted total), `draws` (actual − P(X)), `home` (actual − P(1)), `points` (points − expected points of the pick), bootstrap 2,000, seeded.
- `decide(rows, current: dict) -> Decision` with `goal_factor`, `draw_factor`, `reason` (one line per factor), `changed: bool`; < 60 rows → keep 1.0 with reason "too few matches".
- `report(decision, biases, logged) -> str` (English, the Telegram text; numbers like "expected 2.71 goals per match, 2.48 happened over 168 matches").

- [ ] Tests with synthetic rows (no network): unbiased simulated season (results drawn from the matrices themselves, seeded) → factors stay 1.0; season whose actual goals are drawn from λ × 0.85 → goal factor < 1 chosen and kept; a draw-inflated season → draw factor > 1; < 60 rows → 1.0 and the reason; a factor currently 0.95 with an unbiased season → back to 1.0, `changed` True; bounds respected.
- [ ] RED, implement, GREEN, commit.

### Task 3: `python -m frp drift`, workflow, docs

**Files:** `frp/cli.py` (`drift` sub-command: builds the walk-forward for the current season with the configured ξ, calls `decide`, writes the factors into `data/config.json`, appends a "Drift (weekly)" section to `docs/EVALUATION.md` via a marker, sends `report` to Telegram only when `changed` and `--telegram`), `.github/workflows/predicciones.yml` (Monday branch: `python -m frp drift --telegram` before `compare`), docs (`PROGRESS`, `DECISIONS`, `HANDOFF` if it lists commands). Test: `tests/test_drift.py::test_cmd_drift_writes_config_and_skips_telegram_without_change` (monkeypatched predictions and Telegram).

- [ ] RED, implement, GREEN, run `python -m frp drift` locally once on the real data and read the report; full suites; commit; push; check the workflow file parses (the `tests` workflow run is green).
