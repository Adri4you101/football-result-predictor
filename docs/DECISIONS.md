# Decisions

Format: date — decision — reason. Newest at the bottom.

- 2026-12-07 — Priority: the Kicktipp pool; the bar pool is postponed. — It takes him longer; the bar pool's matches change depending on the matchday.
- 2026-12-07 — Python for data and model. — Specific libraries (penaltyblog, SciPy); they don't exist in Rust and Go.
- 2026-12-07 — Poisson / Dixon-Coles goal model with time weighting; Champions League calibrated separately. — Captures per-team profiles (e.g. Barça concede but score 3+).
- 2026-12-07 — Recommend the score with maximum expected points, not the most likely one. — Rules: win 2/3/6, draw 3/6.
- 2026-12-07 — Success metric: points per matchday against his average; the 40% 1X2 / 20% exact targets are dropped. — He already gets 60% of the 1X2 right; 20% exact scores is unrealistic.
- 2026-12-07 — Only free sources; no scraping of Flashscore, Forebet, BeSoccer or Transfermarkt. — €0 cost and robustness.
- 2026-12-07 — Lineups plan B: unofficial ESPN or Sofascore JSON if free API-Football doesn't cover the season. — Chosen by Adrián.
- 2026-12-07 — Pre-match odds are used as a model input; no betting and no value bets. — Adrián's request.
- 2026-12-07 — GitHub Actions + GitHub Pages; free external cron via webhook every 10 min in the hour before each match; Telegram alerts. — Free, usable from the phone, GitHub's cron runs late.
- 2026-12-07 — Public website. — His friends aren't technical and Kicktipp hides predictions until the deadline.
- 2026-12-07 — Manual adjustments as something secondary. — Automatic lineups cover almost everything.
- 2026-12-07 — Project memory in .md files (CLAUDE.md, PROGRESS, DECISIONS, SOURCES). — Resume without repeating context.
- 2026-12-07 — Own Dixon-Coles instead of penaltyblog, with a `mean` term and L2 penalty `ridge=2.0` (prior ~ sd 0.7 on the log scale). — Full control for extra time and penalties later on; the plan's ridge (0.05) barely regularised.
- 2026-12-07 — Fallback fixtures with co.uk's `fixtures.csv` when there's no football-data.org token (UK times converted to UTC; stable id via CRC32). — So the website works now, without waiting for keys.
- 2026-12-07 — Provisional factors of the chips on λ: top scorer out ×0.85 (own); key defender out ×1.10 (rival); rotation ×0.92 own and ×1.05 rival; nothing at stake ×0.95 own and ×1.05 rival. — Calibrate in phase 4 with the log.
- 2026-12-07 — Static website without a framework (HTML + ES modules), with the calculations duplicated in `site/calc.js` and a parity test with Python. — No build step; the chips recompute on the phone.
- 2026-12-07 — Champions League and Copa from ESPN (unofficial JSON, no key). — The only free source with both competitions, round, first/second leg, extra time, penalties and odds.
- 2026-12-07 — Kicktipp adds the shootout goals (Kicktipp help: 2-2 and 6-5 on penalties = 8:7). In knockouts the matrix is blended with the 90' odds and then extra time (Poisson λ/3) and shootout (fixed table of scores, winner 50/50) are applied. — The odds are 1X2 at 90'.
- 2026-12-07 — Joint LaLiga + Champions League + Copa model with a goal level per competition, no home advantage at neutral grounds and Copa teams without history treated as lower division (attack −0.4, defence +0.4). LaLiga keeps using its own model (the one measured). — Spanish teams link the competitions.
- 2026-12-07 — Champions League and Copa inherit LaLiga's model/odds weight. — ESPN doesn't keep past odds; it'll be calibrated once we have our own history.
- 2026-12-07 — Copa: only from the round of 16 (what's in Kicktipp).
- 2026-12-07 — No manual adjustments in matches with possible extra time. — The JS mirror of the after-penalties matrix is missing. *(Superseded on 2026-12-08: JS mirror done in phase 4.)*
- 2026-12-07 — Matches with extra time: the 90' score is rebuilt from ESPN's goal minutes (validated: the sum matches the score in 30 matches; own goals are credited to the team that benefits). — Without them, the Copa had almost no draws at 90'.
- 2026-12-07 — Copa: teams that aren't Primera/Champions League sides get the L2 penalty centred on the lower-division prior, and matches between two of them aren't used in the fit. — Their thrashings in early rounds put them above Primera sides.
- 2026-12-07 — The first leg of a second leg is looked up in the same round and at most 60 days before. — Ties repeat across seasons.
- 2026-12-07 — In the workflow, if a source fails whatever was generated is still published and the run is marked red at the end.
- 2026-12-07 — Don't correct the model's draws or the maximum-expected-points rule. — P(X) is calibrated on average; 9 corrections (inflate diagonal, k00/k11, fixed rho, bivariate Poisson, P(X) from odds, recalibration, thresholds) with no out-of-sample improvement distinguishable from noise (best: +0.06 [−0.11, +0.22] pts/match in 521 matches). See `docs/research/DRAWS.md`.
- 2026-12-07 — The model doesn't change after the research (no alternative or draw correction improves beyond noise). — `docs/research/MODELS.md` and `DRAWS.md`.
- 2026-12-07 — The website shows the odds' 1X2 when available (no extra time) and the blend's goes in `model_prob`; the recommended score still comes from the blend. — Better market log-loss over 901 matches.
- 2026-12-07 — Draw-risk indicator only in LaLiga (in the Champions League draws are overestimated and the levels don't hold).
- 2026-12-07 — "1X2 odds + over/under 2.5" stays on trial: shown on the website and measured daily in the backtest; decided at the end of the season (~380 matches).
- 2026-12-08 — Champions League and Copa are fitted with 10 foreign co.uk leagues as well as LaLiga, Champions League and Copa (own goal level per league). The lower-division prior and the filter of matches between minnows only apply to teams that appear only in the Copa. — Clear improvement of the Champions League log-loss (0.920 → 0.890).
- 2026-12-08 — In the Champions League league phase, P(draw) at 90' ×0.6 (first ×0.8; re-chosen with temporal validation after adding the European leagues). — Overestimation measured in DRAWS.md.
- 2026-12-08 — Trivy pinned by SHA (`57a97c7…`, v0.35.0, checked with `git ls-remote`): the `trivy-action` tags were rewritten with malicious code in March 2026 (GHSA-69fq-xp46-6x23). Rule: third-party actions with sensitive permissions, always by SHA.
- 2026-12-08 — A website push only redeploys; data is updated in the daily or manual run.
- 2026-12-08 — Bar pool: each pick is the most likely outcome of its match (not the one with most expected points), because all three must be right. Madrid and Barça come from the LaLiga blend; Cacereño from a Dixon-Coles with Primera RFEF group 1 only. The website shows the RFEF model's real accuracy against "always the home side". — Honesty: today it doesn't beat it.
- 2026-12-08 — Lineups (phase 3): BSD as the source; matches paired by time (±3 h) and name similarity, without a manual table. λ isn't adjusted for absences because the measured effect (103 matches) can't be told apart from zero; lineups have an influence through BSD's odds (they replace co.uk/ESPN's when available) and are shown so Adrián can decide with the adjustments. — Data before the implementer's intuition.
- 2026-12-08 — BSD raw data kept out of the public repo (licence: no redistribution); private Actions cache, filled with the season the first time. Usual XI only with ≥5 previous matches and at most 11 players. The bar pool uses the same odds as LaLiga. Each match states `odds_source` (bsd / co.uk / espn) to evaluate later whether BSD's odds perform as well as co.uk's.
- 2026-12-08 — Lineup alerts with the Actions `schedule` every 10' (09–20 UTC) instead of cron-job.org: no GitHub token and no external service. A lightweight job without dependencies decides whether there's an un-alerted match in the next hour; only then is everything recomputed and deployed. A match is marked as alerted (`data/alerts.json`, match ids only) when the message with the **confirmed** XI is sent; with the predicted one it keeps being checked until kick-off. — Requested by Adrián: "1 h before and every 10'; if it's already out, don't check again".
- 2026-12-09 — GitHub's `schedule` isn't reliable (on 8 Dec, 1 of ~70 runs and the daily one 12 h late): alerts and the daily run are triggered from cron-job.org with `workflow_dispatch` and a fine-grained token with only Actions read/write on this repo, stored only on cron-job.org. The `schedule` entries stay as fallback. — Replaces the 8 Dec decision not to use an external cron.
- 2026-12-10 — The whole project (code, data keys, website, Telegram messages and docs) switches to English. Exception: the workflow file `predicciones.yml` and its `modo` input (`completo` / `avisos`) keep their Spanish names because they're the interface the cron-job.org tasks call. — Requested by Adrián; renaming them would break the alerts until cron-job.org is updated.
- 2026-12-11 — Champions League and Copa keep the 0.5 model/odds weight: measured with BSD's odds (90 Champions League matches), no weight improves the 1X2 log-loss beyond noise (rule fixed before looking). — `docs/research/KNOCKOUT_ODDS.md`.
- 2026-12-11 — Finals are always neutral, whatever ESPN's `neutralSite` says (it marked the 2025/26 Copa and Champions League finals as home games).
- 2026-12-15 — Copa: the pool now also counts the round of 32 (single matches, scored after extra time and penalties like the rest of the Copa). Replaces "only from the round of 16" (2026-12-07).
- 2026-12-15 — Segunda División (SP2) only in the Copa model: measured improvement in the Copa (log-loss 0.610 → 0.583, 66 matches) and none in the Champions League (1.64 → 1.61 points), so Champions keeps its training set. Copa matches are dropped only when neither team plays a league we load (before: neither LaLiga nor Champions League).
- 2026-12-15 — The Copa is scored on the **90' result** (a draw is a draw; extra time and penalties don't count), not after penalties: `SCORED_AT_90 = {"Copa"}` in `frp/model/knockout.py`. The Champions League stays after extra time and penalties. The Copa backtest now scores the 90' score (matches with extra time whose 90' score can't be rebuilt are left out). Replaces the Copa part of 2026-12-07 and 2026-12-15 (round of 32). — Adrián: "los partidos de copa son a resultado exacto a 90 minutos".
- 2026-12-17 — "Match to split" for the pairs pool (Adrián plays with a partner): a match is flagged when another **tendency** (home win / draw / away win) has a score within 0.05 expected points of the best; the partner can take it at almost no cost. Other scores with the same tendency don't count (1-0 against 2-0 is almost always that close: with them 8 of 10 LaLiga matches were flagged). Shown as a tag in the list and a block in the detail; recomputed with the adjustments. — Requested by Adrián.
- 2026-12-17 — The detail also shows, for every match, the partner's score with the **same** tendency (next best, e.g. 0-4 next to 0-3) and what it costs. Adrián and his partner usually split scores like that; it's usually cheap (0.01–0.04 pts) but not always (0.16–0.19 in some matches), so the cost is shown. The "split it" tag stays for other tendencies only.

