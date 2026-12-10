# Comparison of goal models (LaLiga, 90')

Generated on 2026-12-07 with `experiments/models/compare.py` (full output in
`experiments/models/results/output.txt` and `results.json`).

## Executive summary

- **No model significantly beats the current blend** (Dixon-Coles + 1X2 odds at 50%)
  in Kicktipp points per match. With 141 test matches the 95% intervals span ±0.3 pts/match,
  and even pooling 901 matches there's no difference that couldn't be noise.
- The only candidate worth tracking is **"market 1X2 + over/under 2.5"**: a Dixon-Coles whose
  λ home, λ away and ρ are fitted to exactly reproduce P(1), P(2) and P(over 2.5 goals) from the
  average odds. It uses no team model at all. In 2026/27 it scored **2.04 pts/match against 1.79**
  (+0.26, CI [+0.01; +0.53]), but in 2025/26 it was worse (−0.05) and in 2024/25 almost the same (+0.04).
  Over the three seasons: **+0.03 [−0.06; +0.12]**. In other words: just as good or slightly better, without proof.
- What is significant: **the market's 1X2 probabilities alone are better calibrated than the
  blend** (log-loss −0.009 [−0.014; −0.004] over the three seasons; RPS 0.192 against 0.195). Blending
  the Dixon-Coles at 50% worsens the 1X2 shown on the website, even though it doesn't change the points.
- Bivariate Poisson and negative binomial **add nothing**: the data reduce them to an independent
  Poisson (covariance λ3 ≈ 0.06 and dispersion α at the minimum, 0.0001). SARIMAX is clearly worse.
  The mean-rate baseline is by far the worst.
- **Recommendation:** don't change production for now. As a cheap proposal (no new sources: the
  `Avg>2.5`/`Avg<2.5` odds already come in `fixtures.csv`), log the "market 1X2 + over/under 2.5"
  prediction in parallel for the rest of the season and decide with more matches (see the end).

Machine learning models (Ridge, Random Forest, XGBoost), deep learning (LSTM, 1D CNN) and the Bayesian
Poisson via MCMC were ruled out by Adrián (training cost); they haven't been measured.

## Method

- **Data:** `data/raw/SP1_*.csv` (co.uk, LaLiga 2023/24–2026/27, 1,281 matches, all with average pre-match
  1X2 and over/under 2.5 odds). There was no need to download older seasons.
- **Temporal validation (walk-forward):** each week, all models are fitted only with matches
  before that week's Monday and predict that week's matches. Never random k-fold.
  A test checks that changing results after the cutoff doesn't alter any prediction.
- **Hyperparameter selection in 2025/26** (380 matches): ξ (time decay) of each family
  by 1X2 log-loss among {0.001; 0.0019; 0.003} — 0.0019 won in all three — and the model weight against
  the market by points/match in {0; 0.1; …; 1}, as in production.
- **Out-of-sample measurement in 2026/27** (141 matches played). As a control, 2024/25 (380 matches,
  training with 2023/24 and what had been played of 2024/25), also not used to choose anything.
- **Prediction:** score with maximum expected points (win 2/3/6, draw 3/6), with the same
  tie-break as `frp.kicktipp.best_prediction` (vectorised version; a test checks they match).
- **Metrics:** points/match (main), 1X2 accuracy, exact scores, 1X2 log-loss, RPS. 95% intervals by
  match bootstrap (5,000 resamples), of the value and of the **paired difference with production**
  (finer: both models are measured on the same matches).

### Models

| Model | What it is | Weekly fit (median) |
|---|---|---|
| Baseline | Independent Poisson with the average home and away goals (time-weighted) | <1 ms |
| Dixon-Coles | The production one (`frp/model/dixon_coles.py`), ξ=0.0019, ridge 2 | 6 ms |
| Bivariate Poisson | Karlis-Ntzoufras: attack/defence per team + common covariance λ3; ridge 2 | 20 ms |
| Negative binomial | Log GLM with attack/defence per team and common dispersion α (NB2); ridge 2 | 7 ms |
| SARIMAX | Per team, ARX(1) on goals for and against (exogenous: at home), last 76 matches | 0.2 s |
| Market 1X2 | Probabilities without margin spread with the shape of another matrix (`blend` with weight 0) | – |
| Market 1X2 + goals | Dixon-Coles reproducing the market's P(1), P(2) and P(over 2.5) | 1.5 ms/match |
| Ensemble | Mean of the DC + bivariate + negative binomial matrices | sum of the three |

Each model was tested alone, blended with the market's 1X2 (like production) and in a linear pool with the
"market 1X2 + goals" matrix. Everything fits in milliseconds: cost decides nothing.

## Out-of-sample results: 2026/27 (141 matches)

Sorted by points/match. "Diff." is the paired difference with production.

