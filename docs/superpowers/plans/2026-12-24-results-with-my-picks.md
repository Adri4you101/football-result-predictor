# Results With My Picks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The Results tab shows, per collapsible round, Adrián's pick (played matches only), the model's pick and the real result, with fair totals.

**Architecture:** `frp/results.py` gains a reader for `data/private/my_predictions.csv` and builds each match from the union of the model log and his picks, paired to finished matches in co.uk / ESPN; the guard (finished in our sources and kicked off before `now`) decides what of his is published. The website renders rounds as `<details>` blocks.

**Tech Stack:** Python 3.12, plain ES modules, pytest, node:test.

**Spec:** `docs/superpowers/specs/2026-12-24-results-with-my-picks-design.md`

## Global Constraints

- Never publish a pick of his for a match not found finished in our sources or not yet kicked off. His `note` column is never published.
- No private file present (public CI, fresh clone) → the tab works as before (model only), no error.
- Website strings in `en` and `es`; CSP rules as before; tests never read the real private CSV.

## Review Focus

1. A row of his for an unplayed match (even with a result typed in) → not in `results.json`.
2. A LaLiga pairing that also exists in last season's CSV → paired to this season's match only.
3. Champions League matchday numbering when a week has matches on Tue/Wed/Thu → one matchday.
4. A match he picked that the model also logged → one entry with both picks, not two.
5. Old `results.json` (no `mine` fields) cached in a browser → the tab still renders.

---

### Task 1: Data — his picks merged, guarded

**Files:** `frp/results.py`, `tests/test_results.py`.

**Interfaces:**
- `read_mine(path) -> list[dict]` (competition, matchday int|None, home, away, pick) — `[]` if the file is missing; LaLiga names through `normalize`.
- `build(log_rows, couk, espn, stats_for, mine=(), now=None, season_start=None)`: entries keyed `(competition, home, away)` within the season; each match dict gains `"mine": "1-1" | None`, `"mine_points": int | None`; `"pick"`, `"points"`, `"verdict"`, `"p"` become `None` when there is no model pick. Rounds gain `"mine_points"`, `"model_points"`, `"matchday"` (Champions League league phase numbered by ISO-week rank among the season's league-phase ESPN matches). `season` gains `"mine": {matches, points, per_match, hits, exact}`, `"model": {...}` and `"both": {matches, mine_points, model_points}` (same matches).
- `update(..., mine_path=Path("data/private/my_predictions.csv"))`.

- [ ] Tests: guard (a row for an unplayed or unknown match is dropped; a played one is kept; `note` never appears in the JSON); merge (log + mine on the same match → one entry with both); pre-model match (mine only, `pick` None); LaLiga pairing ignores last season's same fixture; Champions League matchday from week rank (Tue + Wed of one week = same matchday, next week = +1); totals mine / model / both; `update` without the private file = today's output shape with `mine` None.
- [ ] RED → implement → GREEN; full suite; commit.

### Task 2: Website — collapsible rounds, you / model / result

**Files:** `site/app.js` (`resultsList`, `resultsDetail`), `site/format.js` (pure helpers if any), `site/i18n.js`, `site/styles.css`, `site/test/results.test.mjs`.

Copy: `you` "You" / "Tú", `model` "Model" / "Modelo", `no_model` "no model pick yet" / "sin pronóstico del modelo", `round_points` "You {mine} pts · Model {model} pts" / "Tú {mine} pts · Modelo {model} pts", `season_mine` "You: {pts} pts in {n} ({avg} per match)" / "Tú: {pts} pts en {n} ({avg} por partido)", `season_model` "Model: {pts} pts in {n} ({avg})" / "Modelo: {pts} pts en {n} ({avg})", `season_both` "Same {n} matches: you {mine}, model {model}" / "En los mismos {n} partidos: tú {mine}, modelo {model}", `your_pick` "Your pick" / "Tu pronóstico".

- [ ] JS tests for a pure `pickLine(m)` helper in `format.js`: with both picks → "You 1-1 · Model 1-2 · Result 0-0"; mine only → no "Model"; model only → no "You"; escapes picks.
- [ ] Rounds as `<details class="round">` with `<summary>` header (label + round points), newest open; rows as now with `pickLine` and up to two badges (you / model); detail with your pick, model pick, result, both points, verdict, stats; header subtitle = `season_mine` · `season_model`; a line `season_both` at the top of the list.
- [ ] Browser check phone/desktop, light/dark, en/es; old JSON without `mine` still renders. Commit.

### Task 3: Data, docs, deploy

- [ ] Regenerate `site/data/results.json` locally with the private CSV; check by hand one early LaLiga matchday (mine only) and matchday 17 (both). Confirm no unplayed match of his appears.
- [ ] Docs: PROGRESS, DECISIONS (played-only publication). Push; wait for deploy; check the live tab.
