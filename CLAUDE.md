# Pool Predictor

Adrián's personal co-pilot for his Kicktipp pool (LaLiga, Champions League, Copa del Rey from the round of 32, scored at 90'). For each match it gives the 1X2 in %, the 3 most likely scores and the score with the most expected points under his Kicktipp rules. It also covers the bar pool (Madrid + Barça exact scores + Cacereño 1X2).

## At the start of every session
1. Read `docs/HANDOFF.md`, then `docs/PROGRESS.md` (where we are and what's next).
2. Read `docs/DECISIONS.md` before reopening anything already decided.
3. The full design is in `docs/superpowers/specs/2026-12-07-pool-predictor-design.md`.
4. What's pending, by phase, is in `docs/PHASES.md`.

## At the end of every task
- Update `docs/PROGRESS.md` (and `docs/DECISIONS.md` / `docs/SOURCES.md` if relevant) **in the same commit**.
- Commit and push often.

## Rules
- €0 cost: only free sources and services.
- Never commit keys: they go in GitHub Actions secrets or in `.env` (ignored).
- Don't promise accuracy figures that haven't been measured; always evaluate with temporal validation.
- Keep it simple. Look: simple, green.
- The code and docs are in English; the website is in English and Spanish (every text in both); talk to Adrián in Spanish.
