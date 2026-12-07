# Comparativa de modelos de goles (LaLiga, 90')

Generado el 2026-12-07 con `experimentos/modelos/comparar.py` (salida completa en
`experimentos/modelos/resultados/salida.txt` y `resultados.json`).

## Resumen ejecutivo

- **Ningún modelo supera de forma significativa a la mezcla actual** (Dixon-Coles + cuotas 1X2 al 50%)
  en puntos Kicktipp por partido. Con 141 partidos de prueba los intervalos al 95% miden ±0,3 pts/partido,
  y ni juntando 901 partidos hay una diferencia que no pueda ser ruido.
- El único candidato que merece seguimiento es **«mercado 1X2 + más/menos 2,5»**: un Dixon-Coles cuyas
  λ local, λ visitante y ρ se ajustan para reproducir exactamente P(1), P(2) y P(más de 2,5 goles) de las
  cuotas medias. No usa ningún modelo de equipos. En 2026/27 hizo **2,04 pts/partido frente a 1,79**
  (+0,26, IC [+0,01; +0,53]), pero en 2025/26 fue peor (−0,05) y en 2024/25 casi igual (+0,04).
  Sobre las tres temporadas: **+0,03 [−0,06; +0,12]**. Es decir: igual de bueno o algo mejor, sin prueba.
- Lo que sí es significativo: **las probabilidades 1X2 del mercado solas están mejor calibradas que la
  mezcla** (log-loss −0,009 [−0,014; −0,004] en las tres temporadas; RPS 0,192 frente a 0,195). Mezclar
  el Dixon-Coles al 50% empeora el 1X2 que se muestra en la web, aunque no cambie los puntos.
- Poisson bivariante y binomial negativa **no aportan nada**: los datos los reducen a un Poisson
  independiente (covarianza λ3 ≈ 0,06 y dispersión α en el mínimo, 0,0001). SARIMAX es claramente peor.
  La línea base de tasa media es, con diferencia, la peor.
- **Recomendación:** no cambiar producción por ahora. Como propuesta barata (sin fuentes nuevas: las
  cuotas `Avg>2.5`/`Avg<2.5` ya vienen en `fixtures.csv`), registrar en paralelo el pronóstico
  «mercado 1X2 + más/menos 2,5» durante el resto de la temporada y decidir con más partidos (ver al final).

Modelos de machine learning (Ridge, Random Forest, XGBoost), deep learning (LSTM, CNN 1D) y el Poisson
bayesiano por MCMC se descartaron por decisión de Adrián (coste de entrenamiento); no se han medido.

## Método

- **Datos:** `data/raw/SP1_*.csv` (co.uk, LaLiga 2023/24–2026/27, 1.281 partidos, todos con cuotas
  medias 1X2 y más/menos 2,5 previas al partido). No hizo falta descargar temporadas antiguas.
- **Validación temporal (walk-forward):** cada semana, todos los modelos se ajustan solo con partidos
  anteriores al lunes de esa semana y predicen los partidos de esa semana. Nunca k-fold aleatorio.
  Un test comprueba que cambiar resultados posteriores al corte no altera ninguna predicción.
- **Selección de hiperparámetros en 2025/26** (380 partidos): ξ (decaimiento temporal) de cada familia
  por log-loss 1X2 entre {0,001; 0,0019; 0,003} — ganó 0,0019 en las tres — y el peso del modelo frente
  al mercado por puntos/partido en {0; 0,1; …; 1}, igual que en producción.
- **Medición fuera de muestra en 2026/27** (141 partidos jugados). Como control, 2024/25 (380 partidos,
  entrenando con 2023/24 y lo jugado de 2024/25), que tampoco se usó para elegir nada.
- **Pronóstico:** marcador de máximos puntos esperados (victoria 2/3/6, empate 3/6), con el mismo
  desempate que `frp.kicktipp.mejor_pronostico` (versión vectorizada; un test comprueba que coinciden).
- **Métricas:** puntos/partido (principal), acierto 1X2, exactos, log-loss 1X2, RPS. Intervalos al 95% por
  bootstrap de partidos (5.000 remuestras), del valor y de la **diferencia pareada con producción**
  (más fino: los dos modelos se miden sobre los mismos partidos).

### Modelos

