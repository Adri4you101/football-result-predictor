# Investigación: empates

Fecha: 2026-12-07. Scripts reproducibles en `experimentos/empates/` (salidas completas en `experimentos/empates/resultados/`).
Todas las cifras salen de validación temporal semanal (cada semana el modelo se ajusta solo con partidos anteriores).

## Resumen ejecutivo

- **El modelo no infraestima los empates en conjunto**: en LaLiga 2024/25–2026/27 (901 partidos) prevé de media un 25,5% de empates (mezcla 0,5) y salen un 25,0%. Que casi nunca recomiende empate es **aritmética de Kicktipp, no un fallo**: con 2,6–2,9 goles esperados por partido, el 1-0/2-1 al favorito (2 puntos por el signo + 1 extra por la diferencia + exacto) rinde más que el 1-1 salvo en partidos muy igualados *y* de pocos goles (λ total ≲ 2,4).
- Hay dos sesgos reales pero pequeños: **el 0-0 se sobreestima (8,6% previsto frente a 5,4% real) y el 1-1 se infraestima (11,5% frente a 14,8%)**, y el modelo separa poco los partidos (en los muy desiguales prevé 16% de empates y salen 6%; en los igualados prevé ~27% y salen ~31%).
- **Ninguna de las 9 correcciones probadas mejora los puntos de forma fiable fuera de muestra.** Las que suben en 2026/27 (hasta +0,24 pts/partido) bajan en 2024/25; juntando las dos temporadas no usadas para elegir (521 partidos) la mejor queda en +0,06 [−0,11, +0,22], dentro del ruido.
- **Recomendación: no cambiar el modelo ni la regla de recomendación** (no se ha tocado `frp/`). Sí añadir a la web un indicador de **«riesgo de empate»** (bajo / medio / alto con P(X) de la mezcla; salen 11% / 28% / 33% de empates) junto a los puntos esperados del mejor empate, para que Adrián decida en los partidos igualados.
- Para Adrián: sus empates en LaLiga funcionan (15 empates, 2,20 pts por empate frente a 1,74 de media; los pone en partidos con P(X) media del 29%). En Champions la fase de liga tiene pocos empates (12%) y el modelo los sobreestima: allí conviene ponerlos aún menos.

## 1. Calibración de P(empate)

### LaLiga, por temporada (`calibracion.py`)

| Temporada | n | Modelo | Mercado | Mezcla 0,5 | Real | Real 0-0 | Real 1-1 | Real 2-2 |
|---|---|---|---|---|---|---|---|---|
| 2024/25 | 380 | 25,9% | 26,0% | 25,9% | 25,5% | 5,5% | 15,0% | 4,2% |
| 2025/26 | 380 | 25,0% | 26,0% | 25,5% | 24,5% | 3,9% | 15,3% | 4,2% |
| 2026/27 | 141 | 24,2% | 24,2% | 24,2% | 24,8% | 9,2% | 12,8% | 2,1% |
| Total | 901 | 25,3% | 25,7% | 25,5% | 25,0% | 5,4% | 14,8% | 3,9% |

La media está bien en los tres casos (modelo solo, mercado solo y mezcla). El dato del 25% de empates en 2026/27 es normal: coincide con lo previsto (24,2%).

### Empates concretos (mezcla 0,5)

| Temporada | 0-0 previsto | 0-0 real | 1-1 previsto | 1-1 real | 2-2 previsto | 2-2 real |
|---|---|---|---|---|---|---|
| 2024/25 | 9,2% | 5,5% | 11,7% | 15,0% | 4,2% | 4,2% |
| 2025/26 | 8,5% | 3,9% | 11,6% | 15,3% | 4,5% | 4,2% |
| 2026/27 | 7,1% | 9,2% | 11,0% | 12,8% | 4,8% | 2,1% |
| Total | 8,6% | 5,4% | 11,5% | 14,8% | 4,4% | 3,9% |