| Strategy | Points/match [95% CI] | Diff. with production [95% CI] | 1X2 | Exact | Log-loss | RPS |
|---|---|---|---|---|---|---|
| Market 1X2 + goals (over/under 2.5) alone | **2.04** [1.70; 2.41] | **+0.26** [+0.01; +0.53] | 60.3% | 17.0% | 0.932 | 0.188 |
| Bivariate Poisson + market 1X2 and goals (weight 0.2) | 1.91 [1.58; 2.26] | +0.12 [−0.09; +0.34] | 58.9% | 14.2% | 0.936 | 0.189 |
| Ensemble DC+BP+NB + market 1X2 and goals (weight 0.2) | 1.91 [1.58; 2.26] | +0.12 [−0.09; +0.34] | 58.9% | 14.2% | 0.936 | 0.189 |
| SARIMAX + market 1X2 (weight 0.2) | 1.89 [1.58; 2.23] | +0.11 [−0.14; +0.36] | 59.6% | 12.8% | 0.943 | 0.191 |
| Market 1X2 alone (mean-rate Poisson shape) | 1.89 [1.57; 2.22] | +0.11 [−0.21; +0.44] | 58.9% | 12.8% | 0.932 | 0.188 |
| Negative binomial + market 1X2 and goals (weight 0.2) | 1.89 [1.56; 2.24] | +0.10 [−0.11; +0.32] | 58.2% | 14.2% | 0.936 | 0.189 |
| Market 1X2 alone (Dixon-Coles shape = current weight 0) | 1.86 [1.53; 2.20] | +0.07 [−0.11; +0.26] | 57.4% | 14.2% | 0.932 | 0.188 |
| Negative binomial + market 1X2 (weight 0.1) | 1.82 [1.50; 2.14] | +0.03 [−0.13; +0.19] | 57.4% | 12.8% | 0.934 | 0.188 |
| **PRODUCTION: Dixon-Coles + market 1X2 (weight 0.5)** | **1.79** [1.47; 2.11] | – | 56.0% | 13.5% | 0.944 | 0.191 |
| Bivariate Poisson + market 1X2 (weight 0.1) | 1.75 [1.45; 2.08] | −0.04 [−0.23; +0.14] | 56.7% | 11.3% | 0.933 | 0.188 |
| Ensemble DC+BP+NB + market 1X2 (weight 0.5) | 1.75 [1.42; 2.07] | −0.04 [−0.11; +0.00] | 55.3% | 12.8% | 0.943 | 0.191 |
| Dixon-Coles + market 1X2 and goals (weight 0.8) | 1.70 [1.38; 2.04] | −0.09 [−0.21; +0.02] | 53.9% | 12.8% | 0.954 | 0.193 |
| Ensemble DC+BP+NB alone | 1.67 [1.36; 1.99] | −0.12 [−0.29; +0.03] | 55.3% | 10.6% | 0.961 | 0.195 |
| Dixon-Coles alone | 1.66 [1.35; 1.99] | −0.13 [−0.30; +0.01] | 53.9% | 11.3% | 0.962 | 0.195 |
| Bivariate Poisson alone | 1.65 [1.35; 1.96] | −0.14 [−0.32; +0.01] | 55.3% | 9.9% | 0.960 | 0.195 |
| Negative binomial alone | 1.65 [1.34; 1.96] | −0.14 [−0.31; +0.00] | 54.6% | 10.6% | 0.961 | 0.195 |
| SARIMAX alone | 1.55 [1.25; 1.87] | −0.24 [−0.53; +0.05] | 51.8% | 9.2% | 1.024 | 0.214 |
| Baseline: mean-rate Poisson | 1.29 [1.00; 1.61] | −0.50 [−0.79; −0.19] | 41.1% | 8.5% | 1.086 | 0.236 |

