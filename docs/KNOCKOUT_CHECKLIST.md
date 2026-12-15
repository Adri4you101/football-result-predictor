# Knockout live check

What to look at the first time each kind of knockout is live. The whole pipeline was already rehearsed on real
2025/26 ties (`experiments/knockouts/dry_run.py`, also a test), so this is about what only real fixtures can show.

## When the Copa round of 16 draw is out (around 20 December)
- [ ] ESPN lists the ties with round `round-of-16` (it's what `KICKTIPP_ROUNDS` filters). If ESPN uses another slug,
      the Copa tab stays empty: add the slug to `KICKTIPP_ROUNDS["Copa"]` in `frp/cli.py`.
- [ ] The matches show up in the Copa tab up to 10 days before, labelled **Knockout**, with the 1X2 at 90' (draws
      possible) and the note that Kicktipp scores the Copa at 90 minutes.
- [ ] Lower-division sides: the model treats unknown teams as weaker than an average Primera side. Sanity check:
      the Primera side should be a clear favourite away at a Segunda/Primera RFEF ground.
- [ ] BSD pairs the Copa matches (lineups and odds appear) — BSD only had "Basic" Copa coverage.

## On the day (January, single matches)
- [ ] Telegram alert arrives ~1 h before with the confirmed XI.
- [ ] The adjustment chips recompute (Champions League: extra time and penalties included; Copa: 90' only).
- [ ] After the match, the result in Kicktipp matches `kicktipp_result` (Copa: 90'; Champions League: 90' + extra time + shootout goals added).
      If his Kicktipp **doesn't** add the shootout goals, tell Claude: it changes `final_matrix` and the backtest.

## Champions League knockout play-offs (February, two legs)
- [ ] First legs: labelled **First leg**, draws possible, no extra-time note.
- [ ] Second legs: **Second leg** with the first-leg score in the right orientation ("First leg: <first-leg home> x – y …").
- [ ] If a second leg shows the warning "First leg unknown: prediction at 90' only", the first leg wasn't found
      (different round slug or more than 60 days apart): tell Claude.

## Finals
- [ ] No home advantage (finals are forced to neutral even though ESPN sometimes says otherwise).
