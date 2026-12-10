# Phase 0 + Phase 1 (usable LaLiga): implementation plan

> **For agents:** REQUIRED SUB-SKILL: use superpowers:subagent-driven-development or superpowers:executing-plans to execute this plan task by task. Steps use checkboxes (`- [ ]`) for tracking.
> Once approved, this plan is copied to `docs/superpowers/plans/2026-12-07-phase-0-1-laliga.md` in the repo.
>
> Identifiers below use the current (English) names; the code was originally written with Spanish names and translated on 2026-12-10.

## Context

Adrián wants a co-pilot for his Kicktipp pool. The design is approved and pushed to https://github.com/Adri4you101/football-result-predictor. The repo only has documentation (README, CLAUDE.md, docs/). This plan covers:
- **phase 0**: checking the free sources;
- **phase 1**: a green mobile website with the LaLiga matchday. For each match it shows the 1X2 in %, the 3 most likely scores and the score with the most expected points under his rules.

It updates itself every day with GitHub Actions and is published on GitHub Pages. Champions League/Copa, lineups with Telegram alerts, the prediction log and the bar pool come in later plans.

**Goal:** first usable LaLiga version from the phone, with accuracy measured and published.

**Architecture:** a Python package `frp`, with three commands:
- downloads the football-data.co.uk history (results + odds) and the football-data.org fixtures;
- fits its own Dixon-Coles with time weighting, blends it with the odds' implied probabilities and writes `site/data/laliga.json`;
- runs a backtest.

A static website without a build step (HTML + JS in ES modules) reads that JSON and recomputes in the browser when the manual adjustments are pressed.

**Stack:** Python ≥3.12 (CI on 3.12), numpy, scipy, pandas, httpx, pytest; vanilla JS with `node --test`; GitHub Actions and Pages.

**Design:** `docs/superpowers/specs/2026-12-07-pool-predictor-design.md`

## Global constraints
- €0 cost. No keys in the repo: `FOOTBALL_DATA_ORG_TOKEN` as an Actions secret or in `.env` (ignored).
- Points rules: **win** 2 for tendency, 3 for difference and 6 for exact; **draw** 3 for tendency and 6 for exact. LaLiga is scored at 90 minutes.
- Don't show accuracy figures that haven't been measured; every evaluation with temporal validation, without using future data.
- Simple, green look (`#14532d` main, `#16a34a` / `#eab308` / `#dc2626` for 1/X/2), like the `movil-v1` sketch.
- Interface texts in Spanish *(switched to English on 2026-12-10)*; times in `Europe/Madrid`.
- No scraping of Flashscore, Forebet, BeSoccer or Transfermarkt.
- **No key or token in the repo, in the history, in the logs or on the website.**
  - Keys are read only from environment variables: `.env` locally (ignored, with an `.env.example` without values) and Actions secrets in CI.
  - They never go in `laliga.json` or in URLs that end up in logs; headers are hidden in `httpx` errors.
  - **gitleaks** runs in CI on every push and as a pre-commit hook locally.
  - Adrián is asked to enable *Secret scanning* and *Push protection* on the repo.
- **Trivy:** left for later. Note it in `docs/BACKLOG.md` (dependency and repo scan with Trivy in CI).
- Each task updates `docs/PROGRESS.md` (and `DECISIONS.md` / `SOURCES.md` if relevant) **in the same commit**, and pushes.

## Review focus (what's most likely to fail and no "normal" test covers)
1. **Different team names across sources** (e.g. "Ath Madrid" against "Club Atlético de Madrid"). It must fail with a clear error stating the unknown name; never silently lose matches. Test in task 3.
2. **Newly promoted team with no Primera history.** It must give a finite prediction, close to the league average, without breaking. Test in task 5.
3. **Match without odds in `fixtures.csv`** (not published yet or postponed). Shown with the model only and the "no odds" tag. Test in task 8.
4. **Time zone and daylight saving.** A match at 21:00 Madrid time in winter is at 20:00 UTC; the list shows it at 21:00. Test in task 9.
5. **A source failing in the daily run.** The last valid JSON is kept (atomic write), the workflow fails visibly and the website shows "Updated: <date>". Test in task 8.

---

### Task 1: Project skeleton + source check (phase 0)

**Files:**
- Create `pyproject.toml` with:
  - project `football-result-predictor` and package `frp`;
  - dependencies numpy, scipy, pandas, httpx; dev: pytest;
  - `requires-python >=3.12`.
