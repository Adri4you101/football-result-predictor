# Why 1-0 and 2-1? Bolder scores against the production pick

Generated with `experiments/scorelines/compare.py`. Every LaLiga and Premier League match since 2023/24 with average pre-match 1X2 and over/under 2.5 odds (football-data.co.uk), predicted with the production market model from its own odds only (nothing fitted, no future data). Kicktipp: win 2/3/6, draw 3/6.

## LaLiga (1312 matches)

Most frequent real results: 1-1 14.3%, 1-0 12.0%, 2-1 8.7%, 1-2 7.4%, 0-1 7.1%, 0-0 6.2%, 2-0 6.2%, 0-2 4.7%

| Strategy | Pts/match | Δ vs production [95% CI] | Exact | Most common picks |
|---|---|---|---|---|
| production (max expected points) | 1.842 | – | 15.5% | 1-0 41%, 1-1 14%, 0-1 12%, 2-1 11% |
| most likely score | 1.579 | -0.264 [-0.404; -0.116] | 15.1% | 1-1 63%, 1-0 14%, 2-0 12%, 0-2 3% |
| never 1-0/2-1/0-1/1-2 | 1.636 | -0.206 [-0.328; -0.084] | 12.3% | 2-0 45%, 1-1 34%, 0-2 16%, 0-0 2% |
| favourite by 2+ (2-0, 3-1…) | 1.551 | -0.291 [-0.382; -0.199] | 9.8% | 2-0 60%, 0-2 23%, 1-1 14%, 0-0 1% |
| one goal more, same result | 1.655 | -0.188 [-0.277; -0.098] | 9.6% | 2-1 39%, 2-2 14%, 1-2 12%, 2-0 8% |

## Premier (1300 matches)

Most frequent real results: 1-1 11.5%, 2-1 9.1%, 2-2 7.6%, 0-1 7.0%, 2-0 6.9%, 1-2 6.5%, 1-0 6.2%, 0-2 5.6%

| Strategy | Pts/match | Δ vs production [95% CI] | Exact | Most common picks |
|---|---|---|---|---|
| production (max expected points) | 1.606 | – | 11.0% | 2-1 33%, 1-2 24%, 1-0 15%, 2-0 10% |
| most likely score | 1.452 | -0.154 [-0.296; -0.012] | 12.8% | 1-1 70%, 2-0 15%, 2-1 5%, 0-2 5% |
| never 1-0/2-1/0-1/1-2 | 1.522 | -0.084 [-0.179; +0.018] | 10.1% | 2-0 48%, 0-2 25%, 1-1 22%, 3-2 2% |
| favourite by 2+ (2-0, 3-1…) | 1.505 | -0.101 [-0.185; -0.018] | 9.2% | 2-0 58%, 0-2 32%, 1-1 7%, 1-3 2% |
| one goal more, same result | 1.492 | -0.115 [-0.200; -0.028] | 7.6% | 2-1 20%, 3-1 18%, 3-2 15%, 2-3 13% |

## both (2612 matches)

Most frequent real results: 1-1 12.9%, 1-0 9.1%, 2-1 8.9%, 0-1 7.0%, 1-2 6.9%, 2-0 6.5%, 2-2 6.0%, 0-0 5.6%

| Strategy | Pts/match | Δ vs production [95% CI] | Exact | Most common picks |
|---|---|---|---|---|
| production (max expected points) | 1.725 | – | 13.2% | 1-0 28%, 2-1 22%, 1-2 17%, 1-1 10% |
| most likely score | 1.516 | -0.209 [-0.313; -0.108] | 14.0% | 1-1 66%, 2-0 13%, 1-0 8%, 0-2 4% |
| never 1-0/2-1/0-1/1-2 | 1.580 | -0.145 [-0.226; -0.062] | 11.2% | 2-0 47%, 1-1 28%, 0-2 20%, 0-0 1% |
| favourite by 2+ (2-0, 3-1…) | 1.528 | -0.196 [-0.258; -0.134] | 9.5% | 2-0 59%, 0-2 27%, 1-1 10%, 1-3 1% |
| one goal more, same result | 1.574 | -0.151 [-0.212; -0.090] | 8.6% | 2-1 29%, 3-1 12%, 2-2 10%, 1-2 10% |

## Conclusion

The production pick is the best of these strategies in both leagues; every bolder rule loses 0.08–0.29 pts/match
(paired CIs below 0 except "never 1-0/2-1" in the Premier, also worse). The 1-0 / 2-1 / 1-2 / 0-1 picks are not a
bug: most wins are by one goal, and Kicktipp pays the goal difference (3 pts), so a one-goal margin collects 3 points
from every one-goal win (1-0, 2-1, 3-2…) and 6 when exact. The model does pick 1-1 (14% in LaLiga), 2-0 or 0-2 when
the odds say so. Being different from the rivals is a pool question (the planner in `frp/pool.py`), not a
better-score question.

## Big favourites: winning margin and bolder picks

