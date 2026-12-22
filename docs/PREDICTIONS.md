# Your picks vs the model (phase 5)

Your Kicktipp picks are personal, so they never go in this public repo. They live in a **private repo** that the
daily workflow reads; every Monday it sends a Telegram summary (only totals: points you vs model per week and
competition, exact scores, the "on trial" model). Nothing about your picks is printed in the public Actions logs.

## The model's side
`data/model_log.csv` (public): for each match, the last pick published before kick-off (alerts included).
Updated by every `predict`; rebuilt from the website's git history with `python scripts/backfill_model_log.py`
(covers everything since 7 Dec 2026).

## Your side: `my_predictions.csv` in the private repo
```
competition,home,away,prediction,date
LaLiga,Barcelona,Real Sociedad,3-1,2026-12-19
Copa,Real Ávila,Real Madrid,0-3,
Champions,Arsenal,Real Madrid,1-2,
```
- `competition`: LaLiga, Champions or Copa. Team names as on the website (accents and case don't matter).
- `prediction`: `2-1` or `2:1`. `date` is optional (needed only if the same fixture repeats, e.g. two legs).
- Easiest from the phone: GitHub app → the private repo → `my_predictions.csv` → edit → add a line → commit.

## One-off setup
1. Create the private repo (e.g. `kicktipp-private`) with `my_predictions.csv` at its root, plus `pool_picks.csv`
   and `pool_pairs.json` for the pool win probability on Telegram (`python -m frp pool`).
2. GitHub → Settings → Developer settings → Fine-grained tokens → new token: only that private repo,
   permission **Contents: Read-only**, maximum expiry.
3. In `football-result-predictor` → Settings → Secrets and variables → Actions:
   - secret `PRIVATE_REPO_TOKEN` = the token;
   - variable (Variables tab) `PRIVATE_REPO` = `Adri4you101/kicktipp-private`.
Until both exist, the workflow simply skips this step (checked on 2026-12-22: not configured yet, so neither the
Monday comparison nor the pool Telegram message has run).

Locally: put the CSV in `data/private/my_predictions.csv` (gitignored) and run `python -m frp compare`.