- Create `frp/__init__.py`, `frp/__main__.py` (calls `frp.cli.main`), `frp/cli.py` (argparse, empty subcommands `update`, `predict`, `backtest`) and `tests/test_cli.py`.
- Create `scripts/check_sources.py`. It's a manual probe, without tests:
  - reads the keys from `.env`;
  - with API-Football, queries the seasons of league 140 (LaLiga) and 143 (Copa), and tries `fixtures?ids=a-b-c` with lineups;
  - with football-data.org, queries `competitions/PD/matches?status=SCHEDULED`;
  - with football-data.co.uk, downloads `mmz4281/2627/SP1.csv` and `fixtures.csv`;
  - with The Odds API, queries `sports/soccer_spain_la_liga/odds` if there's a key;
  - a source without a key is skipped with a warning.
- Modify `docs/SOURCES.md` and `docs/PROGRESS.md`.
- Security:
  - create `.env.example` with `FOOTBALL_DATA_ORG_TOKEN=`, `API_FOOTBALL_KEY=` and `ODDS_API_KEY=`, all empty;
  - check that `.gitignore` includes `.env`;
  - create `frp/config.py` with `secret(name: str) -> str | None`, which reads from the environment or `.env` without external dependencies and never prints the value;
  - create `.pre-commit-config.yaml` with the gitleaks hook and `.github/workflows/security.yml` (gitleaks-action on push and PR, with full history: `fetch-depth: 0`);
  - create `docs/BACKLOG.md` with "Add Trivy (dependency and repo scan) in CI".
- [ ] Test `test_secret_is_not_printed`: with `FOOTBALL_DATA_ORG_TOKEN=secret123`, `secret(...)` returns the value and `capsys` doesn't capture "secret123".
- [ ] Test `test_cli_without_arguments_shows_help`: `python -m frp` exits with a code ≠0 and shows "update" in the help.
- [ ] Run `python -m venv .venv && .venv/bin/pip install -e '.[dev]' && .venv/bin/pytest`. Expected result: the test passes after implementing `cli.main`.
- [ ] Run `python scripts/check_sources.py` with the keys Adrián has provided. Copy the real result to the table in `docs/SOURCES.md` and note in `DECISIONS.md` whether plan B (ESPN or Sofascore) is needed for later phases.
- [ ] Commit `chore: Python skeleton and source check` and push.

### Task 2: Kicktipp scoring and best prediction

**Files:** create `frp/kicktipp.py` and `tests/test_kicktipp.py`.
**Produces:**
- `points(pred: tuple[int,int], actual: tuple[int,int]) -> int`
- `expected_points(pred, matrix: np.ndarray) -> float`, where `matrix[i, j]` = P(home i, away j)
- `best_prediction(matrix, max_goals: int = 5) -> tuple[tuple[int,int], float]`

- [ ] Tests `test_points_table`:
  - `points((2,1),(2,1))==6`
  - `((2,1),(3,2))==3`
  - `((2,1),(1,0))==3`
  - `((2,1),(2,0))==2`
  - `((2,1),(1,2))==0`
  - `((1,1),(1,1))==6`
  - `((1,1),(0,0))==3`
  - `((1,1),(1,0))==0`
  - `((0,2),(1,3))==3`
- [ ] Test `test_best_is_not_the_most_likely`: a matrix with P(1,1)=0.20 and 0.16 in each of (1,0), (2,1), (2,0), (3,1) and (3,0). The expected result is `((2,0), approx 2.40)`. This fixes the tie-break rule: with the same expected points the one with higher probability wins, and if still tied, the one with fewer total goals; if still tied, the one with fewer home goals. Also, `expected_points((1,1), m) == approx(1.20)`.
- [ ] Run `pytest tests/test_kicktipp.py`: FAILS → implement → PASSES.
- [ ] Commit `feat: Kicktipp scoring and best prediction` and push.

### Task 3: History and team names

**Files:** create `frp/teams.py`, `frp/sources/__init__.py`, `frp/sources/couk.py`, `tests/fixtures/SP1_mini.csv` (about 8 rows with the real co.uk header and dates in `dd/mm/yy` and `dd/mm/yyyy` format), `tests/test_teams.py` and `tests/test_couk.py`.
**Produces:**
- `normalize(name: str) -> str`, which raises `UnknownTeam(name)` if it doesn't know it. `ALIASES: dict[str,str]` covers the 20 teams of 2026/27 and those of previous seasons, with co.uk's and football-data.org's names.
- `download_seasons(seasons: list[str], dest: Path, league="SP1") -> list[Path]`. URL: `https://www.football-data.co.uk/mmz4281/{season}/{league}.csv`. Default seasons: `["2324","2425","2526","2627"]`. Saved in `data/raw/`.
- `load_matches(paths: list[Path]) -> pd.DataFrame`, with the columns `date` (date), `home`, `away`, `home_goals`, `away_goals`, `odds_1`, `odds_x`, `odds_2`:
  - odds in order of preference: Pinnacle closing (`PSCH/PSCD/PSCA`) → Pinnacle (`PSH…`) → average (`AvgH…`) → `B365H…` → NaN;
  - read with `encoding="latin-1"`;
  - rows without goals are dropped.

