# LaLiga (901 matches, 901 with odds)

## Mean predicted P(draw) against actual frequency

| Season | n | Model | Market | Blend 0.5 | Actual | Actual 0-0 | Actual 1-1 | Actual 2-2 |
|---|---|---|---|---|---|---|---|---|
| 2024/25 | 380 | 25.9% | 26.0% | 25.9% | 25.5% | 5.5% | 15.0% | 4.2% |
| 2025/26 | 380 | 25.0% | 26.0% | 25.5% | 24.5% | 3.9% | 15.3% | 4.2% |
| 2026/27 | 141 | 24.2% | 24.2% | 24.2% | 24.8% | 9.2% | 12.8% | 2.1% |
| Total | 901 | 25.3% | 25.7% | 25.5% | 25.0% | 5.4% | 14.8% | 3.9% |

## Specific draws (2024/25–2026/27)

| Season | 0-0 predicted | 0-0 actual | 1-1 predicted | 1-1 actual | 2-2 predicted | 2-2 actual |
|---|---|---|---|---|---|---|
| 2024/25 | 9.2% | 5.5% | 11.7% | 15.0% | 4.2% | 4.2% |
| 2025/26 | 8.5% | 3.9% | 11.6% | 15.3% | 4.5% | 4.2% |
| 2026/27 | 7.1% | 9.2% | 11.0% | 12.8% | 4.8% | 2.1% |
| Total | 8.6% | 5.4% | 11.5% | 14.8% | 4.4% | 3.9% |

0-0: predicted 8.6%, actual 5.4%, z = -3.3

1-1: predicted 11.5%, actual 14.8%, z = +3.0

