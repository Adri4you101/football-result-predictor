# Progreso

## Estado actual
**Fase:** fase 1 (LaLiga) en producción desde 2026-12-07: https://adri4you101.github.io/football-result-predictor/ (workflow `predicciones` diario 06:17 UTC, con token de football-data.org).

## Hecho
- 2026-12-07 — Comparativa de modelos (rama de experimentos, `experimentos/modelos/`, informe en `docs/investigacion/MODELOS.md`): walk-forward semanal 2024/25–2026/27 con línea base, Dixon-Coles, mercado (1X2 y 1X2 + más/menos 2,5), Poisson bivariante, binomial negativa, SARIMAX y ensemble. Nada supera significativamente a la mezcla actual (las tres temporadas: mejor alternativa +0,03 pts/partido, IC [−0,06; +0,12]); el 1X2 del mercado solo sí está mejor calibrado. Bivariante y binomial negativa degeneran en Poisson; SARIMAX peor. ML/DL/bayesiano descartados por Adrián. Sin cambios en `frp/`.
- 2026-12-07 — Investigación de empates (`docs/investigacion/EMPATES.md`, scripts en `experimentos/empates/`): P(X) bien calibrada en media en LaLiga (25,5% previsto, 25,0% real en 901 partidos); recomendar pocos empates es aritmética de Kicktipp. 0-0 sobreestimado y 1-1 infraestimado (z ≈ ±3), pero ninguna de 9 correcciones mejora los puntos fuera de muestra más allá del ruido. Modelo sin cambios; propuesto indicador «riesgo de empate» en la web.
- 2026-12-07 — Definición del proyecto con Adrián, bocetos móviles aprobados (lista de jornada + detalle de partido, en verde), documento de diseño escrito y revisado. Repo creado.
- 2026-12-07 — Fase 2 (rama `fase-2-champions-copa`): Champions y Copa desde ESPN, modelo conjunto, prórroga y penaltis como Kicktipp (goles de la tanda suman). Backtest tras penaltis: Champions 468 partidos, 59,8% 1X2, 1,61 pts/partido (fijo 2-1: 1,41); Copa desde octavos 34 partidos, 2,26 pts/partido (muestra pequeña). Tras la revisión: ESPN aislado (no tumba LaLiga), ida correcta por ronda y fecha, marcador a 90' de las prórrogas reconstruido con los minutos de los goles, modestos de Copa con prior de categoría inferior y sin sus partidos entre ellos.
- 2026-12-07 — Revisión final: el backtest usaba cuotas de cierre de Pinnacle (no disponibles en producción) y elegía y medía el peso sobre los mismos partidos. Corregido: cuotas `Avg`; peso elegido en 2025/26 (0,5) y medido fuera de muestra en 2026/27: 56,0% 1X2, 13,5% exactos, 1,79 pts/partido (solo cuotas 1,86; ingenuo 1,74).
- 2026-12-07 — Tarea 10: workflows `tests`, `seguridad` (gitleaks) y `predicciones` (diario 06:17 UTC + manual → GitHub Pages).
- 2026-12-07 — Tarea 9: web móvil en `site/` (lista + detalle + chips de ajuste), sin compilación, con CSP estricto. Probada a 390×844.
- 2026-12-07 — Tarea 8: `python -m frp predecir` genera `site/data/laliga.json` (escritura atómica). Sin token usa `fixtures.csv` como calendario de respaldo (solo la semana en curso); con token, football-data.org (10 días).
- 2026-12-07 — Tarea 7: backtest temporal sobre 521 partidos (desde jul-2025). Mezcla 50/50 modelo-mercado: 53,7% 1X2, 14,8% exactos, 1,80 pts/partido (ingenuo 1,70; Adrián ≈1,8 estimado). Ver `docs/EVALUACION.md`.
- 2026-12-07 — Tarea 6: probabilidades implícitas de las cuotas (sin margen) y mezcla con el modelo conservando la forma de los marcadores.
- 2026-12-07 — Tarea 5: modelo Dixon-Coles propio (gradiente analítico, ~10 ms por ajuste). Con datos reales: ventaja local 0,25, rho −0,04, Barça el mejor ataque.
- 2026-12-07 — Tarea 4: próximos partidos de football-data.org (descarta aplazados) y cuotas de `fixtures.csv`.
- 2026-12-07 — Tarea 3: carga del histórico co.uk (1.281 partidos de LaLiga 2023/24–2026/27, todos con cuotas) y normalización de nombres de equipos.
- 2026-12-07 — Tarea 2: puntuación Kicktipp y mejor pronóstico por puntos esperados (desempate: más probable, menos goles).
- 2026-12-07 — Tarea 1: esqueleto Python (`frp`), lectura segura de claves, gitleaks (pre-commit + CI), sonda de fuentes. co.uk comprobado; el resto espera claves.

