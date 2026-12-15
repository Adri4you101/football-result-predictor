# Model evaluation (LaLiga)

Generated on 2026-12-15 with `python -m frp backtest`. Temporal validation: each week the model is fitted only with earlier matches. Prediction = score with maximum expected points (win 2/3/6, draw 3/6). Odds: pre-match average (`Avg`), the same ones available in production.

- **Weight selection** model/market: 2025/26 season (380 matches) → model weight **0.5**.
- **Measurement** (out of sample): 2026/27 season to date (162 matches), not used to choose anything.

## Out-of-sample measurement (2026/27)

| Strategy | 1X2 accuracy | Exact | Points/match | 1X2 log-loss |
|---|---|---|---|---|
| Model only (weight 1) | 51.9% | 10.5% | 1.57 | 0.964 |
| Market only (weight 0) | 57.4% | 13.0% | 1.80 | 0.936 |
| **Blend (model weight 0.5)** | 55.6% | 12.3% | 1.73 | 0.948 |
| Naive: 2-1 to the favourite, 1-1 if no odds | 54.3% | 11.1% | 1.66 | 0.936 |
| Adrián on Kicktipp (this season, LaLiga + Champions) | 60.0% | 11.7% | ≈1.8 (estimated) | – |

Adrián's row is not computed on the same matches: it comes from his Kicktipp stats and includes the Champions League. His points per match are estimated from his percentages: 6×11.7% + 3×12.9% + ~2.05×35.4% ≈ 1.8. It's a reference, not an exact comparison. With ~150 matches, differences of ±0.1 pts/match are noise.

## Weight selection (2025/26, in sample)

| Model weight | 1X2 accuracy | Exact | Points/match | 1X2 log-loss |
|---|---|---|---|---|
| 0.0 | 53.4% | 15.0% | 1.81 | 0.964 |
| 0.1 | 53.7% | 15.0% | 1.82 | 0.965 |
| 0.2 | 53.4% | 15.5% | 1.82 | 0.966 |
| 0.3 | 53.2% | 15.5% | 1.82 | 0.967 |
| 0.4 | 53.2% | 15.5% | 1.82 | 0.968 |
| 0.5 | 53.7% | 15.8% | 1.84 | 0.970 |
| 0.6 | 53.2% | 15.5% | 1.82 | 0.971 |
| 0.7 | 53.2% | 15.3% | 1.81 | 0.973 |
| 0.8 | 53.2% | 15.3% | 1.81 | 0.976 |
| 0.9 | 52.9% | 15.3% | 1.80 | 0.978 |
| 1.0 | 52.4% | 15.0% | 1.78 | 0.980 |

## On trial: 1X2 odds + over/under 2.5 goals

Candidate from the model comparison. Tracked on the same matches as production (those with goal odds) until the end of the season; it only replaces production if the edge holds with ~380 matches.

| Season | Matches | Trial (pts/match) | Production (pts/match) | Difference |
|---|---|---|---|---|
| 2025/26 | 380 | 1.79 | 1.84 | -0.05 |
| 2026/27 | 162 | 1.97 | 1.73 | +0.24 |

## Champions (result after extra time and penalties, as Kicktipp scores it)

Since 2024-07-01, 486 matches. Model only: ESPN doesn't keep the odds of past matches (we're saving them from now on). Joint model LaLiga + Champions + Copa + 10 European leagues, with a goal level per competition.

| Strategy | 1X2 accuracy | Exact | Points/match | 1X2 log-loss |
|---|---|---|---|---|
| Model | 59.9% | 7.6% | 1.64 | 0.904 |
| Fixed: 2-1 to the home side | 50.4% | 7.0% | 1.41 | 1.099 |
| Fixed: 1-1 | 15.8% | 5.6% | 0.64 | 1.099 |

## Copa (result after extra time and penalties, as Kicktipp scores it)

Since 2024-07-01, 66 matches (round of 32 onwards only). Model only: ESPN doesn't keep the odds of past matches (we're saving them from now on). Joint model LaLiga + Champions + Copa + 10 European leagues + Segunda, with a goal level per competition.

| Strategy | 1X2 accuracy | Exact | Points/match | 1X2 log-loss |
|---|---|---|---|---|
| Model | 74.2% | 10.6% | 2.12 | 0.583 |
| Fixed: 2-1 to the home side | 34.8% | 3.0% | 0.94 | 1.099 |
| Fixed: 1-1 | 3.0% | 0.0% | 0.09 | 1.099 |

## Bar pool: Primera RFEF group 1 1X2

Temporal validation since 2026-07-01 (159 matches). Dixon-Coles model with that league only (no odds). The most likely result is picked.

| Strategy | 1X2 accuracy |
|---|---|
| Model | 40.9% |
| Home side always wins | 42.8% |