(Predicted = blend 0.5; the model alone gives almost the same.) Actual frequency in 2023/24 (no prediction, it's the first training year): 0-0 8.2%, 1-1 13.4%.

## Calibration by bands (2024/25–2026/27)

**Model alone**

| P(X) band | n | Mean P(X) | Actual draws | Standard error |
|---|---|---|---|---|
| 0.0%–20.0% | 133 | 16.3% | 6.0% | ±2.1% |
| 20.0%–23.0% | 127 | 21.6% | 18.1% | ±3.4% |
| 23.0%–26.0% | 222 | 24.7% | 29.7% | ±3.1% |
| 26.0%–29.0% | 201 | 27.4% | 31.3% | ±3.3% |
| 29.0%–32.0% | 152 | 30.4% | 30.9% | ±3.7% |
| 32.0%–100.0% | 66 | 33.9% | 27.3% | ±5.5% |

Mean predicted 25.3%, actual 25.0%; calibration slope 1.42 (1 = good; >1 = the real differences between matches are larger than the model predicts; <1 = it exaggerates them). Std. dev. of P(X): 0.052.

**Market alone**

| P(X) band | n | Mean P(X) | Actual draws | Standard error |
|---|---|---|---|---|
| 0.0%–20.0% | 141 | 15.5% | 6.4% | ±2.1% |
| 20.0%–23.0% | 74 | 21.5% | 20.3% | ±4.7% |
| 23.0%–26.0% | 147 | 24.6% | 20.4% | ±3.3% |
| 26.0%–29.0% | 263 | 27.7% | 30.4% | ±2.8% |
| 29.0%–32.0% | 229 | 30.4% | 32.8% | ±3.1% |
| 32.0%–100.0% | 47 | 33.1% | 34.0% | ±6.9% |

Mean predicted 25.7%, actual 25.0%; calibration slope 1.68 (1 = good; >1 = the real differences between matches are larger than the model predicts; <1 = it exaggerates them). Std. dev. of P(X): 0.054.

**Blend 0.5**

| P(X) band | n | Mean P(X) | Actual draws | Standard error |
|---|---|---|---|---|
| 0.0%–20.0% | 130 | 15.9% | 6.2% | ±2.1% |
| 20.0%–23.0% | 95 | 21.6% | 16.8% | ±3.8% |
| 23.0%–26.0% | 184 | 24.6% | 25.5% | ±3.2% |
| 26.0%–29.0% | 259 | 27.5% | 32.0% | ±2.9% |
| 29.0%–32.0% | 182 | 30.4% | 30.8% | ±3.4% |
| 32.0%–100.0% | 51 | 33.2% | 29.4% | ±6.4% |

Mean predicted 25.5%, actual 25.0%; calibration slope 1.67 (1 = good; >1 = the real differences between matches are larger than the model predicts; <1 = it exaggerates them). Std. dev. of P(X): 0.051.

## Draw risk in three levels (proposal for the website)

| Level (blend P(X)) | Season | n | % matches | Mean P(X) | Actual draws |
|---|---|---|---|---|---|
| low (0.0%–23.0%) | 2024/25 | 90 | 23.7% | 18.2% | 14.4% |
| low (0.0%–23.0%) | 2025/26 | 90 | 23.7% | 18.6% | 10.0% |
| low (0.0%–23.0%) | 2026/27 | 45 | 31.9% | 18.0% | 4.4% |
| low (0.0%–23.0%) | Total | 225 | 25.0% | 18.3% | 10.7% |
| medium (23.0%–28.0%) | 2024/25 | 132 | 34.7% | 25.5% | 26.5% |
| medium (23.0%–28.0%) | 2025/26 | 168 | 44.2% | 26.0% | 27.4% |
| medium (23.0%–28.0%) | 2026/27 | 71 | 50.4% | 26.0% | 29.6% |
| medium (23.0%–28.0%) | Total | 371 | 41.2% | 25.8% | 27.5% |
| high (28.0%–100.0%) | 2024/25 | 158 | 41.6% | 30.7% | 31.0% |
| high (28.0%–100.0%) | 2025/26 | 122 | 32.1% | 30.1% | 31.1% |
| high (28.0%–100.0%) | 2026/27 | 25 | 17.7% | 30.1% | 48.0% |
| high (28.0%–100.0%) | Total | 305 | 33.9% | 30.4% | 32.5% |

## Dixon-Coles rho (weekly fit, LaLiga-only model)

| Season | mean rho | min | max |
|---|---|---|---|
| 2024/25 | -0.044 | -0.125 | 0.042 |
| 2025/26 | -0.004 | -0.041 | 0.029 |
| 2026/27 | -0.016 | -0.045 | 0.013 |
Mean P(X) with the fitted rho 25.3%; with rho = 0 24.8%.

# Champions, league/group phase: 378 matches (joint model, no historical odds)

| Season | n | Model P(X) | Actual |
|---|---|---|---|
| 2024/25 | 144 | 21.6% | 12.5% |
| 2025/26 | 144 | 19.9% | 17.4% |
| 2026/27 | 90 | 18.8% | 12.2% |
| Total | 378 | 20.3% | 14.3% |

**Champions, league/group phase: bands (model)**

| P(X) band | n | Mean P(X) | Actual draws | Standard error |
|---|---|---|---|---|
| 0.0%–20.0% | 143 | 14.9% | 9.8% | ±2.5% |
| 20.0%–23.0% | 111 | 21.5% | 13.5% | ±3.2% |
| 23.0%–26.0% | 92 | 24.3% | 19.6% | ±4.1% |
| 26.0%–29.0% | 20 | 27.2% | 35.0% | ±10.7% |
| 29.0%–32.0% | 10 | 30.5% | 0.0% | ±0.0% |
| 32.0%–100.0% | 2 | 35.8% | 0.0% | ±0.0% |

Mean predicted 20.3%, actual 14.3%; calibration slope 0.49 (1 = good; >1 = the real differences between matches are larger than the model predicts; <1 = it exaggerates them). Std. dev. of P(X): 0.054.

# Champions, knockouts (at 90'): 90 matches (joint model, no historical odds)

| Season | n | Model P(X) | Actual |
|---|---|---|---|
| 2024/25 | 45 | 22.0% | 20.0% |
| 2025/26 | 45 | 20.3% | 20.0% |
| Total | 90 | 21.2% | 20.0% |

# Copa from the round of 16 (at 90'): 34 matches (joint model, no historical odds)

| Season | n | Model P(X) | Actual |
|---|---|---|---|
| 2024/25 | 17 | 20.5% | 17.6% |
| 2025/26 | 17 | 20.7% | 17.6% |
| Total | 34 | 20.6% | 17.6% |

Joint model rho by season: 2024/25 0.001, 2025/26 0.043, 2026/27 0.011