- 2026-12-07 — Mejoras de las investigaciones: la web enseña el 1X2 de las cuotas (mejor calibrado), un indicador de riesgo de empate en LaLiga (bajo <23% / medio / alto ≥28%, con lo que cuesta poner 1-1) y el pronóstico del modelo en prueba «cuotas 1X2 + más/menos 2,5»; su seguimiento frente a producción se actualiza cada día en `docs/EVALUACION.md`.

- 2026-12-08 — Fase 4, tarea 1: empates de la fase de liga de Champions ×0,8, luego ×0,6 tras la tarea 3 (backtest Champions: log-loss 0,927 → 0,919, 1X2 59,8% → 60,0%, puntos igual 1,61).
- 2026-12-08 — Fase 4, tarea 2: espejo JS de la matriz tras prórroga y penaltis (paridad exacta con Python); los botones de ajuste ya funcionan en eliminatorias; el JSON lleva `eliminatoria.prorroga`.
- 2026-12-08 — Fase 4, tarea 3: 10 ligas extranjeras de co.uk (E0, D1, I1, F1, N1, P1, B1, T1, SC0, G1; 2023/24-2026/27) en el modelo conjunto, con tabla de nombres ESPN ↔ co.uk a mano. Backtest de Champions tras penaltis (468 partidos): 1X2 60,0% → 61,5%, exactos 6,6% → 7,7%, puntos 1,61 → 1,68, log-loss 0,920 → 0,890. Copa: log-loss 0,662 → 0,654 (34 partidos, puntos dentro del ruido).
- 2026-12-08 — Fase 4 revisada y en `main`: test que impide que un club de Champions quede partido en dos identidades (lista de clubes de ligas no incluidas), descargas europeas validadas y aisladas por liga, factor de empates de la fase de liga de Champions reelegido ×0,6. Pendiente de la fase 4: calibrar el peso modelo/cuotas de Champions y Copa cuando haya cuotas guardadas, y la prueba en directo en enero/febrero.
- 2026-12-08 — Fase 7 (calidad): Trivy en CI (vulnerabilidades, secretos y configuración; cada push y los lunes), fuera `.DS_Store`/`egg-info`, descargas validadas y atómicas que solo refrescan la temporada actual y la anterior, cuotas ≤ 1 descartadas, filas de fixtures sin hora saltadas, parada anormal del optimizador aceptada si el gradiente es pequeño, índice de días vacíos de ESPN guardado aunque se corte la descarga, modelo conjunto ajustado una vez, web con fecha en la lista y sin carrera al cambiar de pestaña, workflow con `pull --rebase`, despliegue al cambiar la web y sin publicar los tests.
- 2026-12-08 — Fase 6 (porra del bar): Primera RFEF grupo 1 desde TheSportsDB (471 partidos, 2025-26 incompleta en el plan gratis), modelo propio para el 1X2 del Cacereño, pestaña «Bar» con el exacto más probable del Madrid y del Barça (sábado/domingo) y la probabilidad de acertar los tres. Honesto: el 1X2 del modelo de la RFEF acierta el 41,3% frente al 43,3% de «siempre gana el local» (150 partidos de 2026/27), y la web lo dice. Revisión: jornadas vacías se vuelven a pedir cada semana (cambio de temporada), avisos honestos («ya jugado», «sin partido pendiente»), un fallo de la RFEF no tumba Madrid y Barça.
- 2026-12-08 — Fase X, versión 1: previa estilo Flashscore en el detalle de cada partido de LaLiga (titular con posiciones y favorito, forma y rachas de cada equipo, historial de enfrentamientos, datos destacados elegidos por rareza frente a la media de la liga, probabilidades), generada con plantillas y los CSV de co.uk.

