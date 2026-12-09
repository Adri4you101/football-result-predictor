# Hoja de ruta por fases

Fuente única de lo que queda por hacer. Cada fase se retoma diciendo su nombre ("fase 3", "porra del bar"…).
Al empezar una fase: escribir su plan en `docs/superpowers/plans/` y moverla a "En curso" en `docs/PROGRESO.md`.

| Fase | Qué | Estado | Cuándo |
|---|---|---|---|
| 1 | LaLiga: modelo, recomendación Kicktipp, web, despliegue diario | ✅ Hecha (2026-12-07) | — |
| 2 | Champions y Copa con prórroga y penaltis | ✅ Hecha (2026-12-07) | — |
| 3 | Alineaciones (previstas y confirmadas) + avisos a Telegram | ✅ Hecha (2026-12-08): alineaciones + avisos a Telegram | — |
| 4 | Eliminatorias y Champions a punto | ✅ Hecha (2026-12-08), salvo calibrar el peso con cuotas y la prueba en directo | **Antes de los octavos de Copa (enero) y de las eliminatorias de Champions (febrero)** |
| 5 | Registro de tus pronósticos y comparación automática | Pendiente | — |
| 6 | Porra del bar (Madrid + Barça exactos + 1X2 del Cacereño) | ✅ Hecha (2026-12-08); el modelo del Cacereño aún no supera a «siempre local» | — |
| 7 | Calidad: seguridad (Trivy) y deuda técnica | ✅ Hecha (2026-12-08), salvo 3 mejoras opcionales | — |
| X | Previa del partido estilo Flashscore | **Versión 1 hecha (LaLiga, 2026-12-08)**; falta Champions/Copa y jugadores/bajas (con BSD) | — |

---

## Fase 3 — Alineaciones + Telegram
Fuente elegida: **BSD / Bzzoiro** (detalles en `docs/FUENTES.md`), con ESPN de respaldo.
- [x] Adrián: registrarse en sports.bzzoiro.com (gratis, sin tarjeta); `BZZOIRO_API_KEY` en `.env` y en los secretos de Actions.
- [x] Probar con la clave: `/api/v2/events/`, `/events/{id}/lineups/` (`lineup_status`: predicted/confirmed), `/events/{id}/odds/`, `/events/{id}/prediction/`; rondas de Copa cubiertas; tabla de nombres BSD ↔ canónicos.
- [x] "Once habitual" por equipo (titular ≥60% de sus últimos 10 partidos, solo partidos anteriores) y titulares ausentes en ataque/defensa, con el once **previsto** o **confirmado** de BSD; bajas con motivo; todo en la web (LaLiga y Champions).
- [x] Medido el efecto de las bajas sobre los goles (103 partidos de 2026/27, `experimentos/alineaciones/estimar.py`): ×1,03 por baja en ataque y ×1,02 en defensa, **sin efecto distinguible de cero** → no se ajusta λ a mano; las alineaciones entran por las **cuotas de BSD**, más frescas que las de co.uk.
- [ ] Repetir la medición a final de temporada (~2× partidos) y, si hay efecto, ajustar λ por ausencias (ponderando por importancia del jugador).
- [ ] (Revisión fase 3) Evaluar el rendimiento con cuotas de BSD frente a co.uk usando `fuente_cuotas` (el peso 0,5 se eligió con las de co.uk).
- [x] (Revisión fase 3) El once **confirmado** llega con la comprobación cada 10' en la hora previa al partido.
- [ ] (Revisión fase 3) Tests de la integración de cuotas BSD en `_predecir_laliga`/`_predecir_espn` y JS de `bloqueAlineacion`; traducir motivos de baja en inglés; cerrar el cliente httpx.
- [x] Bot de Telegram (@BotFather: token + chat id) con aviso cuando sale el once y cambia el marcador recomendado.
- [x] ~~Cron externo~~: basta el `schedule` de Actions cada 10' con una comprobación previa sin dependencias (el retraso típico de 5–15' de GitHub deja margen: los onces salen ~1 h antes).
- [x] El cron de Actions falló el primer día (1 de ~70 ejecuciones, la diaria 12 h tarde): disparo externo con cron-job.org + `workflow_dispatch` (`modo=avisos|completo`), ver `docs/AVISOS.md`.
- [ ] Adrián: crear el token fine-grained (Actions: read/write, solo este repo) y las dos tareas en cron-job.org.
- [ ] Medir las predicciones propias de BSD como otro modelo "en prueba".

