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
