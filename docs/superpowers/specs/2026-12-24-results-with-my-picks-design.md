# Results tab with Adrián's picks — short design

Date: 2026-12-24. Asked by Adrián: in the Results tab, round by round, **his pick**, then **the model's pick**
(when there was one: the log starts on 7 Dec 2026), then **the real result**; rounds **grouped and collapsible**
("matchday 17, click, it opens"; "Champions matchday 3, click, it opens").

## Decisions (his)

- His picks may appear on the public website **only for matches already played**. Before kick-off, never: rivals
  could see them. (This relaxes the 2026-12-08 decision "the website doesn't collect them", for played matches only.)
- Shown as "You" / "Tú", without his name or the pool's.

## Approaches

- **A (chosen): published in `site/data/results.json`, played matches only**, guarded in code with a test.
- B: keep them private (Telegram summary only): rejected by Adrián — he wants to read them on the website.

## How

- Source: `data/private/my_predictions.csv` (competition, matchday, home, away, result, prediction, points, note),
  present locally and in Actions when the private repo is checked out; absent → the tab works as today (model only).
- **Guard:** a pick of his is published only when that match is found **finished** in our sources (co.uk for
  LaLiga, ESPN for the Champions League / Copa) **and** its kick-off is before `now`. A row of his that pairs with no
  finished match is dropped, even if his CSV has a result. Test pins it.
- Pairing: LaLiga by canonical (home, away) within the season (each pairing happens once); Champions League by
  ESPN names (his CSV uses them) within the season.
- Rounds: LaLiga by matchday (his CSV's, else the log's); Champions League league phase by matchday = rank of the
  match's ISO week among the season's league-phase weeks (ESPN), knockouts by round name; Copa as today.
- Each match: his pick and points (if any), the model's pick, points and verdict (if logged), the result, stats.
  Matches before 7 Dec: his pick + result only.
- Totals: his (all his matches), the model's (all logged), and **on the same matches** (fair head-to-head).
- Website: each round is a collapsible block (closed; the newest open), header with "You N pts · Model M pts";
  row "You 1-1 · Model 1-2 · Result 0-0" with two point badges; detail shows both picks, verdict, stats.
- His `note` column is never published.

## Non-goals

- No upcoming match of his ever shown; no rival picks on the website (pool data stays private).
