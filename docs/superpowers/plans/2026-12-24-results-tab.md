# Results Tab Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A "Results" tab showing, per round, each logged match's frozen pick against the real result, the Kicktipp points, a luck-or-error verdict and the match stats; plus logging the Premier League's picks before Boxing Day.

**Architecture:** `frp/results.py` joins `data/model_log.csv` with the actual results (co.uk CSVs for LaLiga / Premier League, ESPN for Champions League / Copa) and their stats (co.uk columns; ESPN `summary` boxscore cached compactly in `data/raw/espn/summary_stats.json`), and writes `site/data/results.json` at the end of `predict`. The website renders it as its own tab with the existing list/detail layout.

**Tech Stack:** Python 3.12 (pandas, httpx), plain ES modules, node:test, pytest.

**Spec:** `docs/superpowers/specs/2026-12-24-results-and-drift-design.md` (Part 1 only; the drift alarm gets its own plan).

## Global Constraints

- €0: only co.uk and ESPN (free). BSD stats are never shown (licence).
- Code, docs and website in English; every website string in `site/i18n.js` in `en` and `es`.
- CSP `style-src 'self'`: no inline styles; widths via `data-w` + `applyWidths`.
- The website never calls third parties: stats travel inside `results.json`.
- `predict` must not fail because of this step (try/except like the crests step); tests never touch the network or the real `site/data/` (conftest stub).

## Review Focus

1. A logged match whose result isn't in the sources yet (played today, CSV not updated) → not in the tab yet, no crash.
2. A team name in the log that doesn't match co.uk's (e.g. "Atlético de Madrid" vs "Ath Madrid") → still paired via canonical names; unpaired → result missing, row skipped.
3. Copa match that went to extra time → Kicktipp's 90' score, not the final one.
4. A match with no stats (ESPN summary down) → row with result and points, no stats block, no verdict beyond ✓/✗.
5. An old browser with no `results.json` (404) → the tab shows its empty message.

---

### Task 1: Log the Premier League's picks (urgent, before 26 Dec 12:30 UTC)

**Files:** Modify `frp/picklog.py:13`; Test `tests/test_picklog.py`

- [ ] Write `test_premier_is_logged`: `rows_from({"premier": {"matches": [<one match dict as the website's>]}})` returns one row with `competition == "Premier"`.
- [ ] Run it: FAIL. Add `"premier": "Premier"` to `COMPETITIONS` (comment: keep after 27 Dec, the results tab reads its rows). Check `frp/cli.py`'s `read_data` / model-log step passes `premier.json` too; if not, add it. Run: PASS.
- [ ] Commit and push at once.

### Task 2: `frp/results.py` — join, stats, verdict

**Files:** Create `frp/results.py`; Test `tests/test_results.py`

**Interfaces (produces):**
- `verdict(pick: tuple[int,int], actual: tuple[int,int], stats: dict | None) -> str` → `"exact" | "hit" | "unlucky" | "wrong" | "tight" | "miss"` (`miss` = missed with no stats).
- `couk_results(paths, normalizer) -> dict[(date, home, away), dict]` with `score` (ints), `stats` = `{"shots": [h, a], "on_target": [h, a], "corners": [h, a], "xg": [h, a] | absent}`.
- `espn_stats(event_id: str, league: str, cache: dict, fetch) -> dict | None` → `{"shots", "on_target", "corners", "possession"}` (two-element lists) from `boxscore.teams[].statistics` names `totalShots`, `shotsOnTarget`, `wonCorners`, `possessionPct`, ordered home/away by `homeAway`; caches only when both teams have stats.
- `build(log_rows, couk: dict, espn: dict[str, EspnMatch], stats_for) -> dict` → `{"rounds": [...], "season": {...}}` (shape below).

Verdict rule (spec): points > 0 → `exact` (6) or `hit`; else with xG: `d = xg_home − xg_away`, with on-target only: `d = on_target_home − on_target_away` and margin 3 instead of 0.5; sign of pick `sp`, sign of actual `sa`; `d·sp ≥ margin` (stat favoured our side clearly) → `unlucky`; `d·sa ≥ margin` → `wrong`; else `tight`. A drawn pick (`sp = 0`): `|d| < margin` (the stats say it was even) → `unlucky`; `d·sa ≥ margin` → `wrong`; else `tight`.

JSON shape:
```
{"updated": iso, "season": {"matches", "points", "per_match", "hits", "exact"},
 "rounds": [{"key": "LaLiga · 17" | "Champions · 2026-12-09", "competition", "label_round": 17 | null, "date": first day,
             "points", "matches": [{"id", "competition", "start_utc", "home", "away", "pick", "result", "points",
                                     "verdict", "p": [p1, px, p2], "stats": {...} | null}]}]}
```
Rounds: LaLiga / Premier by `round` (matchday) when present, else by ISO week; most recent first.