0-0: z = −3,3; 1-1: z = +3,0. El 1-1 sale más de lo previsto en las tres temporadas (y en 2023/24, 13,4%). El 0-0, en cambio, varía mucho de un año a otro (8,2% en 2023/24, 3,9% en 2025/26, 9,2% en 2026/27): la corrección del 0-0 que se aprende en un año no sirve al siguiente.

### Por tramos de P(X) (2024/25–2026/27, 901 partidos)

| Tramo P(X) | Modelo: n / previsto / real | Mercado: n / previsto / real | Mezcla: n / previsto / real |
|---|---|---|---|
| < 20% | 133 / 16,3% / 6,0% | 141 / 15,5% / 6,4% | 130 / 15,9% / 6,2% |
| 20–23% | 127 / 21,6% / 18,1% | 74 / 21,5% / 20,3% | 95 / 21,6% / 16,8% |
| 23–26% | 222 / 24,7% / 29,7% | 147 / 24,6% / 20,4% | 184 / 24,6% / 25,5% |
| 26–29% | 201 / 27,4% / 31,3% | 263 / 27,7% / 30,4% | 259 / 27,5% / 32,0% |
| 29–32% | 152 / 30,4% / 30,9% | 229 / 30,4% / 32,8% | 182 / 30,4% / 30,8% |
| ≥ 32% | 66 / 33,9% / 27,3% | 47 / 33,1% / 34,0% | 51 / 33,2% / 29,4% |

(Error típico de cada celda: ±2–7 puntos porcentuales.) Pendiente de calibración (regresión de empate real sobre P(X)): modelo 1,42, mercado 1,68, mezcla 1,67. Mayor que 1 = las diferencias reales entre partidos son mayores que las previstas: en los desiguales hay muchos menos empates de lo previsto, en los igualados algo más (~31% frente a ~27–28%). Por encima del 26% la frecuencia real se aplana en torno al 31%: la P(X) distingue bien «desigual» de «igualado», pero no distingue entre partidos igualados.

### Rho de Dixon-Coles

| Temporada | rho medio | mín | máx |
|---|---|---|---|
| 2024/25 | −0,044 | −0,125 | 0,042 |
| 2025/26 | −0,004 | −0,041 | 0,029 |
| 2026/27 | −0,016 | −0,045 | 0,013 |

Rho nunca toca el límite (±0,25) y aporta poco: con rho = 0 la P(X) media pasa de 25,3% a 24,8%. Rho afecta a 0-0 y 1-1 en el mismo sentido, así que no puede corregir el sesgo 0-0 arriba / 1-1 abajo.

**Por qué el modelo pone menos empates esta temporada** (11,8% de recomendaciones de empate en 2024/25, 4,5% en 2025/26, 2,8% en 2026/27): rho más cerca de 0 y más goles (2,94 por partido en 2026/27 frente a 2,6–2,7 antes). Más goles esperados ⇒ menor P(X) y menos 1-1.

## 2. ¿Por qué casi nunca se recomienda empate? (`aritmetica.py`)

Puntos esperados (PE) de un pronóstico de empate X-X: 3·P(empate) + 3·P(X-X exacto). Los de 1-0: 2·P(gana local) + 1·P(gana por 1) + 3·P(1-0). El 1-0 cobra el signo de todas las victorias locales y un punto extra en cada 2-1, 3-2…

Recomendación según λ total y equilibrio (rho = −0,02):

| λ total \ λ local/λ visitante | 1,00 | 1,10 | 1,20 | 1,35 | 1,50 |
|---|---|---|---|---|---|
| 1,8 | 0-0 (X 33%) | 0-0 (X 33%) | 0-0 (X 33%) | 1-0; 0-0 −0,07 | 1-0; 0-0 −0,17 |
| 2,2 | 1-1 (X 30%) | 1-0; 1-1 −0,05 | 1-0; 1-1 −0,13 | 1-0; 1-1 −0,25 | 1-0; 1-1 −0,35 |
| 2,6 | 0-1; 1-1 −0,02 | 1-0; 1-1 −0,11 | 1-0; 1-1 −0,19 | 1-0; 1-1 −0,31 | 1-0; 1-1 −0,42 |
| 3,0 | 1-2; 1-1 −0,11 | 2-1; 1-1 −0,20 | 2-1; 1-1 −0,28 | 2-1; 1-1 −0,40 | 2-1; 1-1 −0,50 |

