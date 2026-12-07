# Decisiones

Formato: fecha — decisión — motivo. Las más nuevas abajo.

- 2026-12-07 — Prioridad: porra Kicktipp; la del bar queda aplazada. — Le lleva más tiempo; la del bar cambia de partidos según la jornada.
- 2026-12-07 — Python para datos y modelo. — Librerías específicas (penaltyblog, SciPy); en Rust y Go no existen.
- 2026-12-07 — Modelo de goles tipo Poisson / Dixon-Coles con ponderación temporal; Champions calibrada aparte. — Capta perfiles por equipo (p. ej. el Barça encaja pero marca 3+).
- 2026-12-07 — Recomendar el marcador de máximos puntos esperados, no el más probable. — Reglas: victoria 2/3/6, empate 3/6.
- 2026-12-07 — Métrica de éxito: puntos por jornada frente a su media; se descartan los objetivos 40% 1X2 / 20% exacto. — Ya acierta el 60% en 1X2; un 20% de exactos es irreal.
- 2026-12-07 — Solo fuentes gratuitas; sin scraping de Flashscore, Forebet, BeSoccer ni Transfermarkt. — Coste 0 € y robustez.
- 2026-12-07 — Plan B de alineaciones: JSON no oficiales de ESPN o Sofascore si API-Football gratis no cubre la temporada. — Elegido por Adrián.
- 2026-12-07 — Las cuotas previas al partido se usan como entrada del modelo; nada de apuestas ni value bets. — Petición de Adrián.
- 2026-12-07 — GitHub Actions + GitHub Pages; cron externo gratuito por webhook cada 10 min en la hora previa a cada partido; avisos a Telegram. — Gratis, usable desde el móvil, el cron de GitHub se retrasa.
- 2026-12-07 — Web pública. — Sus amigos no son técnicos y Kicktipp oculta los pronósticos hasta el cierre.
- 2026-12-07 — Ajustes manuales como algo secundario. — Las alineaciones automáticas cubren casi todo.
- 2026-12-07 — Memoria del proyecto en ficheros .md (CLAUDE.md, PROGRESO, DECISIONES, FUENTES). — Retomar sin repetir contexto.
- 2026-12-07 — Dixon-Coles propio en vez de penaltyblog, con término `media` y penalización L2 `ridge=2.0` (prior ~ sd 0,7 en escala log). — Control total para la prórroga y los penaltis más adelante; el ridge del plan (0,05) apenas regularizaba.
- 2026-12-07 — Calendario de respaldo con `fixtures.csv` de co.uk cuando no hay token de football-data.org (horas del Reino Unido convertidas a UTC; id estable por CRC32). — Que la web funcione ya, sin esperar claves.
- 2026-12-07 — Factores provisionales de los chips sobre λ: falta su goleador ×0,85 (propio); falta defensa clave ×1,10 (rival); rotación ×0,92 propio y ×1,05 rival; sin nada en juego ×0,95 propio y ×1,05 rival. — Calibrar en la fase 4 con el registro.
- 2026-12-07 — Web estática sin framework (HTML + módulos ES), con los cálculos duplicados en `site/calculo.js` y un test de paridad con Python. — Sin paso de compilación; los chips recalculan en el móvil.
- 2026-12-07 — Champions y Copa desde ESPN (JSON no oficial, sin clave). — Única fuente gratuita con las dos competiciones, ronda, ida/vuelta, prórroga, penaltis y cuotas.
- 2026-12-07 — Kicktipp suma los goles de la tanda (ayuda de Kicktipp: 2-2 y 6-5 en penaltis = 8:7). En eliminatorias la matriz se mezcla con las cuotas a 90' y después se aplica prórroga (Poisson λ/3) y tanda (tabla fija de marcadores, ganador 50/50). — Las cuotas son de 1X2 a 90'.
- 2026-12-07 — Modelo conjunto LaLiga + Champions + Copa con nivel de goles por competición, sin ventaja local en campo neutral y equipos de Copa sin historial como categoría inferior (ataque −0,4, defensa +0,4). LaLiga sigue usando su modelo propio (el medido). — Los equipos españoles enlazan las competiciones.
- 2026-12-07 — Champions y Copa heredan el peso modelo/cuotas de LaLiga. — ESPN no guarda cuotas pasadas; se calibrará cuando tengamos histórico propio.
- 2026-12-07 — Copa: solo desde octavos (lo que entra en Kicktipp).
- 2026-12-07 — Sin ajustes manuales en partidos con posible prórroga. — Falta el espejo JS de la matriz tras penaltis. *(Superado el 2026-12-08: espejo JS hecho en la fase 4.)*
- 2026-12-07 — Partidos con prórroga: el marcador a 90' se reconstruye con los minutos de los goles de ESPN (validado: la suma coincide con el marcador en 30 partidos; las propias puertas se apuntan al beneficiado). — Sin ellos, la Copa casi no tenía empates a 90'.
- 2026-12-07 — Copa: los equipos que no son de Primera/Champions tienen la penalización L2 centrada en el prior de categoría inferior, y los partidos entre dos de ellos no entran en el ajuste. — Sus goleadas en rondas previas los ponían por encima de equipos de Primera.
- 2026-12-07 — La ida de una vuelta se busca en la misma ronda y como mucho 60 días antes. — Los cruces se repiten entre temporadas.
- 2026-12-07 — En el workflow, si falla una fuente se publica igualmente lo generado y el run se marca en rojo al final.
- 2026-12-07 — No corregir los empates del modelo ni la regla de máximos puntos esperados. — P(X) calibrada en media; 9 correcciones (inflar diagonal, k00/k11, rho fijo, Poisson bivariante, P(X) de cuotas, recalibración, umbrales) sin mejora fuera de muestra distinguible del ruido (mejor: +0,06 [−0,11, +0,22] pts/partido en 521 partidos). Ver `docs/investigacion/EMPATES.md`.
- 2026-12-07 — El modelo no cambia tras las investigaciones (ninguna alternativa ni corrección de empates mejora fuera de ruido). — `docs/investigacion/MODELOS.md` y `EMPATES.md`.
- 2026-12-07 — La web enseña el 1X2 de las cuotas cuando las hay (sin prórroga) y el de la mezcla queda en `prob_modelo`; el marcador recomendado sigue saliendo de la mezcla. — Mejor log-loss del mercado en 901 partidos.
- 2026-12-07 — Indicador de riesgo de empate solo en LaLiga (en Champions los empates salen sobrestimados y los niveles no valen).
- 2026-12-07 — «Cuotas 1X2 + más/menos 2,5» queda en prueba: se muestra en la web y se mide cada día en el backtest; se decide a final de temporada (~380 partidos).
- 2026-12-08 — Champions y Copa se ajustan con 10 ligas extranjeras de co.uk además de LaLiga, Champions y Copa (nivel de goles propio por liga). El prior de categoría inferior y el filtro de partidos entre modestos se aplican solo a los equipos que únicamente aparecen en la Copa. — Mejora clara de la log-loss de Champions (0,920 → 0,890).
- 2026-12-08 — En la fase de liga de Champions, P(empate) a 90' ×0,6 (primero ×0,8; reelegido con validación temporal tras añadir las ligas europeas). — Sobreestimación medida en EMPATES.md.
- 2026-12-08 — Trivy fijado por SHA (`57a97c7…`, v0.35.0, comprobado con `git ls-remote`): las etiquetas de `trivy-action` fueron reescritas con código malicioso en marzo de 2026 (GHSA-69fq-xp46-6x23). Regla: las acciones de terceros con permisos sensibles, siempre por SHA.
- 2026-12-08 — Un push de la web solo redespliega; los datos se actualizan en la ejecución diaria o manual.
- 2026-12-08 — Porra del bar: cada pronóstico es el más probable de su partido (no el de más puntos esperados), porque hay que acertar los tres. Madrid y Barça salen de la mezcla de LaLiga; el Cacereño, de un Dixon-Coles solo con la Primera RFEF grupo 1. La web enseña el acierto real del modelo de la RFEF frente a «siempre local». — Honestidad: hoy no lo supera.