## 2026-12-19 — Where Adrián's picks are stored (phase 5)
In a private GitHub repo (CSV), checked out by the workflow with a read-only fine-grained token into `data/private/` (gitignored). The website doesn't collect them (public repo and site). Only totals leave it, by Telegram, never in the public Actions logs. The model's picks (`data/model_log.csv`) are public.

## 2026-12-19 — Cacereño's 1X2 rule
"Home side unless the model makes the away side a clear favourite (P(2) − P(1) > 0.10); never a draw" instead of the model's most likely outcome. Measured on 2026/27 (161 matches): 46.0% vs 41.0% (model) and 42.9% (always home). The margin was looked at on that same season (only 20 earlier matches to choose with), but the result is flat from 0.10 to 0.20 and the rule is the simplest one that never does worse than "always home" except with clear away favourites. Within noise: the website says so.

## 2026-12-19 — No strength per league in the joint model
Tried (`docs/research/LEAGUE_STRENGTH.md`): no gain in the Champions League, fewer points in the Copa. Option kept off.

## 2026-12-20 — No xG in the LaLiga model
Tried with BSD's real xG (`docs/research/XG.md`): every goals/xG mix gives fewer points and a worse log-loss, also without the odds. The model keeps training on goals.

## 2026-12-22 — No recent-streak adjustment
Adrián's idea (a team on a good run does better). Tried (`docs/research/STREAKS.md`): 3 wins / 3 defeats in a row, 5 wins / 3 defeats and over-performance against the odds, as a goal tilt on the production prediction, 11 leagues, walk-forward. On the selection seasons the best tilt is zero; nothing gains on the test season. The odds already price form.