(«−0,11» = puntos esperados que le faltan al mejor empate.) El empate solo gana con λ total ≲ 2,4 y casi simetría. En un partido simétrico con λ = 1,2 por equipo (P(X) 28%), 1-1 y 1-0 empatan a 1,24 PE; con λ = 1,4 (P(X) 26%) el 1-1 ya pierde (1,14 frente a 1,19). Hace falta P(X) ≳ 28–30% *y* pocos goles.

En partidos reales (LaLiga 2024/25–2026/27, mezcla 0,5): recomienda empate en el 7,3% (1-0 415 veces, 0-1 150, 2-1 104, 1-2 84, 2-0 68, 1-1 37, 0-0 29). Al mejor empate le faltan ≤0,05 PE en el 13,8% de los partidos y ≤0,10 en el 19,4%. Para que el empate fuera la recomendación en la mitad de los partidos habría que multiplicar la diagonal por 1,3 (P(X) media del 31%, frente al 25% real).

En los 124 partidos donde al empate le faltan ≤0,05 PE salen un 33,1% de empates con 30,6% previsto: algo infraestimados (+2,5 puntos, dentro de ±4 de error), coherente con la pendiente > 1. Es el único sitio donde un empate «de más» podría pagar, pero la sección 3 muestra que en la práctica no paga de forma fiable.

**Conclusión:** que se recomiende poco el empate es correcto con estas reglas. Recomendar el empate en el 25% de los partidos porque salen un 25% sería un error: el pronóstico óptimo no reproduce las frecuencias, maximiza puntos.

## 3. Correcciones candidatas (`correcciones.py`)

Protocolo de `cmd_backtest`: el parámetro se elige en 2025/26 (380 partidos) y se mide en 2026/27 (141). Como segunda comprobación, 2024/25 (380) tampoco se usa para elegir. Δ = diferencia de puntos/partido frente a la base (mezcla 0,5) con intervalo bootstrap pareado del 95%. «ll marcador» = log-loss del marcador exacto (regla de puntuación propia: mide si la matriz está mejor calibrada). Las correcciones que cambian probabilidades se eligen con dos criterios: puntos (como el backtest) y ll marcador.

Base: 2025/26 1,842 pts; 2026/27 1,787 pts, 56,0% 1X2, 13,5% exactos, pone empate 2,8%; 2024/25 1,782 pts.

