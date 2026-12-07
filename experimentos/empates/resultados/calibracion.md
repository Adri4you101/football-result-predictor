# LaLiga (901 partidos, 901 con cuotas)

## P(empate) media prevista frente a frecuencia real

| Temporada | n | Modelo | Mercado | Mezcla 0,5 | Real | Real 0-0 | Real 1-1 | Real 2-2 |
|---|---|---|---|---|---|---|---|---|
| 2024/25 | 380 | 25,9% | 26,0% | 25,9% | 25,5% | 5,5% | 15,0% | 4,2% |
| 2025/26 | 380 | 25,0% | 26,0% | 25,5% | 24,5% | 3,9% | 15,3% | 4,2% |
| 2026/27 | 141 | 24,2% | 24,2% | 24,2% | 24,8% | 9,2% | 12,8% | 2,1% |
| Total | 901 | 25,3% | 25,7% | 25,5% | 25,0% | 5,4% | 14,8% | 3,9% |

## Empates concretos (2024/25–2026/27)

| Temporada | 0-0 previsto | 0-0 real | 1-1 previsto | 1-1 real | 2-2 previsto | 2-2 real |
|---|---|---|---|---|---|---|
| 2024/25 | 9,2% | 5,5% | 11,7% | 15,0% | 4,2% | 4,2% |
| 2025/26 | 8,5% | 3,9% | 11,6% | 15,3% | 4,5% | 4,2% |
| 2026/27 | 7,1% | 9,2% | 11,0% | 12,8% | 4,8% | 2,1% |
| Total | 8,6% | 5,4% | 11,5% | 14,8% | 4,4% | 3,9% |

0-0: previsto 8,6%, real 5,4%, z = -3.3

1-1: previsto 11,5%, real 14,8%, z = +3.0

(Previsto = mezcla 0,5; el modelo solo da casi lo mismo.) Frecuencia real en 2023/24 (sin predicción, es el primer año de entrenamiento): 0-0 8,2%, 1-1 13,4%.

## Calibración por tramos (2024/25–2026/27)

**Modelo solo**

| Tramo P(X) | n | P(X) media | Empates reales | Error típico |
|---|---|---|---|---|
| 0,0%–20,0% | 133 | 16,3% | 6,0% | ±2,1% |
| 20,0%–23,0% | 127 | 21,6% | 18,1% | ±3,4% |
| 23,0%–26,0% | 222 | 24,7% | 29,7% | ±3,1% |
| 26,0%–29,0% | 201 | 27,4% | 31,3% | ±3,3% |
| 29,0%–32,0% | 152 | 30,4% | 30,9% | ±3,7% |
| 32,0%–100,0% | 66 | 33,9% | 27,3% | ±5,5% |

Media prevista 25,3%, real 25,0%; pendiente de calibración 1.42 (1 = bien; >1 = las diferencias reales entre partidos son mayores de lo que el modelo prevé; <1 = las exagera). Desv. típica de P(X): 0.052.

**Mercado solo**

| Tramo P(X) | n | P(X) media | Empates reales | Error típico |
|---|---|---|---|---|
| 0,0%–20,0% | 141 | 15,5% | 6,4% | ±2,1% |
| 20,0%–23,0% | 74 | 21,5% | 20,3% | ±4,7% |
| 23,0%–26,0% | 147 | 24,6% | 20,4% | ±3,3% |
| 26,0%–29,0% | 263 | 27,7% | 30,4% | ±2,8% |
| 29,0%–32,0% | 229 | 30,4% | 32,8% | ±3,1% |
| 32,0%–100,0% | 47 | 33,1% | 34,0% | ±6,9% |

Media prevista 25,7%, real 25,0%; pendiente de calibración 1.68 (1 = bien; >1 = las diferencias reales entre partidos son mayores de lo que el modelo prevé; <1 = las exagera). Desv. típica de P(X): 0.054.

**Mezcla 0,5**

| Tramo P(X) | n | P(X) media | Empates reales | Error típico |
|---|---|---|---|---|
| 0,0%–20,0% | 130 | 15,9% | 6,2% | ±2,1% |
| 20,0%–23,0% | 95 | 21,6% | 16,8% | ±3,8% |
| 23,0%–26,0% | 184 | 24,6% | 25,5% | ±3,2% |
| 26,0%–29,0% | 259 | 27,5% | 32,0% | ±2,9% |
| 29,0%–32,0% | 182 | 30,4% | 30,8% | ±3,4% |
| 32,0%–100,0% | 51 | 33,2% | 29,4% | ±6,4% |

