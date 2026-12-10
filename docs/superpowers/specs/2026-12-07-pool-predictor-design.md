# Pool Predictor — Design

Date: 2026-12-07 · Author: Adrián (with Claude)

## 1. What it is and why

A personal tool to fill in two football prediction pools among friends better and faster:

1. **Gym pool (Kicktipp)** — priority. The score of **every** match is predicted for:
   - **LaLiga** (every matchday),
   - **Champions League** from the start of the league phase (already under way),
   - **Copa del Rey** from the round of 16 (16 teams), confirmed.

   Rules confirmed on his Kicktipp rules screen:
   - **Win:** 2 for tendency, 3 for goal difference, 6 for the exact result.
   - **Draw:** 3 for tendency (any draw), 6 for the exact result.
   - **Deadline:** the prediction closes **0 minutes before** the match, i.e. right at kick-off.
   - **Result that is scored:** LaLiga **at 90 minutes**; Champions League and Copa del Rey **after penalties** (includes extra time and, in Kicktipp, the shootout goals are added to the score; check it with a past result in his league). In the Champions League league phase there's no extra time, so it only affects knockouts. A knockout can't end in a draw: the model has to simulate extra time and the penalty shootout.
   - **Visibility:** each player's predictions are only visible once the deadline closes.
   - **Extra questions** ("Points rule: 6 points", 6 per correct answer): out of the tool's scope.

   Adrián is 2nd.
2. **Bar pool (weekend)** — **postponed, out of this version.** All three things must be right at once or there's no prize: exact score of Real Madrid's match, exact score of Barça's match and the 1X2 of **CP Cacereño** (Primera RFEF, group 1). Only Saturday and Sunday matches count, so the chosen matches change depending on the matchday. Filled in from Wednesday to Friday, without lineups.

**The problem today:** Adrián goes through a manual cycle for each matchday (Flashscore previews, trends and lineups on Forebet / BeSoccer, home/away form, high- or low-scoring teams) and picks a score by eye. It takes him a long time and **he almost never adjusts his predictions when the lineups come out**, which is where he thinks he can scrape some points.

