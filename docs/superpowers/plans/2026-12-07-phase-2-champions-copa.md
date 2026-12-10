# Phase 2 (Champions League + Copa del Rey): implementation plan

> **For agents:** REQUIRED SUB-SKILL: superpowers:executing-plans. Steps with checkboxes `- [ ]`.
>
> Identifiers below use the current (English) names; the code was originally written with Spanish names and translated on 2026-12-10.

**Goal:** the website's Champions and Copa tabs work just like LaLiga, with the result Kicktipp scores in each competition.

**Architecture:**
- A single new source, free and without a key: ESPN's unofficial scoreboard JSON (`site.api.espn.com/apis/site/v2/sports/soccer/{uefa.champions|esp.copa_del_rey}/scoreboard?dates=YYYYMMDD`). It gives matches, results, round (`season.slug`), first or second leg (`notes`), extra time and penalties (`STATUS_FINAL_AET/PEN`, `shootoutScore`) and DraftKings odds in American format.
- A single Dixon-Coles is fitted with LaLiga + Champions League + Copa, with its own goal level per competition, no home advantage at neutral grounds and a lower-division "prior" for Copa teams without history.
- In knockouts, the 90' matrix is transformed into the "after penalties" matrix.

**Design:** `docs/superpowers/specs/2026-12-07-pool-predictor-design.md` (§1 rules, §7 phase 2).

## Global constraints
- Those of phase 1: €0 cost, no keys in the repo, temporal validation, green and simple, Madrid times.
- Kicktipp scores **the Champions League and Copa after penalties**, and **the shootout goals are added** (confirmed in Kicktipp's help: 2-2 with 6-5 on penalties = 8:7). **LaLiga is scored at 90'.**
- Champions League league phase: no extra time, so the 90' result is the final one.
- Single-match knockout (Copa from the round of 16 to the quarter-finals, and the final): if it's a draw at 90', extra time is played.
- First leg of a two-legged tie: there's never extra time.
- Second leg: there's extra time if the aggregate is level after 90'; if still level after extra time, penalties.
- Final: neutral ground (no home advantage).

## Review focus
1. A second leg whose first leg isn't in the data must give a 90' prediction with the "first leg unknown" warning, without breaking.
2. A lower-division Copa team (no history) is treated as weaker than the Primera average, not as an average one.
3. ESPN names of Spanish teams ("Atlético Madrid", "Racing Santander"…) must be unified with co.uk's; if a LaLiga team appears with a new name, the names test must fail, not silently duplicate it.
4. American odds: +150 → 2.50 and −200 → 1.50; if missing, only the model is used.
5. An ESPN failure during the daily run must not take LaLiga down: each competition is written separately and its last JSON is kept.

---

### Task 1: ESPN client
**Files:** `frp/sources/espn.py`, `tests/fixtures/espn_*.json` (real, trimmed responses: league phase, second leg with extra time and a match with penalties) and `tests/test_espn.py`. `frp/teams.py` is modified (ESPN variants).

**Produces:**
- `@dataclass EspnMatch(id: str, competition: str, start_utc: datetime, home: str, away: str, round: str, leg: int | None, neutral: bool, status: str, home_goals: int | None, away_goals: int | None, home_penalties: int | None, away_penalties: int | None, odds: tuple[float,float,float] | None)`. `leg` is 1 in the first leg, 2 in the second leg and `None` in a single match.
- `parse_scoreboard(json: dict, competition: str) -> list[EspnMatch]`
- `day_matches(espn_league: str, day: date, client) -> list[EspnMatch]`
- `american_to_decimal(ml: int) -> float`
- `team_name(espn_name: str) -> str`: tries `normalize` and, if it doesn't know it, returns the ESPN name as is (foreign and lower-division teams).

**Tests:**
- `test_parses_league_phase`
- `test_parses_second_leg_with_extra_time`: `leg == 2`, `status == "AET"`
- `test_parses_penalties`: 2-2 with 4-3 on penalties
- `test_american_to_decimal`: 150 → 2.5 and −200 → 1.5
- `test_spanish_espn_names` (focus 3): the ESPN names of the 29 LaLiga teams in the history normalise to their canonical name.

### Task 2: ESPN history in cache
**Files:** `frp/sources/espn.py` and `tests/test_espn_history.py`.

**Produces:**
- `download_range(espn_league, start: date, end: date, folder: Path, client) -> None`: one JSON per day in `data/raw/espn/{league}/{YYYYMMDD}.json`. Days more than 7 days old that were already downloaded aren't requested again.
- `load(folder) -> list[EspnMatch]`
- `to_dataframe(matches) -> pd.DataFrame`: the co.uk columns plus `competition`, `neutral`, `round` and `leg`. Only includes matches finished **at 90'**: AET/PEN are excluded, because ESPN doesn't give the 90' score.

**Tests:**
- `test_cache_does_not_repeat_old_days`, with `MockTransport` counting calls;
- `test_dataframe_excludes_extra_time`.

### Task 3: Multi-competition model
**Files:** `frp/model/dixon_coles.py` and `tests/test_dixon_coles.py`.

**Backward-compatible changes:**
- `DCModel` gains `level: dict[str, float]` (log-goals offset per competition, with LaLiga = 0) and `home_advantage` only applies if `neutral` is false.
- `fit` uses the `competition`/`neutral` columns if they exist; otherwise everything counts as LaLiga and not neutral.
- `lambdas(model, home, away, competition="LaLiga", neutral=False)`.
- An unknown Copa team gets `LOWER_DIVISION_PRIOR = (-0.4, +0.4)` (attack, defence).

**Tests:**
- `test_level_per_competition`: with synthetic data where the "Champions" has +0.3 log-goals, `level["Champions"]` ends up between 0.15 and 0.45;
- `test_neutral_without_advantage`;
- `test_unknown_copa_team_is_lower_division` (focus 2);
- phase 1 tests stay green.

### Task 4: After-penalties matrix
**Files:** `frp/model/knockout.py` and `tests/test_knockout.py`.

**Produces:**
- `final_matrix(m90, lh, la, extra_time_if_difference: int | None, max_goals=15) -> np.ndarray`:
  - with `None` (no extra time possible) returns `m90` enlarged;
  - otherwise, for each cell `(i, j)` with `i - j == d` adds extra-time goals ~ Poisson(λ/3) for each team; if still `i' - j' == d`, adds a penalty shootout according to `SHOOTOUTS`, a fixed distribution of shootout scores (4-3, 5-4, 4-2, 3-2, 5-3, 3-1, 6-5, 7-6, 2-0…), with 50% wins for each team.
- `extra_time_difference(round, leg, first_leg: tuple[int,int] | None, first_leg_home_is_away: bool) -> int | None`: `None` in the league phase and in first legs; 0 in a single match; in the second leg, the value that levels the aggregate. Without first-leg data, `None` and a warning (focus 1).

**Tests:**
- `test_single_match_has_no_draws`: the probability of a final draw is 0 and the total mass is 1;
- `test_kicktipp_example`: the 8-7 cell only receives mass from a 2-2;
- `test_second_leg_after_2_0_first_leg`: extra time is applied to the second-leg cells with `i - j == 2` when the second-leg home side lost the first leg 0-2;
- `test_league_phase_identity`.

### Task 5: Backtest per competition
**Files:** `frp/evaluation.py`, `frp/cli.py` and `tests/test_evaluation.py`.
- `predictions` accepts `competition` and applies `final_matrix` when relevant. It's scored against the actual result after penalties (90' + extra time + shootout): for AET/PEN, ESPN's score plus the shootout is used.
- `data/config.json` becomes `{"LaLiga": {...}, "Champions": {...}, "Copa": {...}}`; the old format is still read.
- Champions League: the weight is chosen with 2024/25 + 2025/26 and measured in 2026/27. The Copa, with fewer than 60 matches, uses the Champions League weight.
- `docs/EVALUATION.md` gains a section per competition.