## 2026-12-22 — Play cheap deviations from the rivals now
Adrián's call: the key is cheap deviations. From now on, when the rivals' habits are known (their past picks, kept only in `data/private/`), suggest a score that differs from theirs when it costs little expected points (same tendency first, a cheap draw when there is one). Costly deviations stay for late in the season if he is still behind. Replaces "contrarian play only late in the season" for the cheap ones. Refined the same day after analysing the rivals' past picks (private): deviating never gains expected points against rivals, it only adds variance, and their usual 2-1 was a good pick. So the deviation is a tie-break: when two scores are within ~0.03 expected points, suggest the one the rivals are less likely to pick.

## 2026-12-22 — Over/under 2.5 model does not replace production
Measured on 8,290 matches of 11 leagues (`docs/research/OVER_UNDER.md`): +0.009 pts/match [−0.017; +0.037]. Level with production; the LaLiga-only gain was noise. Production unchanged.

## 2026-12-22 — Pool win probability (pairs) and the pair's picks
`python -m frp pool` (`frp/pool.py`): Monte Carlo of the rest of the season to get P(each pair finishes first) and, for the round to play, the two picks of Adrián's pair that maximise P(our pair first). Rest of the season: past matches drawn at random with every player's points (habits and agreement kept), with **equal skill** from now on (the per-match averages so far, 1.71–1.82, are within noise). Rivals' picks for the round: what they picked in the 20 past LaLiga matches with the closest odds (leave-one-out: the two main rivals' exact pick is guessed 51–52% of the time, the 1X2 87–89%). A pick only replaces the expected-points one when the gain in P(win) is beyond 2 standard errors of the simulation. Private inputs only (`data/private/pool_picks.csv`, `pool_pairs.json`); output to the terminal or Telegram, never the website. — Requested by Adrián: pairs, Telegram; the website stays public so it doesn't get the rivals' data.