## Fase 4 — Eliminatorias y Champions a punto (fecha límite: enero)
- [x] Espejo JS de `matriz_final` para que los botones de ajuste funcionen en eliminatorias con prórroga.
- [x] Champions fase de liga: P(empate) sobreestimada (20% previsto, 14% real). Multiplicar la diagonal ×0,8 mejora la log-loss fuera de muestra (solo cambia los % mostrados).
- [ ] Calibrar el peso modelo/cuotas de Champions y Copa con las cuotas que se van guardando.
- [x] Ligas extranjeras de co.uk (E0, D1, I1, F1…) en el modelo conjunto para valorar mejor a los rivales europeos (tabla de nombres co.uk ↔ ESPN).
- [ ] Goles en la fase de liga de Champions (`docs/investigacion/GOLES_CHAMPIONS.md`): el total se queda ~3–6% corto y hay más partidos de 4+ goles de lo previsto, pero ninguna corrección mejora los puntos. Repetir a final de 2026/27; si ×1,025–1,05 se mantiene, aplicarlo al nivel de Champions.
- [ ] Comprobar en directo los octavos de Copa (enero) y la primera eliminatoria de Champions (febrero): ida, vuelta, prórroga y penaltis en la web.

## Fase 5 — Registro de pronósticos y comparación
- [ ] Apuntar en la web lo que pones en Kicktipp (los datos personales quedan fuera del repo público).
- [ ] Comparación automática tú vs modelo vs "en prueba" por jornada y competición (hoy se hace a mano con `data/privado/mis_pronosticos.csv`).
- [ ] Calibrar los factores de los botones de ajuste con el registro.
- [ ] **Final de temporada:** decidir si "cuotas 1X2 + más/menos 2,5" sustituye a producción (seguimiento diario en `docs/EVALUACION.md`) y repetir `experimentos/empates/correcciones.py` con 2026/27 completa (sesgo 0-0 arriba / 1-1 abajo).

## Fase 6 — Porra del bar
Fuente: **TheSportsDB** para la Primera RFEF grupo 1 (detalles en `docs/FUENTES.md`).
- [x] Bajar la temporada jornada a jornada con `eventsround` respetando ~30 req/min; caché en `data/raw/rfef/`; comprobar temporadas anteriores y la zona horaria de `strTime`.
- [x] Modelo para el 1X2 del Cacereño: Dixon-Coles solo con la Primera RFEF grupo 1 (sin cuotas).
- [x] Pestaña "Bar": exactos del Madrid y del Barça del fin de semana (sábado y domingo) + 1X2 del Cacereño; los tres a la vez, así que se elige el más probable de cada uno.

- [ ] (Revisión fase 6) Avisar si el nombre «Cacereño» deja de aparecer en la temporada (TheSportsDB podría renombrarlo).
- [ ] (Revisión fase 6) Cachear el ajuste de LaLiga y el backtest de la RFEF (hoy se repiten en `predecir` y `backtest`).
- [ ] (Revisión fase 6) Segunda referencia del plan para la RFEF («el resultado más frecuente hasta la fecha»).
- [ ] Mejorar el 1X2 del Cacereño (hoy 41,3% frente a 43,3% de «siempre local», temporada 2026/27): más histórico (la 2025-26 viene incompleta), ventaja local propia de la liga, o simplemente recomendar «1» salvo favorito claro.

