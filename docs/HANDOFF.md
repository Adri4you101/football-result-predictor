# Handoff (2026-12-18)

Read this first when resuming in a new session. Talk to Adrián in Spanish; code and docs in English, website in English and Spanish.

## State
- Everything is on `main` and deployed: https://adri4you101.github.io/football-result-predictor/
- Last feature commits: `5de9574` Copa scored at 90', `60dd20a` "split it" tag, `71c9fa7` "For your partner" block. CI green.
- Tests: `.venv/bin/pytest` (214) and `node --test 'site/test/*.test.mjs'` (18).

## Scoring rules in force
- Win: 2 tendency / 3 goal difference / 6 exact. Draw: 3 tendency / 6 exact.
- LaLiga and **Copa del Rey: result at 90'** (`SCORED_AT_90 = {"Copa"}` in `frp/model/knockout.py`).
- Champions League: after extra time and penalties, shootout goals added.

## How it runs
- Daily `predicciones.yml` (workflow name "predictions") + cron-job.org dispatch every 10' (`modo=avisos`) for lineup alerts to Telegram (LaLiga, Copa, Champions). State in `data/alerts.json` (start + XI sent; rechecked until kick-off, correction sent if the confirmed XI changes). Details in `docs/ALERTS.md`.
- No `gh` CLI: check runs with `curl -s https://api.github.com/repos/Adri4you101/football-result-predictor/actions/runs`.
- Pushes touching `site/` redeploy Pages.

## Phase 5 (picks log)
- `data/model_log.csv` + `python -m frp compare`; Adrián's CSV in a private repo, see `docs/PREDICTIONS.md`.

## Pair play (pool is played in pairs)
- `partner` in the JSON / "For your partner" block: next best score with the same tendency and its cost. Advice given: split same-tendency scores only when the cost is small (≤0.04); at ≥0.10 both should pick the model's score.
- `split` / "split it" tag: another tendency within `SPLIT_TOLERANCE = 0.05` expected points.
- Strategy (updated 2026-12-22): follow the model's EP-max picks, plus **cheap deviations** from the rivals' usual picks when they cost little (see `docs/DECISIONS.md`); costly contrarian play only late in the season. Don't suggest "cheap" deviations from the model (a suggested 1-1 cost Adrián 6 points).
- Pool-specific notes (rivals, standings) live only in `data/private/POOL_NOTES.md` (gitignored). Exception (Adrián, 2026-12-24): the rivals' *guessed* picks, under their nicknames or the private aliases, are on the website's match previews (`frp/rivals.py`); their real picks stay private.

## Security rules (always)
- Keys only in `.env` (gitignored) and GitHub secrets; never print them; don't ask Adrián to paste keys in chat.
- BSD raw data never versioned. The pool's name never in the repo. The GitHub fine-grained token lives only in cron-job.org.

## Pool win probability
- `python -m frp pool [--matches FILE] [--within-hours N] [--telegram]` reads `data/private/pool_picks.csv` (every player's pick per match, from Kicktipp screenshots; append each new round) and `data/private/pool_pairs.json`. Run it locally or, with the private repo in Actions, it goes to Telegram daily.
- `python -m frp drift [--telegram]` (Mondays in Actions, before `predict`): drift alarm, `frp/drift.py`. Writes `docs/DRIFT.md` every time; changes `goal_factor` / `draw_factor` in `data/config.json` (LaLiga) and messages Telegram only when a repeated bias is proven. `python -m frp backtest` keeps those factors.

## Open items
See "Next" in `docs/PROGRESS.md` and the roadmap in `docs/PHASES.md`.