| Modelo | Qué es | Ajuste semanal (mediana) |
|---|---|---|
| Línea base | Poisson independiente con los goles medios de local y visitante (ponderados en el tiempo) | <1 ms |
| Dixon-Coles | El de producción (`frp/modelo/dixon_coles.py`), ξ=0,0019, ridge 2 | 6 ms |
| Poisson bivariante | Karlis-Ntzoufras: ataque/defensa por equipo + covarianza común λ3; ridge 2 | 20 ms |
| Binomial negativa | GLM log con ataque/defensa por equipo y dispersión α común (NB2); ridge 2 | 7 ms |
| SARIMAX | Por equipo, ARX(1) sobre goles a favor y en contra (exógena: en casa), últimos 76 partidos | 0,2 s |
| Mercado 1X2 | Probabilidades sin margen repartidas con la forma de otra matriz (`mezclar` con peso 0) | – |
| Mercado 1X2 + goles | Dixon-Coles que reproduce P(1), P(2) y P(más de 2,5) del mercado | 1,5 ms/partido |
| Ensemble | Media de las matrices DC + bivariante + binomial negativa | suma de las tres |

Cada modelo se probó solo, mezclado con el 1X2 del mercado (como producción) y en pool lineal con la
matriz «mercado 1X2 + goles». Todo se ajusta en milisegundos: el coste no decide nada.

## Resultados fuera de muestra: 2026/27 (141 partidos)

Ordenado por puntos/partido. «Dif.» es la diferencia pareada con producción.

| Estrategia | Puntos/partido [IC 95%] | Dif. con producción [IC 95%] | 1X2 | Exactos | Log-loss | RPS |
|---|---|---|---|---|---|---|
| Mercado 1X2 + goles (más/menos 2,5) solo | **2,04** [1,70; 2,41] | **+0,26** [+0,01; +0,53] | 60,3% | 17,0% | 0,932 | 0,188 |
| Poisson bivariante + mercado 1X2 y goles (peso 0,2) | 1,91 [1,58; 2,26] | +0,12 [−0,09; +0,34] | 58,9% | 14,2% | 0,936 | 0,189 |
| Ensemble DC+BP+BN + mercado 1X2 y goles (peso 0,2) | 1,91 [1,58; 2,26] | +0,12 [−0,09; +0,34] | 58,9% | 14,2% | 0,936 | 0,189 |
| SARIMAX + mercado 1X2 (peso 0,2) | 1,89 [1,58; 2,23] | +0,11 [−0,14; +0,36] | 59,6% | 12,8% | 0,943 | 0,191 |
| Mercado 1X2 solo (forma Poisson de tasa media) | 1,89 [1,57; 2,22] | +0,11 [−0,21; +0,44] | 58,9% | 12,8% | 0,932 | 0,188 |
| Binomial negativa + mercado 1X2 y goles (peso 0,2) | 1,89 [1,56; 2,24] | +0,10 [−0,11; +0,32] | 58,2% | 14,2% | 0,936 | 0,189 |
| Mercado 1X2 solo (forma Dixon-Coles = peso 0 actual) | 1,86 [1,53; 2,20] | +0,07 [−0,11; +0,26] | 57,4% | 14,2% | 0,932 | 0,188 |
| Binomial negativa + mercado 1X2 (peso 0,1) | 1,82 [1,50; 2,14] | +0,03 [−0,13; +0,19] | 57,4% | 12,8% | 0,934 | 0,188 |
| **PRODUCCIÓN: Dixon-Coles + mercado 1X2 (peso 0,5)** | **1,79** [1,47; 2,11] | – | 56,0% | 13,5% | 0,944 | 0,191 |
| Poisson bivariante + mercado 1X2 (peso 0,1) | 1,75 [1,45; 2,08] | −0,04 [−0,23; +0,14] | 56,7% | 11,3% | 0,933 | 0,188 |
| Ensemble DC+BP+BN + mercado 1X2 (peso 0,5) | 1,75 [1,42; 2,07] | −0,04 [−0,11; +0,00] | 55,3% | 12,8% | 0,943 | 0,191 |
| Dixon-Coles + mercado 1X2 y goles (peso 0,8) | 1,70 [1,38; 2,04] | −0,09 [−0,21; +0,02] | 53,9% | 12,8% | 0,954 | 0,193 |
| Ensemble DC+BP+BN solo | 1,67 [1,36; 1,99] | −0,12 [−0,29; +0,03] | 55,3% | 10,6% | 0,961 | 0,195 |
| Dixon-Coles solo | 1,66 [1,35; 1,99] | −0,13 [−0,30; +0,01] | 53,9% | 11,3% | 0,962 | 0,195 |
| Poisson bivariante solo | 1,65 [1,35; 1,96] | −0,14 [−0,32; +0,01] | 55,3% | 9,9% | 0,960 | 0,195 |
| Binomial negativa solo | 1,65 [1,34; 1,96] | −0,14 [−0,31; +0,00] | 54,6% | 10,6% | 0,961 | 0,195 |
| SARIMAX solo | 1,55 [1,25; 1,87] | −0,24 [−0,53; +0,05] | 51,8% | 9,2% | 1,024 | 0,214 |
| Línea base: Poisson de tasa media | 1,29 [1,00; 1,61] | −0,50 [−0,79; −0,19] | 41,1% | 8,5% | 1,086 | 0,236 |