- [ ] Tests:
  - `test_normalize_aliases`: "Ath Madrid" → "Atlético de Madrid"; "Club Atlético de Madrid" → "Atlético de Madrid"; "Ath Bilbao" → "Athletic Club".
  - `test_normalize_unknown_fails`: `pytest.raises(UnknownTeam, match="Made Up Team")`.
  - `test_load_matches_dates_and_odds`: both date forms are read correctly; if PSC* is missing, Avg* is used.
- [ ] Run pytest: FAILS → implement → PASSES.
- [ ] Commit `feat: co.uk history loading and team normalisation` and push.

### Task 4: Upcoming matches and their odds

**Files:** create `frp/sources/fdorg.py`, `tests/fixtures/fdorg_matches.json` (recorded, trimmed response, with a `POSTPONED` match), `tests/fixtures/fixtures_mini.csv` and `tests/test_upcoming.py`.
**Produces:**
- `@dataclass Match(id: int, start_utc: datetime, home: str, away: str, matchday: int | None)`
- `upcoming_matches(token: str, days: int = 10, client: httpx.Client | None = None) -> list[Match]`:
  - GET `https://api.football-data.org/v4/competitions/PD/matches` with `dateFrom`/`dateTo` and the `X-Auth-Token` header;
  - only `SCHEDULED` and `TIMED` statuses;
  - normalised names.
- `upcoming_odds(fixtures_csv_path: Path) -> dict[tuple[str,str], tuple[float,float,float]]`, filtering `Div == "SP1"`.
- `download_fixtures(dest: Path) -> Path` (`https://www.football-data.co.uk/fixtures.csv`).

- [ ] Tests:
  - `test_upcoming_filters_postponed_and_normalizes`, with `httpx.MockTransport`: returns 2 matches, without the postponed one, with `start_utc` in UTC.
  - `test_upcoming_odds_sp1_only`.
- [ ] Run pytest: FAILS → implement → PASSES.
- [ ] Commit `feat: football-data.org fixtures and odds of upcoming matches` and push.

### Task 5: Dixon-Coles model

**Files:** create `frp/model/__init__.py`, `frp/model/dixon_coles.py` and `tests/test_dixon_coles.py`.
**Produces:**
- `@dataclass DCModel(attack: dict[str,float], defence: dict[str,float], home_advantage: float, rho: float)`
- `fit(matches: pd.DataFrame, ref_date: date, xi: float = 0.0019, ridge: float = 0.05) -> DCModel`:
  - Dixon-Coles log-likelihood with weights `exp(-xi·days)`;
  - L2 penalty `ridge·Σ(attack² + defence²)`, which pulls teams with little data towards the mean;
  - optimisation with `scipy.optimize.minimize` (L-BFGS-B);
  - constraint Σ attack = 0, applied by centring the parameters;
  - matches with `date >= ref_date` are ignored.
- `lambdas(model, home, away) -> tuple[float,float]`. An unknown team counts with attack and defence 0, i.e. the mean.
- `matrix(lambda_home, lambda_away, rho, max_goals: int = 10) -> np.ndarray`, with the τ correction on 0-0, 1-0, 0-1 and 1-1, normalised to sum to 1.

- [ ] Tests:
  - `test_recovers_synthetic_parameters`: 6 teams, 3 seasons simulated with seed 42 from known parameters. The strong team's attack is greater than the weak one's, and the home advantage is between 0.1 and 0.5.
  - `test_matrix_sums_to_one`.
  - `test_negative_rho_raises_low_draws`: with rho=-0.1, P(0,0) and P(1,1) are greater than with rho=0.
  - `test_team_without_history_is_finite_and_average` (focus 2): with a promoted team, `lambdas` are finite and within ±20% of the league average.
  - `test_ignores_future`: matches after `ref_date` with 9-9 don't change the fit.
- [ ] Run pytest: FAILS → implement → PASSES.
- [ ] Commit `feat: Dixon-Coles model with time weighting` and push.

### Task 6: Blending with the odds

