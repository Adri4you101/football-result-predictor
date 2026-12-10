# Phase X (match preview, version 1: LaLiga): plan

Written preview in the detail of each LaLiga match, **generated with our data and templates** (without copying
Flashscore/Opta or scraping, no paid AI). Data: co.uk CSVs (results, half-time goals, shots, shots on target,
corners) from 2023/24 onwards. Champions League/Copa and players/absences wait until BSD is in (phase 3).

## Task 1: calculations (`frp/preview.py`)
- `load_stats(paths) -> DataFrame` (date, season, home, away, goals, half-time goals, shots, on target, corners).
- `standings(df_season)`, `form(df, team, n)`, `streak(df, team, kind, where)` (wins / winless /
  unbeaten; overall, at home or away), `h2h(df, a, b, n)`.
- `key_stats(df_season, team, where)`: candidates (goals per match, % of goals in the second half,
  % of matches over 2.5, both teams score, shots on target, corners) with a "rarity" against the league average;
  the most striking ones are picked.
- Tests with a synthetic mini season of known results.

## Task 2: text and output
- `generate_preview(home, away, df_all, df_season, prob_1x2) -> dict` with `headline`, `form` (one paragraph per
  team), `h2h`, `stats` (3-4 sentences) and `probability`.
- `predict` adds `preview` to each LaLiga match; the website shows it in the detail view.