| Variante [criterio] | Parámetro | Pts 25/26 | Pts 26/27 | Δ 26/27 | Δ 24/25 | Δ fuera (521) | 1X2 26/27 | Exactos 26/27 | Pone empate 26/27 | ll marcador fuera |
|---|---|---|---|---|---|---|---|---|---|---|
| Base (mezcla 0,5) | – | 1,842 | 1,787 | – | – | – | 56,0% | 13,5% | 2,8% | 2,8109 |
| Inflar diagonal ×k (diagonal-inflated, D ∝ diagonal) [ambos] | 1,0 | 1,842 | 1,787 | 0 | 0 | 0 | 56,0% | 13,5% | 2,8% | 2,8109 |
| Inflar 0-0 y 1-1 (k00, k11) [puntos] | (0,9; 1,3) | 1,871 | 2,028 | +0,241 [−0,07, +0,58] | −0,013 [−0,20, +0,18] | +0,056 [−0,11, +0,22] | 58,2% | 17,7% | 26,2% | 2,8055 |
| Inflar 0-0 y 1-1 (k00, k11) [ll marcador] | (0,6; 1,3) | 1,845 | 1,950 | +0,163 [−0,06, +0,39] | −0,055 [−0,21, +0,09] | +0,004 [−0,12, +0,13] | 58,9% | 15,6% | 13,5% | 2,8064 |
| Inflar solo 1-1 ×k11 [puntos] | 1,1 | 1,861 | 1,823 | +0,035 [−0,15, +0,23] | −0,074 [−0,20, +0,05] | −0,044 [−0,15, +0,06] | 56,7% | 13,5% | 10,6% | 2,8086 |
| Inflar solo 1-1 ×k11 [ll marcador] | 1,4 | 1,821 | 1,887 | +0,099 [−0,30, +0,52] | −0,050 [−0,28, +0,17] | −0,010 [−0,21, +0,19] | 53,2% | 17,0% | 41,8% | 2,8074 |
| Pasar masa de 0-0 a 1-1 (P(X) igual) [puntos] | 0 | 1,842 | 1,787 | 0 | 0 | 0 | 56,0% | 13,5% | 2,8% | 2,8109 |
| Pasar masa de 0-0 a 1-1 (P(X) igual) [ll marcador] | 0,5 | 1,800 | 1,901 | +0,113 [−0,13, +0,37] | −0,053 [−0,23, +0,12] | −0,008 [−0,15, +0,13] | 57,4% | 14,9% | 16,3% | 2,8108 |
| Rho fijo [puntos] | 0,05 | 1,813 | 1,702 | −0,085 [−0,21, +0,02] | +0,053 [−0,09, +0,20] | +0,015 [−0,09, +0,13] | 54,6% | 12,1% | 0,7% | 2,8098 |
| Rho fijo [ll marcador] | 0,0 | 1,795 | 1,745 | −0,043 [−0,11, +0,00] | −0,018 [−0,12, +0,08] | −0,025 [−0,10, +0,05] | 55,3% | 12,8% | 2,1% | 2,8096 |
| Poisson bivariante λ3 = c·min(λ) [ambos] | 0,05 | 1,816 | 1,681 | −0,106 [−0,21, −0,02] | −0,026 [−0,13, +0,07] | −0,048 [−0,13, +0,03] | 54,6% | 11,3% | 2,8% | 2,8073 |
| P(X) de las cuotas (resto, mezcla 0,5) [puntos] | peso X 0,0 | 1,845 | 1,837 | +0,050 [−0,13, +0,22] | +0,005 [−0,12, +0,13] | +0,017 [−0,08, +0,12] | 58,2% | 12,8% | 10,6% | 2,8063 |
| P(X) con peso propio [ll marcador] | peso X 0,75 | 1,839 | 1,723 | −0,064 [−0,17, +0,00] | −0,039 [−0,12, +0,02] | −0,046 [−0,10, +0,01] | 54,6% | 12,8% | 1,4% | 2,8136 |
| Recalibrar P(X) (logística a, b) [puntos] | (0,2; 1,0) | 1,866 | 1,922 | +0,135 [−0,26, +0,53] | −0,058 [−0,28, +0,16] | −0,006 [−0,20, +0,18] | 57,4% | 14,9% | 36,2% | 2,8150 |
| Recalibrar P(X) (logística a, b) [ll marcador] | (−0,1; 2,0) | 1,800 | 1,709 | −0,078 [−0,30, +0,14] | −0,063 [−0,24, +0,11] | −0,067 [−0,21, +0,08] | 53,9% | 12,1% | 12,1% | 2,8056 |
| Umbral: empate si P(X) ≥ t [puntos] | 0,33 | 1,850 | 1,787 | 0 | −0,029 [−0,09, +0,02] | −0,021 [−0,06, +0,01] | 56,0% | 13,5% | 2,8% | 2,8109 |
| Bonus: empate si le faltan ≤ δ PE [puntos] | 0,08 | 1,845 | 1,801 | +0,014 [−0,16, +0,19] | −0,058 [−0,20, +0,08] | −0,038 [−0,15, +0,08] | 56,7% | 12,8% | 10,6% | 2,8109 |

Lo que se ve:

- **Ninguna Δ fuera de muestra (521 partidos) es distinta de 0**: todos los intervalos cruzan el cero. La única con intervalo entero por debajo de 0 en 2026/27 es el Poisson bivariante (−0,11).
- La selección en 2025/26 por puntos es muy ruidosa: parámetros vecinos cambian 0,05–0,09 pts/partido (p. ej. inflar diagonal: 1,842 / 1,818 / 1,797 / 1,792 / 1,834 con k = 1,0 / 1,05 / 1,10 / 1,15 / 1,20). Lo que sale «mejor» en 2025/26 es en buena parte suerte.
- **Las que brillan en 2026/27 (k00/k11, recalibración, pasar masa al 1-1) pierden en 2024/25.** 2026/27 tiene muchos 0-0 (9,2%) y, con 141 partidos, un par de 1-1 de más mueve 0,1 pts/partido.
- Inflar la diagonal entera empeora la log-loss en todos los casos y en 2025/26 nunca mejora a la base: confirma que P(X) total no está infraestimada.
- Las correcciones de **calibración** sí mejoran un poco la ll marcador fuera de muestra (recalibrar con b = 2: 2,8056 frente a 2,8109; k00 = 0,9/k11 = 1,3: 2,8055; P(X) de las cuotas: 2,8063), pero no se traducen en puntos. Usar la P(X) del mercado mejora la log-loss 1X2 en 2026/27 (0,935 frente a 0,944) y apenas cambia los puntos (+0,017 [−0,08, +0,12] en 521 partidos); con el criterio de log-loss en 2025/26 en cambio se elige casi la del modelo (peso 0,75). Resultado inconsistente: no merece la pena.
- Rho libre/por temporada: rho ya es libre (nunca toca el límite) y se reajusta cada semana. Fijarlo a cualquier valor no gana nada.
- No probado: un modelo zero-inflated/diagonal-inflated de Karlis-Ntzoufras ajustado por máxima verosimilitud dentro de Dixon-Coles (con su propia distribución D en la diagonal). Las variantes «inflar diagonal» (D ∝ diagonal actual) y «k00, k11» (D libre en 0-0 y 1-1) cubren sus dos casos útiles como post-proceso; ninguna da puntos.

## 4. Impacto en los pronósticos de Adrián (`usuario.py`, solo agregados)

229 de sus 238 pronósticos emparejados con la predicción de la web (mezcla 0,5; Champions con el modelo conjunto, tras prórroga y penaltis); los 9 restantes no se emparejan (partido no encontrado o resultado distinto).

**LaLiga (139 partidos, 242 puntos, 1,74/partido).** Empates reales 35 (25%). Adrián pone empate 15 veces (11%), acierta 6 y saca 33 puntos con ellos (2,20 por empate). El modelo pone empate 4 veces. En los partidos donde Adrián pone empate la P(X) media del modelo es 29% (media general 24%): ya elige bien dónde.

| Regla aplicada sobre sus pronósticos | Cambia | Puntos | Δ |
|---|---|---|---|
| Si el modelo recomienda empate, poner su empate | 4 | 248 | +6 |
| Riesgo alto (P(X) ≥ 28%) → mejor empate | 17 | 242 | 0 |
| Riesgo alto y al mejor empate le faltan ≤ 0,08 PE → empate | 5 | 246 | +4 |
| Al mejor empate le faltan ≤ 0,08 PE → empate (bonus) | 13 | 255 | +13 |
| Sus empates con riesgo bajo (< 23%) → marcador del modelo | 0 | 242 | 0 |
| Todos sus empates → marcador del modelo | 15 | 238 | −4 |
| Seguir siempre al modelo | 110 | 244 | +2 |

**Champions (90 partidos, fase de liga, 173 puntos, 1,92/partido).** Empates reales 11 (12%). Adrián pone empate 6 veces (7%), acierta 2 y saca 6 puntos (1,00 por empate). El modelo no pone ninguno y nunca hay riesgo alto.

| Regla | Cambia | Puntos | Δ |
|---|---|---|---|
| Reglas de empate del modelo (todas las anteriores) | 0 | 173 | 0 |
| Sus empates con riesgo bajo (< 23%) → marcador del modelo | 3 | 170 | −3 |
| Todos sus empates → marcador del modelo | 6 | 167 | −6 |
| Seguir siempre al modelo | 72 | 165 | −8 |