**Files:** create `frp/model/market.py` and `tests/test_market.py`.
**Produces:**
- `implied_probs(c1, cx, c2) -> tuple[float,float,float] | None`: removes the bookmaker's margin by spreading it proportionally; returns `None` if any odds are missing or NaN.
- `blend(matrix, p_market, model_weight: float) -> np.ndarray`:
  - rescales the home / draw / away regions so they add up to `weight·model + (1−weight)·market`;
  - keeps the proportions within each region;
  - if `p_market is None`, returns the matrix unchanged.

- [ ] Tests:
  - `test_implied_sum_to_one` with (2.0; 3.5; 4.0);
  - `test_implied_none_if_missing`;
  - `test_blend_weight_zero_is_market`;
  - `test_blend_weight_one_is_identity`;
  - `test_blend_keeps_proportions_within_region`.
- [ ] Run pytest: FAILS → implement → PASSES.
- [ ] Commit `feat: blend of the model with market probabilities` and push.

### Task 7: Backtest and weight choice

**Files:** create `frp/evaluation.py` and `tests/test_evaluation.py`; modify `frp/cli.py` (`backtest` subcommand). Generates `docs/EVALUATION.md`.
**Consumes:** tasks 2, 3, 5 and 6.
**Produces:**
- `@dataclass Summary(n: int, hit_1x2: float, hit_exact: float, mean_points: float, log_loss: float)`
- `backtest(matches, since: date, model_weight: float, xi: float = 0.0019) -> Summary`:
  - for each week since `since`, refits with the matches before that week's Monday;
  - predicts the `best_prediction` of the blended matrix.
- `choose_weight(matches, since, weights=tuple(i/10 for i in range(11))) -> float`: chooses the one with the most `mean_points`; on a tie, the one with the lowest `log_loss`.
- `python -m frp backtest` writes a table with four rows to `docs/EVALUATION.md`:
  - model (weight 1);
  - market (weight 0);
  - blend (chosen weight);
  - naive reference: "2-1 to the market favourite, 1-1 if there are no odds".

  It evaluates the full 2025/26 season plus what's been played of 2026/27, next to Adrián's baseline (60% 1X2 and 11.7% exact). It saves the chosen weight in `data/config.json` as `{"model_weight": x, "xi": 0.0019}`.

- [ ] Tests:
  - `test_backtest_without_leakage`: adding absurd results with a future date doesn't change the `Summary`.
  - `test_summary_counts_correctly`: 4 matches with known predictions give `hit_1x2 == 0.75` and exact `mean_points`.
- [ ] Run `pytest`, then `python -m frp update && python -m frp backtest`. Check that `EVALUATION.md` has the 4 rows with real figures.
- [ ] Commit `feat: temporal backtest and model/market weight` (includes `EVALUATION.md` and `config.json`) and push.

### Task 8: Matchday prediction and JSON for the website

**Files:** create `frp/prediction.py` and `tests/test_prediction.py`; modify `frp/cli.py` (`update`: downloads co.uk + fixtures.csv; `predict`: reads the token from the environment and writes JSON).
**Produces:**
- `predict(model: DCModel, matches: list[Match], odds: dict, model_weight: float, history: pd.DataFrame) -> dict` with this exact schema:

```json
{"updated": "2026-12-08T06:17:00Z", "competition": "LaLiga",
 "matches": [{"id": 1, "start_utc": "...Z", "home": "...", "away": "...", "matchday": 16,
   "prob": {"1": 0.44, "X": 0.25, "2": 0.31},
   "top3": [{"score": "1-1", "p": 0.12}, ...],
   "best": {"score": "2-1", "expected_points": 1.61, "most_likely": "1-1"},
   "lambda": {"home": 1.52, "away": 1.08}, "rho": -0.07, "model_weight": 0.6,
   "odds": {"1": 2.1, "X": 3.4, "2": 3.6} | null,
   "profile": {"home": {"gf_home": 2.1, "ga_home": 0.9, "last5": "WWDLW"},
               "away": {"gf_away": 1.3, "ga_away": 1.4, "last5": "LWWDD"}}}]}
```

- `write_json_atomic(data: dict, path: Path) -> None`: writes to `path.with_suffix(".tmp")` and then does `os.replace`.

- [ ] Tests:
  - `test_schema_and_probabilities`: `prob` sums to 1 ±1e-6 and `top3` is sorted from highest to lowest.
  - `test_without_odds_uses_model_only` (focus 3): `odds is None` and `prob` equals the pure model's.
  - `test_atomic_write_keeps_previous` (focus 5): if serialisation fails (a non-serialisable object), the previous file stays intact.
