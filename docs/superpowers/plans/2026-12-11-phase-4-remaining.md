# Phase 4 (remaining): plan

> Branch `phase-4-knockouts-ready`. Usual constraints (€0 cost, no keys in the repo, temporal validation, TDD,
> `PROGRESS.md` in every commit). BSD raw data never goes in the repo (licence).

**Goal:** arrive at the Copa round of 16 (January) and the Champions League knockouts (February) with the knockout
pipeline rehearsed on real ties and the Champions League model/odds weight measured instead of inherited from LaLiga.

## Task 1: model/odds weight for the Champions League (and Copa) with BSD odds
- BSD keeps the odds of finished matches (checked: 180 Champions League, 28 Copa, 151 LaLiga events this season).
- `experiments/knockouts/odds_weight.py`: pair the finished 2026/27 ESPN matches with BSD events (`frp.sources.bsd.pair`),
  fetch their odds once (cache in `data/raw/bsd/odds/`, git-ignored), predict them with weekly temporal validation and
  evaluate the weights 0, 0.1 … 1 (points, 1X2, log-loss) with paired bootstrap intervals against the current 0.5.
- Decision rule (decided before looking): only change the weight if the 1X2 log-loss difference against 0.5 has a 95%
  interval that excludes 0 and the points don't get worse. Points/match alone are too noisy with ~100 matches.
- Caveat: BSD's odds for finished matches are probably the last ones (close to kick-off); in production they're read
  earlier, so the measured value of the odds is an upper bound.
- Bonus (phase 3 review item): on the LaLiga matches with both, compare BSD's and co.uk's implied 1X2 (log-loss).

## Task 2: knockout dry run with last season's real ties
- Replay real 2025/26 ties as if they were upcoming, with `now` just before each match: Copa round of 16
  (single match), Champions League round-of-16 first and second legs, a second leg that went to extra time /
  penalties, the semi-finals (two legs in the Copa) and the final (neutral ground).
- Check the JSON (`knockout.type`, `first_leg`, `extra_time`, `scored_after`, no draws in single matches) and the
  website rendering (knockout block, first-leg line, "who goes through", adjustment chips with extra time).
- Turn every problem found into a test before fixing it.
- Also check that the 2026/27 Copa round slugs and Kicktipp rounds still match (`KICKTIPP_ROUNDS`).

## Task 3: live-check checklist
- `docs/KNOCKOUT_CHECKLIST.md`: what to look at on the day of the Copa round of 16 and the first Champions League knockout.