Lectura honesta: son muy pocos cambios. La regla del bonus (+13 en LaLiga) cambia 13 pronósticos: gana en 7, pierde en 5; sobre el backtest de 521 partidos esa misma regla da −0,04 pts/partido. No hay base para recomendarla. Sus empates en LaLiga le han ido bien (2,20 por empate, 40% de acierto con ~29% esperado: algo de suerte, pero los elige en los partidos adecuados). En Champions sus empates rinden poco, como era de esperar con un 12% de empates en la fase de liga.

## 5. Champions y Copa a los 90' (`calibracion.py`, `champions.py`)

Modelo conjunto, solo modelo (ESPN no guarda cuotas pasadas).

| Competición | n | P(X) prevista | Empates reales a 90' |
|---|---|---|---|
| Champions, fase de liga 2024/25 | 144 | 21,6% | 12,5% |
| Champions, fase de liga 2025/26 | 144 | 19,9% | 17,4% |
| Champions, fase de liga 2026/27 | 90 | 18,8% | 12,2% |
| **Champions, fase de liga, total** | 378 | 20,3% | 14,3% (z ≈ −2,9) |
| Champions, eliminatorias (a 90') | 90 | 21,2% | 20,0% |
| Copa desde octavos (a 90') | 34 | 20,6% | 17,6% |

En la fase de liga de Champions el modelo **sobreestima** los empates (y se queda corto de goles: 3,27 previstos frente a 3,43 reales). Desinflar la diagonal ×0,8 (elegido en 2025/26) mejora la log-loss 1X2 fuera de muestra (2026/27: 0,829 → 0,818; 2024/25: 0,939 → 0,923) pero **no cambia ni un pronóstico en 2026/27** (el modelo ya no pone empates en Champions: 0–1,4%) y en 2024/25 da +0,014 pts/partido. Mejora solo los % que se enseñan. Eliminatorias y Copa: bien calibradas (muestras pequeñas).

## Recomendación

1. **No cambiar el modelo ni la regla de máximos puntos esperados.** Ninguna corrección de empates da una mejora fuera de muestra distinguible del ruido (la mejor: +0,06 [−0,11, +0,22] pts/partido en 521 partidos, y pierde en 2024/25). No se ha tocado `frp/`.
2. **Indicador «riesgo de empate» en la web** (no cambia la recomendación, ayuda a decidir). Con la P(X) de la mezcla:

   | Nivel | P(X) | % de partidos | Empates reales (2024/25–2026/27) |
   |---|---|---|---|
   | Bajo | < 23% | 25% | 10,7% |
   | Medio | 23–28% | 41% | 27,5% |
   | Alto | ≥ 28% | 34% | 32,5% |

   Y al lado: «El 1-1 daría X pts esperados (−Y frente al recomendado)». Cuando Y ≤ 0,05 (el 14% de los partidos) es prácticamente indiferente poner empate: ahí puede decidir Adrián con su intuición sin perder nada esperado. Ojo con no aplicar los niveles a Champions sin recalibrar: allí la P(X) está inflada.
3. **Opcional, solo cosmético:** en la fase de liga de Champions multiplicar los empates por 0,8 para que los % sean más realistas. No cambia puntos; queda como pendiente.
4. **Volver a mirar** cuando haya una temporada más (2026/27 completa): el sesgo 1-1 arriba / 0-0 abajo es estadísticamente claro (z ≈ ±3), y si se mantiene, una corrección del tipo k00/k11 elegida con dos temporadas podría empezar a pagar. Hoy no hay evidencia.

## Cómo reproducir

```bash
.venv/bin/python experimentos/empates/comun.py          # genera la caché de predicciones (≈2 s)
.venv/bin/python experimentos/empates/calibracion.py    # 1, 5 y niveles de riesgo
.venv/bin/python experimentos/empates/aritmetica.py     # 2
.venv/bin/python experimentos/empates/correcciones.py   # 3
.venv/bin/python experimentos/empates/champions.py      # 5 (Champions fase de liga)
.venv/bin/python experimentos/empates/usuario.py /ruta/a/mis_pronosticos.csv   # 4 (datos privados, no versionados)
```