Generated with `experiments/scorelines/favourites.py`. Matches grouped by the favourite's win probability (from the odds). "Predicted" = what the production model expected; "actual" = what happened. Points: the production pick against always picking that score for the favourite (Δ, paired 95% CI).

### LaLiga

| Favourite's win probability | Matches | Wins by 1 (pred → actual) | Wins by 2 | Wins by 3+ | Production picks (favourite first) | Production pts | 1-0 | 2-1 | 2-0 | 3-1 | 3-0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 55%–65% | 230 | 24% → 32% | 18% → 15% | 16% → 17% | 1-0 74%, 2-1 26% | 2.10 | -0.026 [-0.117; +0.065] | -0.130 [-0.300; +0.052] | -0.400 [-0.657; -0.130] | -0.543 [-0.783; -0.313] | -0.465 [-0.713; -0.226] |
| 65%–75% | 133 | 23% → 30% | 21% → 18% | 26% → 29% | 2-0 47%, 1-0 33%, 2-1 20% | 2.15 | +0.105 [-0.113; +0.323] | +0.060 [-0.211; +0.346] | -0.128 [-0.376; +0.128] | -0.263 [-0.542; -0.015] | -0.120 [-0.436; +0.195] |
| 75%–100% | 86 | 20% → 28% | 21% → 23% | 39% → 41% | 2-0 88%, 3-0 8%, 3-1 3% | 2.62 | -0.186 [-0.640; +0.267] | -0.221 [-0.651; +0.244] | -0.128 [-0.314; +0.012] | -0.337 [-0.651; -0.012] | -0.186 [-0.570; +0.233] |

### Premier

| Favourite's win probability | Matches | Wins by 1 (pred → actual) | Wins by 2 | Wins by 3+ | Production picks (favourite first) | Production pts | 1-0 | 2-1 | 2-0 | 3-1 | 3-0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 55%–65% | 285 | 23% → 24% | 18% → 18% | 18% → 15% | 2-1 69%, 1-0 31% | 1.66 | -0.011 [-0.116; +0.105] | -0.063 [-0.147; +0.021] | -0.084 [-0.302; +0.123] | -0.137 [-0.347; +0.067] | -0.319 [-0.502; -0.147] |
| 65%–75% | 173 | 23% → 25% | 21% → 24% | 26% → 23% | 2-0 54%, 2-1 32%, 1-0 14% | 2.17 | -0.179 [-0.422; +0.058] | -0.075 [-0.329; +0.150] | -0.087 [-0.306; +0.139] | -0.208 [-0.486; +0.058] | -0.289 [-0.595; +0.000] |
| 75%–100% | 89 | 20% → 30% | 21% → 27% | 39% → 25% | 2-0 85%, 3-0 15% | 2.19 | +0.056 [-0.348; +0.449] | +0.191 [-0.258; +0.618] | +0.124 [+0.011; +0.270] | +0.090 [-0.236; +0.416] | -0.157 [-0.551; +0.225] |

### both

| Favourite's win probability | Matches | Wins by 1 (pred → actual) | Wins by 2 | Wins by 3+ | Production picks (favourite first) | Production pts | 1-0 | 2-1 | 2-0 | 3-1 | 3-0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 55%–65% | 515 | 24% → 27% | 18% → 17% | 17% → 16% | 1-0 50%, 2-1 50% | 1.86 | -0.017 [-0.087; +0.064] | -0.093 [-0.192; +0.000] | -0.225 [-0.396; -0.056] | -0.318 [-0.470; -0.167] | -0.384 [-0.532; -0.233] |
| 65%–75% | 306 | 23% → 27% | 21% → 22% | 26% → 26% | 2-0 51%, 2-1 26%, 1-0 23% | 2.16 | -0.056 [-0.225; +0.114] | -0.016 [-0.203; +0.170] | -0.105 [-0.271; +0.056] | -0.232 [-0.428; -0.036] | -0.216 [-0.428; +0.003] |
| 75%–100% | 175 | 20% → 29% | 21% → 25% | 39% → 33% | 2-0 87%, 3-0 11%, 3-1 2% | 2.40 | -0.063 [-0.354; +0.240] | -0.011 [-0.326; +0.297] | +0.000 [-0.109; +0.103] | -0.120 [-0.360; +0.109] | -0.171 [-0.451; +0.109] |

**Conclusion (big favourites).** The model already picks 2-0 for clear favourites (88% of the picks above 75% in
LaLiga, 85% in the Premier League; 3-0 sometimes) and 1-0 / 2-1 only for narrow ones. It does not underestimate
blowouts: wins by 3+ were expected 39% and happened 41% (LaLiga) and 25% (Premier League). What it underestimates a
little is the narrow win (wins by 1: 20–24% expected, 24–32% actual). Always 3-1 or 3-0 for the favourite loses
points in every band; 2-0 instead of the production pick is level or worse, except the Premier League's biggest
favourites (+0.12, 89 matches: a single cell out of 30, consistent with chance).