- [ ] Run `pytest`, then `FOOTBALL_DATA_ORG_TOKEN=… python -m frp predict`. Check that `site/data/laliga.json` has the real matches of the next matchday.
- [ ] Commit `feat: matchday prediction in JSON` and push.

### Task 9: Mobile website (list + detail + adjustments)

**Files:** create `site/index.html`, `site/styles.css`, `site/app.js`, `site/calc.js` and `site/test/calc.test.mjs`.
- `calc.js` is an ES module with `matrix(lh, la, rho, max=10)`, `blend(m, pMarket, weight)`, `points(pred, actual)`, `bestPrediction(m)`, `top3(m)` and `prob1x2(m)`. It mirrors tasks 2, 5 and 6, with the same tie-break rule.
- `app.js`:
  - tabs LaLiga (active) and Champions / Copa / Bar (disabled, "Coming soon");
  - list like the sketch: large recommended score, 1X2 bar with %, Madrid time;
  - detail at `#/p/<id>`: 1X2, "Best for Kicktipp" with expected points and an "It beats <most likely> by X pts" line if they differ, top 3, team profiles (GF/GA and last 5) and adjustment chips per team;
  - footer with "Updated: <Madrid date and time>".
- Chips. The factors on λ are **provisional** and will be calibrated in phase 4; they're constants in `app.js` and noted in `DECISIONS.md`:
  - top scorer out: own λ ×0.85;
  - key defender out: rival λ ×1.10;
  - rotation: own ×0.92 and rival ×1.05;
  - nothing at stake: own ×0.95 and rival ×1.05.

- [ ] Tests:
  - `calc.test.mjs`: the same `points` table as task 2; the `bestPrediction` case → "2-0" with 2.40; `matrix` sums to 1.
  - A time-format test (focus 4): `formatTime("2026-12-08T20:00:00Z") === "Tue 21:00"`.
- [ ] Run `node --test site/test`: FAILS → implement → PASSES.
- [ ] Run `python -m http.server -d site 8000` and check the mobile view (Playwright at 390×844, screenshot): the list and the detail look like the sketch, and pressing a chip changes the numbers.
- [ ] Commit `feat: mobile matchday website` and push.

### Task 10: Automation on GitHub

**Files:**
- Create `.github/workflows/tests.yml`: on push and PR runs `pytest` and `node --test site/test`.
- Create `.github/workflows/predicciones.yml`:
  - `schedule: "17 6 * * *"` + `workflow_dispatch`; permissions `contents: write`, `pages: write`, `id-token: write`;
  - steps: Python 3.12 → `pip install -e .` → `python -m frp update && python -m frp predict` → commit of `data/` and `site/data/` as `github-actions[bot]` if there are changes → `actions/upload-pages-artifact` of `site/` → `actions/deploy-pages`;
  - the `FOOTBALL_DATA_ORG_TOKEN` secret.
- Modify `README.md` (link to the website and to `EVALUATION.md`) and `docs/PROGRESS.md` (phase 1 done and the next plan).
- [ ] Adrián's steps, asked for explicitly:
  - in Settings → Pages, set Source: **GitHub Actions**;
  - in Settings → Secrets → Actions, add `FOOTBALL_DATA_ORG_TOKEN`;
  - in Settings → Code security, enable *Secret scanning* and *Push protection*.
- [ ] Check that neither the workflow log nor `site/data/laliga.json` contain the token: `grep` for the value in the artifact, which must give 0 results (Actions also masks secrets in logs).
- [ ] Launch `predictions` by hand. It should finish green and https://adri4you101.github.io/football-result-predictor/ should load the matchday on the phone.
- [ ] Commit `ci: tests and daily prediction with Pages deployment` and push.

---

## End-to-end verification
1. `pytest` and `node --test site/test` green, locally and in CI.
2. `python -m frp update && python -m frp backtest && python -m frp predict`: `docs/EVALUATION.md` has real figures compared with Adrián's baseline, and `site/data/laliga.json` has the next matchday.
3. Website published and open on Adrián's phone: every match has 1X2, top 3 and Kicktipp recommendation; the chips recompute.
4. The next day, the scheduled run has updated again ("Updated:" with the new date).

## What I need from Adrián
- The free **football-data.org** key (essential for phase 1).
- Optional for phase 0: the free **API-Football** and **The Odds API** keys.
- Enable Pages and add the secret (task 10).

## Recommended execution
**Native**: I implement the tasks in this session and at the end an independent reviewer goes over the whole branch. The 10 tasks are sequential and highly dependent on the interfaces of the previous ones, and an error shows up straight away in the backtest and on the website, so task-by-task review adds little for its cost.