**Test:** `test_config_old_format`.

### Task 6: Multi-competition prediction
**Files:** `frp/prediction.py`, `frp/cli.py` and `tests/test_prediction.py`.
- `predict(..., competition, knockouts: dict[id, info] | None)` writes `site/data/{laliga,champions,copa}.json` with the same schema plus `"knockout": {"type": "league"|"first_leg"|"second_leg"|"single"|"final", "first_leg": "2-1"|null, "warning": str|null}` and `"scored_after": "90"|"penalties"`.
- In `update`, ESPN for today−3 … today+10 plus the history since 2024-07-01, only the first time.
- Each competition goes in its own `try`, with a warning in the output and a code ≠0 at the end if any failed (focus 5).

**Test:** `test_knockout_json`.

### Task 7: Website
**Files:** `site/app.js`, `site/index.html`, `site/styles.css` and `site/test/calc.test.mjs`.
- The Champions and Copa tabs are enabled; each loads its JSON.
- In the knockout detail: "Kicktipp scores after penalties (shootout goals are added)" and the first leg if there is one.
- The adjustment chips are disabled in matches where there can be extra time, with the note "Adjustments at 90' only for now" (the JS mirror of `final_matrix` is pending).

**Test:** visual review with Playwright at 390×844.

### Task 8: Workflow and documentation
- `predicciones.yml` doesn't change steps (the new JSONs are inside `site/`).
- Update `PROGRESS`, `DECISIONS`, `SOURCES` and the `README`.