## 2026-12-22 — More goal markets (over/under 1.5/3.5, both score) add nothing
Tried with BSD's odds of 932 matches of 6 competitions this season (`docs/research/FULL_MARKET.md`): over/under 1.5 and 3.5 and BTTS add +0.001 exact-score log-likelihood over 1X2 + over/under 2.5, which is level with production. Production unchanged.

## 2026-12-22 — No waiting for closing odds
Measured on 9,397 matches of 12 co.uk leagues since 2024/25 (`docs/research/CLOSING_ODDS.md`): blending the model with closing odds instead of the Friday ones is a bit more accurate (log-likelihood) but gives the same Kicktipp points (−0.011 pts/match [−0.025; +0.005]). Production unchanged; picks can be filled in as soon as the app has them.

## 2026-12-22 — No Asian handicap odds
Measured on 9,387 matches (`docs/research/ASIAN_HANDICAP.md`): score matrices solved from the AH line and odds are level with those from the 1X2 odds; blending with the AH-derived 1X2 changes nothing. Not used. The same run showed the "1X2 + O/U" model beats production on exact-score log-likelihood in every season (+0.028); Adrián approved replacing it (see the next entry).

## 2026-12-22 — LaLiga goals from the 1X2 + over/under 2.5 odds
When a LaLiga match has over/under 2.5 odds (from the same source as its 1X2: BSD or co.uk), the score matrix is the Dixon-Coles whose P(1), P(2) and P(over 2.5) match the market (`market_goals_params`), instead of our Dixon-Coles blended 50/50 with the 1X2. Without goal odds, or with extra time, nothing changes. Evidence (`docs/research/ASIAN_HANDICAP.md`, 9,387 matches since 2024/25): exact-score log-likelihood +0.028 [+0.023; +0.033], better in every season, LaLiga and Premier included; 12.2% vs 11.5% exact; points +0.020 [−0.007; +0.046] (within noise). The JSON keeps `lambda`/`rho` (now the market's) so the website's adjustments still work; `goals_source` says which one was used and `trial` now holds the previous model's pick for comparison. Champions League and Copa unchanged: the FULL_MARKET run gave −0.048 pts/match in the Champions League and there's no long history to check. — Approved by Adrián ("Claro").

## 2026-12-22 — Copa goals from the market; Champions League unchanged
Measured with BSD's odds (`docs/research/CUP_MARKET_GOALS.md`): in the Copa the 1X2 + over/under 2.5 model has a much better exact-score likelihood (+0.133, 99 matches) and the same points, so it's used when there are goal odds (`MARKET_GOALS_CUPS` in `frp/prediction.py`). In the Champions League it gave −0.127 pts/match (borderline, 118 matches): it keeps the Dixon-Coles blend; to repeat after the knockouts. — Requested by Adrián (measure and apply only where it wins).

## 2026-12-23 — No more goal markets in the score matrix
On 932 BSD matches, over/under 1.5 / 3.5 and both-teams-to-score add almost nothing to 1X2 + over/under 2.5 (best: BTTS, +0.0018 exact-score log-lik, points level). Too small to change picks; re-measure at the end of the season (`docs/research/FULL_MARKET.md`).

## 2026-12-23 — Both-teams-to-score in the score matrix (Adrián's call)
When BSD gives both-teams-to-score odds, the market goals model fits P(1), P(X), P(2), P(over 2.5) and P(both score) by least squares, then the usual blend. Measured as production applies it on 932 matches: exact-score log-lik +0.0017 [+0.0001; +0.0032], points −0.001 [−0.030; +0.024], 3.6% of picks change. Adrián values the BTTS signal; the measurement says it's harmless and slightly better calibrated. Without BTTS odds (co.uk fallback) nothing changes.

## 2026-12-23 — No "scores anyway" or European-fatigue adjustment
Both measured with current-season signals on 13,563 matches (2023/24-2026/27, 13 leagues): neither predicts results beyond the market odds (`docs/research/TENDENCIES.md`).

## 2026-12-23 — Picks stay the expected-points maximum (mostly 1-0 / 2-1)
Adrián found every pick looked the same. Measured on 2,612 LaLiga and Premier League matches (`docs/research/SCORELINES.md`): most likely score, never 1-0/2-1, favourite by 2+ and one goal more all score 0.08–0.29 pts/match less. Nothing changes; differentiation from rivals stays in the pool planner.

## 2026-12-23 — The website is bilingual (English by default, Spanish with a button)
Requested by Adrián: all the website's text, previews included. Python writes the previews in both languages and the website picks one, so switching is instant and works with no translation service. Code, docs and Telegram messages stay in English (this extends the 2026-12-10 decision). A new text on the website needs both languages: the tests fail if one is missing.

## 2026-12-23 — No Elo
Adrián's idea (an Elo + xG recipe found online). Own Elo over every match since 2023, chosen on 2025/26 and measured on 2026/27 (`docs/research/ELO.md`): worse than Dixon-Coles alone in LaLiga, Champions League and Copa, worse than production when added to the odds in LaLiga (−0.18 pts/match, CI below 0), no gain for Cacereño. ClubElo's API timed out. Re-measure only if a long-history Elo (ClubElo) becomes reachable, for the Champions League.

## 2026-12-23 — No ensemble: the best mix is the odds alone
Adrián asked to combine everything. Odds + Dixon-Coles + recent form (×0.9/week) + xG + Elo in one weighted mix, weights chosen on 2025/26 by exact-score likelihood (`docs/research/ENSEMBLE.md`): odds 100% in LaLiga, 95% in the Premier League; no gain on 2026/27. Big favourites checked too (`SCORELINES.md`): the model already picks 2-0 for them and doesn't underestimate blowouts; always 3-1 / 3-0 loses points.

## 2026-12-23 — No manual adjustment buttons
Adrián's call: the "top scorer out / key defender out / rotation / nothing at stake" buttons are gone. Their factors were provisional and never calibrated, and the odds (100% of LaLiga and Premier League picks with goal odds) already price absences, rotations and motivation, refreshed when the XI is confirmed. Matches without odds (some Champions League and Copa ones) lose the manual lever; bring it back for those only if he misses it.

## 2026-12-24 — Results tab verdicts
A missed pick is "unlucky" when the stats favoured our side by xG ≥ 0.5 (or, without xG, shots on target ≥ 3), "model wrong" when they favoured the actual result's side by that much, "tight" otherwise; a drawn pick is unlucky when the stats were even. Starting values, for Adrián's reading only: the verdict never changes the model (that's the drift alarm's job, part 2). BSD's stats are never shown (licence); co.uk and ESPN only.

## 2026-12-24 — Drift alarm: how the model corrects itself
Adrián wants the model to learn from its misses without chasing luck. Weekly, on the season's LaLiga matches, the uncorrected production model's biases (goals, draws, home wins, points) are measured with bootstrap CIs; a factor is applied only if its bias is significant and the factor, chosen on the first two thirds of the season and halved towards 1 (the full one overshot on noisy simulated seasons), improves exact-score likelihood on the last third. Bounded to 0.85–1.15; back to 1.0 when the bias goes; < 60 matches (start of a season) → 1.0. Champions League, Copa and Premier League are only reported (few matches, no production matrices to correct). Report in `docs/DRIFT.md` (not EVALUATION.md: the backtest rewrites that one daily).

## 2026-12-24 — Adrián's picks on the website, played matches only
Adrián's call: his past picks may be public (pool members see them in Kicktipp once a match closes); before kick-off, never. `frp/results.py` publishes a pick of his only when the match is found finished in our sources and kicked off before now; a row that pairs with nothing is dropped even if his CSV has a result; his notes are never read into the JSON. Shown as "You", without his name or the pool's. This relaxes the 2026-12-08 decision ("the website doesn't collect them") for played matches only; rivals' picks stay private.

## 2026-12-24 — The pool rivals' likely picks go on the website
Adrián asked for each match's preview (website) and the pool's Telegram plan to show what each rival will probably
pick. Guess: each rival's most common picks in the 20 past LaLiga matches with the closest odds (`frp/rivals.py`,
the planner's model). Measured on matchdays 1-17, each guessed only from earlier ones: exact score ~40% AntiVini,
~48% ElJeQuEeE, ~36% RealMarfil; 1X2 73-87%. Champions/Copa/Premier use the same LaLiga habits (not measured).
Privacy: Adrián accepts the rivals' nicknames and these guesses on the public website ("they don't touch computers");
when the project goes public, aliases go in the private `pool_pairs.json` (`"aliases"`). Their real picks
(`pool_picks.csv`) stay private, and his own picks never appear before kick-off.