(SARIMAX + market 1X2 and goals chose weight 0 in 2025/26, so it's identical to the market alone.)

**Careful with the first row.** It's the best of 19 strategies over 141 matches: the winner of many
comparisons with small samples is almost always inflated. Its difference interval barely
excludes 0 and in 2025/26 it was below production.

## Cross-check: other seasons

| Strategy | 2025/26 (selection, 380) | 2024/25 (control, 380) | 2024/25 + 2026/27 (521) | All three (901) |
|---|---|---|---|---|
| **Production (DC + market 1X2, 0.5)** | 1.84 | 1.78 | 1.78 | 1.81 |
| Market 1X2 + goals alone | 1.79 (−0.05) | 1.82 (+0.04) | 1.88 (+0.10 [−0.03; +0.23]) | 1.84 (+0.03 [−0.06; +0.12]) |
| Bivariate + market 1X2 and goals (0.2) | 1.83 (−0.01) | 1.81 (+0.03) | 1.84 (+0.05 [−0.05; +0.16]) | 1.84 (+0.03 [−0.04; +0.10]) |
| Market 1X2 alone (DC shape) | 1.81 (−0.03) | 1.82 (+0.04) | 1.83 (+0.05 [−0.07; +0.16]) | 1.82 (+0.01 [−0.07; +0.10]) |
| Dixon-Coles alone | 1.78 (−0.06) | 1.68 (−0.10) | 1.67 (−0.11 [−0.21; −0.01]) | 1.72 (−0.09 [−0.16; −0.02]) |
| Negative binomial alone | 1.77 | 1.65 | 1.65 (−0.14) | 1.70 (−0.11 [−0.19; −0.04]) |
| Bivariate Poisson alone | 1.74 | 1.62 | 1.63 (−0.15) | 1.68 (−0.13 [−0.22; −0.05]) |
| SARIMAX alone | 1.76 | 1.71 | 1.67 (−0.12) | 1.71 (−0.10 [−0.22; +0.01]) |
| Baseline | 1.59 | 1.57 | 1.50 (−0.29) | 1.54 (−0.27 [−0.41; −0.14]) |

2025/26 favours production by construction (its 0.5 weight was chosen with those matches). Even so,
pooling the three seasons no alternative is significantly above it.

1X2 log-loss over the three seasons: market 0.954; production blend 0.963; Dixon-Coles alone 0.977;
SARIMAX 1.009; baseline 1.064. The market − production difference (−0.009 [−0.014; −0.004]) is the
only significant improvement in the whole study, and it's about calibration, not points.

### Where do the points come from?

Predicted scores (2026/27): production picks 1-0 42%, 2-1 18%, 1-2 15%, 0-1 12%, 2-0 8%,
**1-1 only 1%**; "market + goals" picks 1-0 33%, 2-1 17%, 1-2 15%, **1-1 10%**, 2-0 9%. Over the three
seasons the blend almost never predicts a draw (1–7%), and the goals market, by spotting tight
matches (under 2.5 goals likely and an even 1X2), picks 1-1 in 10–16%. In 2026/27 there are also
more goals (2.94 per match against 2.62–2.70 before) and the goal odds adapt faster than
a model weighting two seasons of history.

## What isn't worth it and why

- **Bivariate Poisson:** the estimated covariance is ~0.06 goals; its matrices are almost identical to those of
  an independent Poisson. Same log-loss as Dixon-Coles (0.977) and three times slower. Dixon-Coles's ρ
  correction already covers what little dependence there is in low scores.
- **Negative binomial:** α goes to the lower bound in every fit: once the opponents are modelled,
  LaLiga goals have no overdispersion. It's a Poisson by another name.
- **SARIMAX:** the per-team series are short (≤ 76 matches), very noisy, and the model doesn't know who
  each team is playing (only home/away). Much worse log-loss (1.009). Blended with the market it chooses
  weight 0 or 0.2 and adds nothing.
- **Ensemble DC + bivariate + negative binomial:** averages three almost identical models, so it doesn't
  diversify anything; it ends up equal to or worse than Dixon-Coles.
- **Mean-rate baseline:** ignores the teams; only useful as a floor (−0.27 pts/match).
- **Tuning ξ by points:** with ξ between 0.001 and 0.003 the log-loss barely changes (0.9804–0.9814) but the
  points in 2025/26 vary by 0.08 (1.71–1.78): one season's points/match are too noisy
  to choose fine hyperparameters. It's the same reason production's 0.5 weight isn't
  reliable either (in 2025/26 all weights from 0 to 0.8 are within ±0.03).

## Cost / benefit

| Option | Cost | Measured benefit |
|---|---|---|
| Leave it as it is | 0 | Reference |
| Market 1X2 + over/under 2.5 (no Dixon-Coles in LaLiga) | Read `Avg>2.5`/`Avg<2.5` from `fixtures.csv` and ~30 lines (3-parameter fit per match, ~1.5 ms). The Dixon-Coles is still needed for the Champions League/Copa and as a fallback without odds. | +0.03 pts/match over 901 matches (not significant); better calibrated 1X2 (significant) |
| Bivariate or negative binomial | New code, slower | None |
| SARIMAX | New dependency (statsmodels), 0.2 s per week | Negative |

## Proposal (not applied to production)

There's no clear winner, so **`frp/` isn't changed**. If Adrián wants to act, the lowest-risk
option is:

1. Also store the over/under 2.5 odds (`Avg>2.5`, `Avg<2.5`) that `fixtures.csv` already has.
2. Compute in parallel, without showing it as a recommendation, the "market 1X2 + goals" prediction
   (`experiments/models/market.py::goals_matrix`) and record it next to production's.
3. Review at the end of the 2026/27 season (≈380 matches): if the paired difference is still positive and
   its interval excludes 0, switch LaLiga to "market 1X2 + goals" (or to a 0.2 model / 0.8 goals-market
   pool, which was just as good and keeps some model). Meanwhile, if a better calibrated 1X2 is wanted
   on the website, showing the market's costs nothing.

## Reproduce

```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]' -r experiments/models/requirements.txt
PYTHONPATH=. .venv/bin/python experiments/models/compare.py --redo   # ~30 s on a laptop
PYTHONPATH=. .venv/bin/python -m pytest experiments/models/tests
```

Environment: Python 3.14, statsmodels 0.15 (only for SARIMAX). Nothing else needed was installed.