(SARIMAX + mercado 1X2 y goles eligió peso 0 en 2025/26, así que es idéntico al mercado solo.)

**Cuidado con la primera fila.** Es la mejor de 19 estrategias sobre 141 partidos: el ganador de muchas
comparaciones con muestras pequeñas casi siempre está inflado. Su intervalo de la diferencia apenas
excluye el 0 y en 2025/26 quedó por debajo de producción.

## Contraste: otras temporadas

| Estrategia | 2025/26 (selección, 380) | 2024/25 (control, 380) | 2024/25 + 2026/27 (521) | Las tres (901) |
|---|---|---|---|---|
| **Producción (DC + mercado 1X2, 0,5)** | 1,84 | 1,78 | 1,78 | 1,81 |
| Mercado 1X2 + goles solo | 1,79 (−0,05) | 1,82 (+0,04) | 1,88 (+0,10 [−0,03; +0,23]) | 1,84 (+0,03 [−0,06; +0,12]) |
| Bivariante + mercado 1X2 y goles (0,2) | 1,83 (−0,01) | 1,81 (+0,03) | 1,84 (+0,05 [−0,05; +0,16]) | 1,84 (+0,03 [−0,04; +0,10]) |
| Mercado 1X2 solo (forma DC) | 1,81 (−0,03) | 1,82 (+0,04) | 1,83 (+0,05 [−0,07; +0,16]) | 1,82 (+0,01 [−0,07; +0,10]) |
| Dixon-Coles solo | 1,78 (−0,06) | 1,68 (−0,10) | 1,67 (−0,11 [−0,21; −0,01]) | 1,72 (−0,09 [−0,16; −0,02]) |
| Binomial negativa solo | 1,77 | 1,65 | 1,65 (−0,14) | 1,70 (−0,11 [−0,19; −0,04]) |
| Poisson bivariante solo | 1,74 | 1,62 | 1,63 (−0,15) | 1,68 (−0,13 [−0,22; −0,05]) |
| SARIMAX solo | 1,76 | 1,71 | 1,67 (−0,12) | 1,71 (−0,10 [−0,22; +0,01]) |
| Línea base | 1,59 | 1,57 | 1,50 (−0,29) | 1,54 (−0,27 [−0,41; −0,14]) |

2025/26 favorece a producción por construcción (su peso 0,5 se eligió con esos partidos). Aun así,
juntando las tres temporadas ninguna alternativa queda significativamente por encima.

Log-loss 1X2 en las tres temporadas: mercado 0,954; mezcla de producción 0,963; Dixon-Coles solo 0,977;
SARIMAX 1,009; línea base 1,064. La diferencia mercado − producción (−0,009 [−0,014; −0,004]) es la
única mejora significativa de todo el estudio, y es de calibración, no de puntos.

### ¿De dónde salen los puntos?