**The tool is a co-pilot, not an oracle.** It gives him cold probabilities and the score that earns the most points on average; he has the last word. Adrián has done better following his gut than copying Forebet/BeSoccer, so the tool must show the *why* (each team's goal profile, lineup) and not just a number.

### Real baseline (Adrián's Kicktipp stats, this season)

| Metric | Value |
|---|---|
| 1X2 right (exact + difference + tendency) | **60%** |
| Exact result | **11.7%** |
| Goal difference | 12.9% |
| Tendency only | 35.4% |
| Miss | 40% |
| Predicts a draw | 8.8% of matches (~20% happen) |
| Scores he picks most | 2-1, 3-1, 2-0 / 1-1 / 1-2, 0-2, 1-3 |
| Scores that happen most | 1-0, 2-1, 3-1 / 1-1, 0-0, 2-2 / 0-1, 1-2, 2-3 |
| Points per team | Many on Barça/Atlético/Madrid; few in the Champions League (Man City, Porto, Bayern…) |

Hypotheses to check with data (not facts):
- He under-predicts draws. With these rules a correct draw gives **at least 3 points** (draw tendency = 3), against 2 for a win with only the tendency, so the draw pays more than it seems.
- He under-uses short scores (1-0, 0-1).
- The Champions League league phase has more goals on both sides than LaLiga; it needs its own calibration.

## 2. Goals, non-goals and anti-goals

**Goals**
- For each match: **the 3 most likely scores with their %**, the **1X2 %**, and the **recommended score for Kicktipp** (the one that maximises expected points with the 6/3/2 table, which isn't always the most likely).
- See the whole matchday at a glance on the phone.
- Recompute automatically when the **official lineups** come out (~1 h before), comparing them with each team's usual XI.
- Log: what the model recommended, what Adrián entered and the actual result, to know with data whether the model or his gut wins, and in what kind of matches.
- **€0 cost**: only free sources and services.

**Success metric:** Kicktipp points per matchday against Adrián's current average. Secondary: 1X2 % and exact % against the baseline above. The initial "40% 1X2 / 20% exact" targets are dropped: Adrián already beats the first and the second is unrealistic (bookmakers are around 10-12%).

**Non-goals (for now)**
- Betting or looking for value bets. (The **pre-match odds are used** as an input to the model; see §4.)
- Rating individual players beyond "usual starter or not" (possible phase 2).
- Kicktipp integration (there's no API; submitting predictions isn't automated).
- Multi-user.

**Anti-goals** (it would be a failure even if it works)
- Promising or showing accuracy figures that haven't been measured.
- Depending on the Mac being on to use it from the phone.
- Depending on fragile scraping of Flashscore/Forebet/BeSoccer/Transfermarkt to work.
- Turning into something complex: it must stay simple.

## 3. Decisions made

### By the user
- **Priority: Kicktipp.** The bar pool comes later.
- **Mainly used on the phone**; sometimes on the computer.
- **Free sources only.** Nothing paid.
- **Automatic lineups** from APIs (he doesn't enter them by hand).
- **Lineup checks based on each match's kick-off:** every **10 minutes** from **1 hour before** kick-off, and only for the matches in that window.
- **The website can be public** (his friends aren't technical; he doesn't mind them seeing it).
- **Look: simple, green** (he liked the green in the sketches).
- **Manual adjustments**: kept, but as something secondary. With automatic lineups they're hardly needed.
- **If API-Football's free plan doesn't cover the current season** (or falls short): use **free unofficial sources** (the JSON ESPN or Sofascore use internally), accepting that they may break. No paying and no going back to entering lineups by hand.
- **Telegram alerts** (free bot) when an official lineup comes out and the recommended score changes. Since GitHub Actions' cron can be 10-30 min late, a **free external cron service** triggers the workflow by webhook (`workflow_dispatch`/`repository_dispatch`) every 10 min; the job exits immediately if there's no match in the 1 h window.
- **Pace:** something usable as soon as possible, moving forward step by step.
- **Bar tab:** for later.
- **Odds:** can and should be taken into account as a model input.
- **Project memory in `.md` files:** progress, decisions and status are kept in the repo so work can be resumed in another session without Adrián repeating anything (see §8).
- **Repo on GitHub** from the start, with frequent commits and pushes.

### Claude's proposals the user accepted
- **Language: Python** for data and model. Researched: Python has specific libraries (e.g. `penaltyblog`: Dixon-Coles, time weighting) and the whole ecosystem (NumPy/SciPy/pandas). R has `goalmodel` but is worse for the website. Rust and Go have no football-model libraries and their speed advantage doesn't matter here.
- **Poisson / Dixon-Coles goals-per-team model**, with home/away attack/defence and more weight on recent matches. Captures patterns like "Barça almost always concede but score 3+".
- **Champions League calibrated separately** from LaLiga.
- **Free infrastructure on GitHub:** GitHub Actions for the automatic process + GitHub Pages for the static website. Data and predictions live in the repo.

### Screens (sketches approved, "leave it like this for now")
1. **Matchday list.** Tabs LaLiga · Champions · Copa · Bar. Per match: large recommended score, 1X2 bar with %, time and lineup status (official ✓ / pending).
2. **Match detail.** Large 1X2; "Best for Kicktipp" with expected points and why it differs from the most likely; the 3 most likely scores with %; official lineup vs usual XI (which starters are missing and how much attack/defence change); manual adjustment buttons (top scorer out, key defender out, rotation, match with nothing at stake); "what I enter in Kicktipp" field.

Reference sketch: `.superpowers/brainstorm/*/content/movil-v1.html` (local, not versioned).

## 4. Data (research done; verify while building)

| Need | Proposed source | Notes |
|---|---|---|
| LaLiga/Champions League fixtures and results | football-data.org (free, 10 req/min) | No lineups and no odds. |
| Official and past lineups, Copa del Rey, Primera RFEF | API-Football (free plan: all endpoints, **100 req/day**) | Verify coverage of the Copa del Rey and Primera RFEF group 1 and whether the free plan gives past seasons. |
| History of previous seasons (with closing odds) | football-data.co.uk CSVs | LaLiga; useful for training and for comparing with the bookmakers. |
| Minutes played per player (alternative) | `dcaribou/transfermarkt-datasets` | Verify it's still updated. Don't read Transfermarkt directly. |
| Pre-match odds (current and historical) | football-data.co.uk CSVs (closing odds per match and `fixtures.csv` with upcoming matches) + The Odds API (free plan ~500 credits/month, LaLiga and Champions League) | Verify Copa coverage and update frequency. The implied probabilities (removing the bookmaker's margin) are combined with the model's; the blend is tuned with temporal validation. |
| *Predicted* lineups | — | Only exist in paid APIs (Sportmonks, LeagueSpy). Discarded. |

At least **the current season** is kept and, if possible, **2-3 previous ones**.

**Request budget:** 100/day on API-Football. A LaLiga matchday has 10 matches and the last Champions League league-phase matchday has 18 at once, so the lineups window must request **only the in-window matches that don't have a lineup yet**, **group several matches in a single request** (API-Football accepts several ids per call; verify it) and stop requesting them as soon as they have one. The usual XI is built once and updated incrementally, without downloading everything again.

## 5. Key behaviour

- **Kicktipp recommendation:** for each candidate score, expected points = Σ P(actual result) × points(candidate, actual) with the table above (win 2/3/6, draw 3/6). The maximum is recommended. In Champions League and Copa knockouts, the "actual result" distribution is the after-penalties one.
- **Usual XI:** deduced from the lineups of past matches (starts / minutes). When the official one comes out, each missing usual starter reduces their team's attack or defence according to their weight. Shown in words ("Man City without 2 starters → attack −8%").
- **Manual adjustments:** each button applies a fixed % to attack/defence and recomputes instantly in the browser.
- **Log:** model, Adrián's prediction and actual result are stored. From that, each one's points per matchday are computed.
- **Bar pool (later on):** since all three predictions must be right, what matters is the joint probability; each prediction is chosen as the most likely in its match (Madrid's most likely exact score, Barça's, and Cacereño's most likely 1X2). Both exact scores come from the LaLiga model; Cacereño needs Primera RFEF data.

## 6. Left to the builder

- Repo structure, specific libraries (use `penaltyblog` or implement Dixon-Coles with SciPy), storage format (CSV/Parquet/SQLite/JSON).
- Static website framework. Suggestion: SvelteKit with adapter-static, which Adrián already uses in his portfolio; any lightweight option is fine.
- How Adrián's prediction is saved from a static website.
- Adjustment weights, time weighting and model evaluation (time-ordered validation, never with data from the future).
- Security: API keys as GitHub Actions secrets, never in the repo.

## 7. Suggested phases

0. Check sources with free keys: seasons covered by API-Football, Copa del Rey, grouped lineups. Decides whether plan B (ESPN/Sofascore) is needed.
1. **First usable version as soon as possible:** LaLiga data + model + Kicktipp recommendation + list and detail website.
2. Champions League (league phase already under way; knockouts from February, with extra time and penalty simulation) and Copa del Rey (round of 16 in January, single match).
3. Automatic lineups (1 h window, every 10 min) + Telegram alerts.
4. Log and model vs Adrián comparison.
5. Bar pool (Cacereño).
6. (Future) Per-player weight.

## 8. Project memory (progress files)

So that any new session can resume work without asking about what's already decided:

- `CLAUDE.md` (root): what the project is, where everything is and the rule to **read `docs/PROGRESS.md` at the start and update it at the end of every task**.
- `docs/PROGRESS.md`: current phase, what's done (dated), what's next and blockers.
- `docs/DECISIONS.md`: decision log with date and reason (one line or paragraph per decision).
- `docs/SOURCES.md`: real status of each data source after checking it (what it covers, limits, problems).
- This design document and the plans in `docs/superpowers/`.

They're updated in the same commit as the change they describe.
