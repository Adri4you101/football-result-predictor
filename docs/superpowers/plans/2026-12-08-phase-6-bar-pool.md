# Phase 6 (bar pool): plan

> Execution: superpowers:executing-plans, `fase-6-bar` branch. The usual global constraints (€0 cost, no keys
> in the repo, temporal validation, TDD, `PROGRESS.md` in every commit).

**Bar pool rules:** only Saturday and Sunday matches; you have to get right at once the exact result of
Real Madrid's match, the exact result of Barça's and the 1X2 of CP Cacereño (Primera RFEF group 1). If one is
wrong there's no prize. That's why each pick is the **most likely** outcome of its match (not the one with most expected points), and
the probability of getting all three is shown (product, independent matches).

## Task 1: Primera RFEF group 1 data (TheSportsDB, public key `123`)
- `frp/sources/rfef.py`: `download_rfef(season, folder, client, rounds, pause)` → `data/raw/rfef/{season}.json`
  (trimmed list of matches per matchday with `eventsround`); a finished season is downloaded once (probing
  matchdays 1-60, because 2025/26 has odd numbering); the current one is refreshed daily only for matchdays that
  have matches without a result or dated in the last 10 days. Pause ≥ 2.5 s between requests (limit ~30/min).
- `load_rfef(folder) -> list[RfefMatch]` and `to_dataframe` (finished only) with `competition = "RFEF1"`.
- Times: `strTimestamp` is in UTC (checked with Sevilla–Málaga).
- Tests with recorded responses: trimming, cache, selective refresh, loading.

## Task 2: bar predictions
- `frp/bar.py`: `weekend(now) -> (saturday, sunday)` of the next weekend (or the current one if it's Saturday/Sunday);
  `weekend_match(matches, team, weekend)`; `bar_prediction(...) -> dict` with:
  - Madrid and Barça: most likely score of the LaLiga matrix (the same blend as the website), its probability;
  - Cacereño: most likely 1X2 of a Dixon-Coles fitted only with Primera RFEF group 1 (no odds), with its probability;
  - `joint_prob` = product; warnings if any of them doesn't play on Saturday/Sunday.
- Backtest of the Cacereño model (temporal validation on the current and previous seasons): 1X2 accuracy against
  "the home side always wins" and "always the most frequent outcome".
- Tests: weekend on different days, choice of the most likely, product, matches not on the weekend.

## Task 3: integration and website
- `cli update` downloads the RFEF (isolated: if it fails, the rest carries on); `cli predict` writes `site/data/bar.json`.
- "Bar" tab: three cards (Madrid, Barça, Cacereño) with the pick, its probability and the probability of getting
  all three. Visual test at 390×844.