Marcadores pronosticados (2026/27): producción pone 1-0 42%, 2-1 18%, 1-2 15%, 0-1 12%, 2-0 8%,
**1-1 solo 1%**; «mercado + goles» pone 1-0 33%, 2-1 17%, 1-2 15%, **1-1 10%**, 2-0 9%. En las tres
temporadas la mezcla casi nunca pronostica empate (1–7%), y el mercado de goles, al detectar partidos
cerrados (menos de 2,5 goles probables y 1X2 igualado), pone 1-1 en un 10–16%. En 2026/27 además se
marcan más goles (2,94 por partido frente a 2,62–2,70 antes) y las cuotas de goles se adaptan antes que
un modelo que pondera dos temporadas de historia.

## Qué no merece la pena y por qué

- **Poisson bivariante:** la covarianza estimada es ~0,06 goles; sus matrices son casi idénticas a las de
  un Poisson independiente. Mismo log-loss que Dixon-Coles (0,977) y tres veces más lento. La corrección
  ρ de Dixon-Coles ya cubre lo poco que hay de dependencia en marcadores bajos.
- **Binomial negativa:** α se va al límite inferior en todos los ajustes: una vez se modela a los rivales,
  los goles de LaLiga no tienen sobredispersión. Es un Poisson con otro nombre.
- **SARIMAX:** las series por equipo son cortas (≤ 76 partidos), muy ruidosas, y el modelo no sabe contra
  quién juega cada equipo (solo casa/fuera). Log-loss mucho peor (1,009). Mezclado con el mercado elige
  peso 0 o 0,2 y no aporta.
- **Ensemble DC + bivariante + binomial negativa:** promedia tres modelos casi iguales, así que no
  diversifica nada; queda igual o peor que Dixon-Coles.
- **Línea base de tasa media:** ignora a los equipos; sirve solo de suelo (−0,27 pts/partido).
- **Afinar ξ por puntos:** con ξ entre 0,001 y 0,003 el log-loss apenas cambia (0,9804–0,9814) pero los
  puntos en 2025/26 varían 0,08 (1,71–1,78): los puntos/partido de una temporada son demasiado ruidosos
  para elegir hiperparámetros finos. Es la misma razón por la que el peso 0,5 de producción tampoco es
  fiable (en 2025/26 todos los pesos de 0 a 0,8 quedan a ±0,03).

## Coste / beneficio

| Opción | Coste | Beneficio medido |
|---|---|---|
| Dejarlo como está | 0 | Referencia |
| Mercado 1X2 + más/menos 2,5 (sin Dixon-Coles en LaLiga) | Leer `Avg>2.5`/`Avg<2.5` de `fixtures.csv` y ~30 líneas (ajuste de 3 parámetros por partido, ~1,5 ms). El Dixon-Coles sigue haciendo falta para Champions/Copa y como respaldo sin cuotas. | +0,03 pts/partido en 901 partidos (no significativo); 1X2 mejor calibrado (significativo) |
| Bivariante o binomial negativa | Código nuevo, más lento | Ninguno |
| SARIMAX | Dependencia nueva (statsmodels), 0,2 s por semana | Negativo |

## Propuesta (no aplicada a producción)

No hay un ganador claro, así que **no se cambia `frp/`**. Si Adrián quiere actuar, la opción de menos
riesgo es:

1. Guardar también las cuotas de más/menos 2,5 (`Avg>2.5`, `Avg<2.5`) que ya trae `fixtures.csv`.
2. Calcular en paralelo, sin mostrarlo como recomendación, el pronóstico «mercado 1X2 + goles»
   (`experimentos/modelos/mercado.py::matriz_goles`) y anotarlo junto al de producción.
3. Revisar al final de la temporada 2026/27 (≈380 partidos): si la diferencia pareada sigue positiva y
   su intervalo excluye el 0, pasar LaLiga a «mercado 1X2 + goles» (o a un pool 0,2 modelo / 0,8 mercado
   de goles, que fue igual de bueno y conserva algo de modelo). Mientras tanto, si se quiere un 1X2 mejor
   calibrado en la web, mostrar el del mercado no cuesta nada.

## Reproducir

```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]' -r experimentos/modelos/requirements.txt
PYTHONPATH=. .venv/bin/python experimentos/modelos/comparar.py --rehacer   # ~30 s en un portátil
PYTHONPATH=. .venv/bin/python -m pytest experimentos/modelos/tests
```

Entorno: Python 3.14, statsmodels 0.15 (solo para SARIMAX). No se instaló nada más que haga falta.