- [ ] Tests (fixtures built in the test, no network): `test_verdict_rules` (hit 2-1 vs 1-0 → hit; exact; 2-1 vs 0-1 with xG 2.4/0.3 → unlucky; with xG 0.4/1.9 → wrong; with xG 1.1/1.0 → tight; no stats → miss; on-target margin 3 when no xG; drawn pick); `test_couk_results_reads_stats` (tiny CSV text with FTHG FTAG HS AS HST AST HC AC HxG AxG, names normalised, "Ath Madrid" → "Atlético de Madrid"); `test_espn_stats_orders_home_away_and_caches` (fake summary JSON with away team listed first); `test_build_joins_and_totals` (two LaLiga rows, one Copa AET row using `goals90`, one row without result → skipped; season totals; rounds newest first).
- [ ] Run: FAIL. Implement. Run: PASS. Commit.

### Task 3: Wire into `predict`

**Files:** Modify `frp/cli.py` (after the crests step); `tests/conftest.py` (autouse stub `_no_real_results` like `_no_real_crests`, skipped in `test_results`); Test `tests/test_results.py::test_update_writes_site_json`.

**Interfaces:** `update(out: Path, now, fetch=None) -> int` (matches written) in `frp/results.py`: reads `picklog.read_log()`, co.uk `RAW/SP1_*.csv` (`normalize`) and `RAW/europe/E0_*.csv` (`str.strip`), ESPN `load(ESPN/comp)`; stats cache `data/raw/espn/summary_stats.json` (versioned, compact: only the four numbers per event); writes with `write_json_atomic`.

- [ ] Test with temp paths and a fake fetch: writes the JSON, second run makes no fetch for cached events.
- [ ] `cmd_predict`: `print(f"Results: {n} matches")` / `print(f"Results: ERROR …")`, not counted as a failure.
- [ ] Full `pytest` passes and `git status` shows no change under `site/data/`. Commit.

### Task 4: Results tab on the website

**Files:** Modify `site/index.html` (tab after Bar: `<a class="tab" href="#/results" data-comp="results">`), `site/app.js` (`COMPS.results = { name, file: "data/results.json" }`, `resultsView(target, selected)`, routing like `bar` but with list/detail), `site/format.js` (pure helpers), `site/i18n.js`, `site/styles.css`; Test `site/test/results.test.mjs`.

**Interfaces:** `verdictTag(v) -> string` (HTML `<span class="tag v-{v}">` with `t("verdict_" + v)`, "" for unknown); `statRows(stats) -> string` (one row per present stat: label, home value, two-sided bar with `data-w`, away value; xG with one decimal, possession with "%").

Copy (en / es): tab "Results" / "Resultados"; `verdict_exact` "Exact ✓" / "Exacto ✓"; `verdict_hit` "✓"; `verdict_unlucky` "Unlucky" / "Mala suerte"; `verdict_wrong` "Model wrong" / "Fallo del modelo"; `verdict_tight` "Tight" / "Ajustado"; `verdict_miss` "✗"; `stat_shots` "Shots" / "Tiros"; `stat_on_target` "On target" / "A puerta"; `stat_corners` "Corners" / "Córners"; `stat_xg` "xG"; `stat_possession` "Possession" / "Posesión"; `season_line` "Season: {pts} pts in {n} matches ({avg} per match) · {hits} results · {exact} exact" / "Temporada: {pts} pts en {n} partidos ({avg} por partido) · {hits} signos · {exact} exactos"; `empty_results` "No finished matches with a logged pick yet." / "Todavía no hay partidos terminados con pronóstico guardado."; `our_pick` "Our pick" / "Nuestro pronóstico".

- [ ] JS tests: `verdictTag("unlucky")` contains the class and the translated label; unknown → ""; `statRows({xg: [2.4, 0.3], on_target: [7, 1]})` has two rows, widths summing to 100 per row, xG "2.4"; a zero-zero stat gives 50/50 widths; escaping not needed (numbers only) but non-numbers are skipped.
- [ ] Implement; list rows = crests + teams (`teamsLine`, short) + "pick → result" + points badge + verdict tag; round header with its points; detail = title, pick vs result, 1X2 we gave, verdict sentence, `statRows`.
- [ ] Browser check (Playwright, local server): phone and desktop, light/dark, en/es; no console errors. Commit.

### Task 5: Docs, data, deploy

- [ ] Run `predict` locally once so `site/data/results.json` exists; check a LaLiga row against `SP1_2627.csv` by hand.
- [ ] `docs/PROGRESS.md`, `docs/DECISIONS.md` (verdict thresholds), `docs/SOURCES.md` (ESPN summary), remove nothing of Premier logging from the "After 27 Dec" list (note it stays).
- [ ] Commit, push, wait for the deploy, check the live `results.json` and tab.
