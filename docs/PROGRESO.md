# Progreso

## Estado actual
**Fase:** ejecutando el plan `docs/superpowers/plans/2026-12-07-fase-0-1-laliga.md` en la rama `fase-1-laliga`.

## Hecho
- 2026-12-07 — Definición del proyecto con Adrián, bocetos móviles aprobados (lista de jornada + detalle de partido, en verde), documento de diseño escrito y revisado. Repo creado.
- 2026-12-07 — Tarea 9: web móvil en `site/` (lista + detalle + chips de ajuste), sin compilación, con CSP estricto. Probada a 390×844.
- 2026-12-07 — Tarea 8: `python -m frp predecir` genera `site/data/laliga.json` (escritura atómica). Sin token usa `fixtures.csv` como calendario de respaldo (solo la semana en curso); con token, football-data.org (10 días).
- 2026-12-07 — Tarea 7: backtest temporal sobre 521 partidos (desde jul-2025). Mezcla 50/50 modelo-mercado: 53,7% 1X2, 14,8% exactos, 1,80 pts/partido (ingenuo 1,70; Adrián ≈1,8 estimado). Ver `docs/EVALUACION.md`.
- 2026-12-07 — Tarea 6: probabilidades implícitas de las cuotas (sin margen) y mezcla con el modelo conservando la forma de los marcadores.
- 2026-12-07 — Tarea 5: modelo Dixon-Coles propio (gradiente analítico, ~10 ms por ajuste). Con datos reales: ventaja local 0,25, rho −0,04, Barça el mejor ataque.
- 2026-12-07 — Tarea 4: próximos partidos de football-data.org (descarta aplazados) y cuotas de `fixtures.csv`.
- 2026-12-07 — Tarea 3: carga del histórico co.uk (1.281 partidos de LaLiga 2023/24–2026/27, todos con cuotas) y normalización de nombres de equipos.
- 2026-12-07 — Tarea 2: puntuación Kicktipp y mejor pronóstico por puntos esperados (desempate: más probable, menos goles).
- 2026-12-07 — Tarea 1: esqueleto Python (`frp`), lectura segura de claves, gitleaks (pre-commit + CI), sonda de fuentes. co.uk comprobado; el resto espera claves.

## Siguiente
1. Tareas 2-10 del plan.
2. Fase 0: comprobar fuentes con claves gratuitas (API-Football: temporadas, Copa, alineaciones agrupadas; football-data.org; football-data.co.uk; The Odds API). Resultado en `docs/FUENTES.md`.
3. Fase 1: versión usable de LaLiga.

## Bloqueos / pendiente de Adrián
- Para ejecutar la sonda con claves: copiar `.env.example` a `.env` y rellenar; luego `.venv/bin/python scripts/comprobar_fuentes.py`.
- (Hecho) Repo en GitHub: https://github.com/Adri4you101/football-result-predictor
- Claves gratuitas: API-Football, football-data.org, The Odds API, bot de Telegram (fase 3).
- Comprobar con una eliminatoria pasada si su Kicktipp suma los goles de la tanda de penaltis al marcador.

## Línea base de Adrián (Kicktipp, a 2026-12-07)
1X2 60% · exacto 11,7% · diferencia 12,9% · 2º de la liga. Detalle en el diseño, §1.