Media prevista 25,5%, real 25,0%; pendiente de calibración 1.67 (1 = bien; >1 = las diferencias reales entre partidos son mayores de lo que el modelo prevé; <1 = las exagera). Desv. típica de P(X): 0.051.

## Riesgo de empate en tres niveles (propuesta para la web)

| Nivel (P(X) mezcla) | Temporada | n | % partidos | P(X) media | Empates reales |
|---|---|---|---|---|---|
| bajo (0,0%–23,0%) | 2024/25 | 90 | 23,7% | 18,2% | 14,4% |
| bajo (0,0%–23,0%) | 2025/26 | 90 | 23,7% | 18,6% | 10,0% |
| bajo (0,0%–23,0%) | 2026/27 | 45 | 31,9% | 18,0% | 4,4% |
| bajo (0,0%–23,0%) | Total | 225 | 25,0% | 18,3% | 10,7% |
| medio (23,0%–28,0%) | 2024/25 | 132 | 34,7% | 25,5% | 26,5% |
| medio (23,0%–28,0%) | 2025/26 | 168 | 44,2% | 26,0% | 27,4% |
| medio (23,0%–28,0%) | 2026/27 | 71 | 50,4% | 26,0% | 29,6% |
| medio (23,0%–28,0%) | Total | 371 | 41,2% | 25,8% | 27,5% |
| alto (28,0%–100,0%) | 2024/25 | 158 | 41,6% | 30,7% | 31,0% |
| alto (28,0%–100,0%) | 2025/26 | 122 | 32,1% | 30,1% | 31,1% |
| alto (28,0%–100,0%) | 2026/27 | 25 | 17,7% | 30,1% | 48,0% |
| alto (28,0%–100,0%) | Total | 305 | 33,9% | 30,4% | 32,5% |

## Rho de Dixon-Coles (ajuste semanal, modelo solo LaLiga)

| Temporada | rho medio | mín | máx |
|---|---|---|---|
| 2024/25 | -0,044 | -0,125 | 0,042 |
| 2025/26 | -0,004 | -0,041 | 0,029 |
| 2026/27 | -0,016 | -0,045 | 0,013 |
P(X) media con rho del ajuste 25,3%; con rho = 0 24,8%.

# Champions, fase de liga/grupos: 378 partidos (modelo conjunto, sin cuotas históricas)

| Temporada | n | P(X) modelo | Real |
|---|---|---|---|
| 2024/25 | 144 | 21,6% | 12,5% |
| 2025/26 | 144 | 19,9% | 17,4% |
| 2026/27 | 90 | 18,8% | 12,2% |
| Total | 378 | 20,3% | 14,3% |

**Champions, fase de liga/grupos: tramos (modelo)**

| Tramo P(X) | n | P(X) media | Empates reales | Error típico |
|---|---|---|---|---|
| 0,0%–20,0% | 143 | 14,9% | 9,8% | ±2,5% |
| 20,0%–23,0% | 111 | 21,5% | 13,5% | ±3,2% |
| 23,0%–26,0% | 92 | 24,3% | 19,6% | ±4,1% |
| 26,0%–29,0% | 20 | 27,2% | 35,0% | ±10,7% |
| 29,0%–32,0% | 10 | 30,5% | 0,0% | ±0,0% |
| 32,0%–100,0% | 2 | 35,8% | 0,0% | ±0,0% |

Media prevista 20,3%, real 14,3%; pendiente de calibración 0.49 (1 = bien; >1 = las diferencias reales entre partidos son mayores de lo que el modelo prevé; <1 = las exagera). Desv. típica de P(X): 0.054.

# Champions, eliminatorias (a 90'): 90 partidos (modelo conjunto, sin cuotas históricas)

| Temporada | n | P(X) modelo | Real |
|---|---|---|---|
| 2024/25 | 45 | 22,0% | 20,0% |
| 2025/26 | 45 | 20,3% | 20,0% |
| Total | 90 | 21,2% | 20,0% |

# Copa desde octavos (a 90'): 34 partidos (modelo conjunto, sin cuotas históricas)

| Temporada | n | P(X) modelo | Real |
|---|---|---|---|
| 2024/25 | 17 | 20,5% | 17,6% |
| 2025/26 | 17 | 20,7% | 17,6% |
| Total | 34 | 20,6% | 17,6% |

Rho del modelo conjunto por temporada: 2024/25 0.001, 2025/26 0.043, 2026/27 0.011