## Resumen de la noche del 7 al 8 de diciembre
Hechas e integradas en `main`, cada una con tests, revisión independiente y arreglos: **fase 4** (eliminatorias a punto),
**fase 7** (calidad), **fase 6** (porra del bar) y **fase X v1** (previa de LaLiga). Pendientes que dependen de Adrián:
**fase 3** (clave de BSD + bot de Telegram) y **fase 5** (dónde guardar sus pronósticos). Los menores de las revisiones
están en `docs/FASES.md`.

- 2026-12-08 — Fase 3 (alineaciones, sin Telegram): BSD integrado para LaLiga y Champions (y Copa cuando haya partidos). Emparejado de partidos por hora y nombre (18/18 en la Champions de esta semana). En la web: once previsto/confirmado, titulares habituales que faltan y bajas con motivo. Las cuotas de BSD (más frescas, recogen bajas y alineaciones) sustituyen a las de co.uk/ESPN en la mezcla. Medido: las bajas no mueven los goles de forma distinguible respecto al modelo con los datos actuales, así que no hay ajuste manual automático.
- 2026-12-08 — Fase 3, avisos a Telegram: `predicciones` comprueba cada 10' (09:00–20:59 UTC) si algún partido de LaLiga/Champions/Copa empieza en menos de 1 h sin avisar (`python -m frp.avisos`, sin instalar nada: segundos). Si lo hay, `python -m frp avisar` recalcula, publica la web y, cuando el once es **confirmado**, manda un mensaje (marcador recomendado, si cambia respecto al anterior, 1X2 y titulares habituales que faltan) y lo apunta en `data/avisos.json` para no volver a consultarlo. Sin cron externo ni token de GitHub.

- 2026-12-08 — Investigación de goles en la fase de liga de Champions (`docs/investigacion/GOLES_CHAMPIONS.md`): el modelo prevé 3,33 goles por partido y salen 3,43; los partidos de 4+ goles y las goleadas están infraestimados (41% → 47% y 23% → 28%). Ningún ajuste (subir goles, separar favorito y débil, sumar un gol al recomendado) mejora los puntos fuera de muestra. Modelo sin cambios; se repite a final de temporada.

- 2026-12-09 — Los avisos no llegaron el 8-dic porque GitHub apenas lanzó las ejecuciones programadas. `predicciones` acepta `workflow_dispatch` con `modo=avisos|completo` para dispararlo desde cron-job.org (`docs/AVISOS.md`).

## Siguiente
- Hoja de ruta por fases en `docs/FASES.md` (2026-12-07): 3 alineaciones + Telegram (aparcada), 4 eliminatorias a punto (antes de enero), 5 registro de pronósticos, 6 porra del bar, 7 calidad, X previa estilo Flashscore.
1. Web: indicador «riesgo de empate» (bajo < 23%, medio 23–28%, alto ≥ 28% con la P(X) de la mezcla) y puntos esperados del mejor empate. Ver `docs/investigacion/EMPATES.md`.
2. Arreglos menores pendientes: ver `docs/PENDIENTE.md`.
2. Ejecutar `scripts/comprobar_fuentes.py` con claves (API-Football, football-data.org, The Odds API) y anotar en `docs/FUENTES.md`.
3. Plan de la fase 2: Champions (con prórroga y penaltis en eliminatorias) y Copa del Rey (octavos en enero).
4. Decidir (Adrián) si se registra en paralelo el pronóstico «mercado 1X2 + más/menos 2,5» para revisarlo a final de temporada (propuesta en `docs/investigacion/MODELOS.md`).

## Bloqueos / pendiente de Adrián
- Para ejecutar la sonda con claves: copiar `.env.example` a `.env` y rellenar; luego `.venv/bin/python scripts/comprobar_fuentes.py`.
- (Hecho) Repo en GitHub: https://github.com/Adri4you101/football-result-predictor
- (Hecho) Bot de Telegram creado; `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` en `.env`. Falta comprobar que también están como secretos de Actions.
- (Hecho) Pages, secreto `FOOTBALL_DATA_ORG_TOKEN`, Secret Protection + Push protection y CodeQL activados en GitHub.
- Comprobar con una eliminatoria pasada si su Kicktipp suma los goles de la tanda de penaltis al marcador.

## Línea base de Adrián (Kicktipp, a 2026-12-07)
1X2 60% · exacto 11,7% · diferencia 12,9% · 2º de la liga. Detalle en el diseño, §1.