## Fase 7 — Calidad
- [x] **Trivy** en CI, fijado por SHA a v0.35.0 (la única versión no afectada por el ataque de marzo de 2026): dependencias congeladas con `pip freeze`, secretos y configuración.
- [x] Sacar `.DS_Store` y `*.egg-info/` del repo y añadirlos a `.gitignore`.
- [x] Lista de la web: fecha además del día (la ventana de 10 días puede repetir "sáb 21:00").
- [x] `predicciones.yml`: `git pull --rebase` antes del push del bot; desplegar también en push a `main` con cambios en `site/`; no publicar `site/test/`.
- [x] Descargar cada día solo la temporada actual + fixtures; `descargar()` con escritura atómica.
- [x] Descartar cuotas ≤ 1,0 en `cuotas_proximas` (paridad con JS).
- [x] Aceptar `ABNORMAL_TERMINATION_IN_LNSRCH` si el gradiente es pequeño.
- [x] Cerrar el `httpx.Client`; error claro si una fila de fixtures no tiene hora; "Le saca X pts" con valor sin redondear.
- [x] ESPN: guardar `_dias_sin_partidos.txt` aunque la descarga se corte.
- [ ] ESPN: descarga en paralelo para el primer histórico (solo afecta a la primera descarga; poco valor).
- [ ] (Revisión fase 7) Comprobación de gradiente proyectada cuando rho toca su límite (±0,25); hoy rho ronda −0,05 y no pasa.
- [ ] (Revisión fase 7) Validar también que un CSV descargado no venga cortado (comparar nº de filas con la copia anterior).
- [ ] (Revisión fase 7) Web: limpiar la vista al cambiar de pestaña mientras carga (hoy, un instante con datos de la pestaña anterior).
- [x] Web: comprobar el hash tras `await cargar` (cambio rápido de pestaña).
- [x] Ajustar el modelo conjunto una sola vez para Champions y Copa.
- [ ] (Revisión fase 4) Fuerza por liga, no solo nivel de goles: hoy Celtic u Olympiacos salen cerca de la élite porque el nivel de cada liga sube o baja los goles de ambos equipos por igual; probar un desplazamiento de fuerza por liga.
- [x] (Revisión fase 4) Cambio de temporada: al añadir "2728" a `TEMPORADAS_EUROPA`, refrescar también la anterior unos días para no perder las últimas jornadas.
- [x] (Revisión fase 4) Reforzar `test_filtro_de_copa_no_quita_ligas_extranjeras` (equipo solo de Copa junto a equipos de liga extranjera) y `test_ajustar_empates` (no repetir la fórmula de la implementación).
- [ ] (Revisión fase 4) Vigilar el tamaño del repo por los CSV europeos que se actualizan cada día.

## Fase X — Previa del partido estilo Flashscore
Idea: en el detalle de cada partido, una previa escrita como las de Flashscore, **generada por nosotros a partir de datos** (sin copiar textos de Flashscore/Opta ni hacer scraping). Ejemplo de referencia: la previa Sevilla–Málaga que pasó Adrián (estructura, no contenido).
- [x] **Titular**: situación de cada equipo (posición, racha, objetivo).
- [x] **Forma actual**: últimos resultados, rachas (sin ganar, sin perder, en casa/fuera), comparativa con temporadas anteriores, partidos de Copa entre semana.
- [x] **Historial (H2H)**: últimos enfrentamientos, rachas en ese campo.
- [x] **Estadísticas y rachas destacadas** en LaLiga con los CSV de co.uk (goles por parte, tiros a puerta, córners, más de 2,5, ambos marcan).
- [ ] Previa también para Champions y Copa (necesita estadísticas por partido: BSD).
- [ ] (Revisión fase X) Desempate de la clasificación por enfrentamiento directo cuando se hayan jugado ida y vuelta (hoy: puntos, diferencia, goles).
- [ ] (Revisión fase X) Dar más variedad a los datos destacados (hoy predominan tiros a puerta y córners) y redactar mejor rachas que parecen contradictorias ("4 sin ganar" y "5 sin perder fuera").
- [ ] (Revisión fase X) Ordinal femenino ("la Real Sociedad es 6.ª") y test de JS de `bloquePrevia` (escape, sin H2H, sin datos).
- [ ] **Jugadores clave y bajas** (BSD: estadísticas de jugadores y disponibilidad).
- [x] **Probabilidad de victoria** con nuestro 1X2 y la recomendación Kicktipp.
- [x] Generación del texto con plantillas que eligen los datos más llamativos (sin coste; nada de LLM de pago).
