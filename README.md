<div align="center">

# ⚽ Football Result Predictor

**A co-pilot for football prediction pools: cold probabilities, the score that earns the most points and alerts when the lineups come out.**

LaLiga · Champions League · Copa del Rey

![status](https://img.shields.io/badge/status-in%20progress-15803d)
![python](https://img.shields.io/badge/python-3.12-15803d)
![cost](https://img.shields.io/badge/cost-0%20%E2%82%AC-15803d)

**[Open the website →](https://adri4you101.github.io/football-result-predictor/)**

</div>

---

## What does it do?

For each match of the matchday:

| | |
|---|---|
| 📊 **1X2 in %** | Probability of a home win, a draw and an away win. |
| 🎯 **The 3 most likely scores** | Each with its probability. |
| 🏆 **The best score for the pool** | The one with the **most expected points** under the pool's rules, which isn't always the most likely. |
| 📋 **Official lineup vs usual XI** | When the XI comes out (~1 h before), it detects which starters are missing and recomputes. |
| 📲 **Telegram alert** | When the confirmed lineup is out, with the recommended score. |
| 📒 **Honest record** | Model vs own prediction vs actual result, matchday by matchday. |

## Why isn't the "most likely" score always the best?

With these scoring rules:

| | Tendency | Goal difference | Exact |
|---|:-:|:-:|:-:|
| **Win** | 2 | 3 | 6 |
| **Draw** | 3 | – | 6 |

a correct draw gives at least 3 points and a win with only the right sign, 2. That's why the tool computes, for every possible score, **how many points it would give on average** and recommends the maximum.

## How it works

```
 Free sources                 GitHub Actions                   GitHub Pages
 ────────────                 ──────────────                   ────────────
 results, fixtures       ──▶  Dixon-Coles model           ──▶  mobile website
 pre-match odds               + odds                           (matchday list
 lineups                      + usual XI                        and match detail)
                              ▼
                              Telegram alert
```

- **Model:** Poisson / Dixon-Coles goals per team, with more weight on recent matches, blended with the implied probabilities of the odds.
- **Result that is scored:** at 90 min in LaLiga and the Copa (a draw counts as a draw); in the Champions League, after extra time and penalties with the shootout goals added (2-2 and 4-3 on penalties = 6-5), simulating both.
- **No servers, no cost:** everything runs on GitHub Actions and is published as a static website.

## Usage

```bash
pip install -e '.[dev]'
python -m frp update     # downloads history, fixtures and odds
python -m frp predict    # writes site/data/*.json
python -m frp backtest   # evaluates the model and writes docs/EVALUATION.md
python -m frp alert      # if a confirmed XI is out for a match in the next hour, recomputes and alerts
pytest -q && node --test 'site/test/*.test.mjs'
```

Keys go in `.env` (see `.env.example`) or in GitHub Actions secrets.

## About accuracy

No magic numbers: accuracy **is measured** on real matches with temporal validation (each week the model only sees earlier matches), and published as is in [`docs/EVALUATION.md`](docs/EVALUATION.md).

First out-of-sample measurement: LaLiga 2026/27 up to December (141 matches; the model/odds weight was chosen with 2025/26):

| | 1X2 accuracy | Exact | Points/match |
|---|:-:|:-:|:-:|
| Model + odds (50/50) | 56.0% | 13.5% | 1.79 |
| Odds only | 57.4% | 14.2% | 1.86 |
| Naive (2-1 to the favourite) | 55.3% | 12.1% | 1.74 |

With so few matches, ±0.1 points per match is noise.

## Status

🚧 In progress. Progress is in [`docs/PROGRESS.md`](docs/PROGRESS.md) and decisions in [`docs/DECISIONS.md`](docs/DECISIONS.md).

- [x] Phase 1: LaLiga
- [x] Phase 2: Champions League and Copa del Rey (Champions League with extra time and penalties as Kicktipp scores them; Copa at 90')
- [x] Phase 3: lineups + Telegram alerts
- [x] Phase 4: knockouts fine-tuned (live check pending: Copa in January, Champions League in February)
- [x] Phase 5: prediction log and comparison (calibrating the adjustment buttons with the log is pending)
- [x] Phase 6: bar pool
- [x] Phase 7: quality
- [x] Phase X: match preview (key players by stats pending)

Details in [`docs/PHASES.md`](docs/PHASES.md).

## Stack

Python · pandas · SciPy · GitHub Actions · GitHub Pages · Telegram Bot API

---

<div align="center"><sub>Personal project. Not betting advice.</sub></div>
