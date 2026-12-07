# Pendiente para más adelante

- [ ] Añadir **Trivy** en CI: escaneo de vulnerabilidades de dependencias (`trivy fs .`) y de secretos/configuración del repo.

## Menores de la revisión final de la fase 1
- [ ] Sacar `.DS_Store` y `*.egg-info/` del repo y añadirlos a `.gitignore`.
- [ ] Lista: mostrar fecha además del día (la ventana de 10 días puede repetir "sáb 21:00").
- [ ] `predicciones.yml`: `git pull --rebase` antes del push del bot; desplegar también en push a `main` con cambios en `site/`; no publicar `site/test/`.
- [ ] Descargar solo la temporada actual + fixtures cada día; `descargar()` con escritura atómica.
- [ ] Descartar cuotas ≤ 1,0 en `cuotas_proximas` (paridad con JS).
- [ ] Aceptar `ABNORMAL_TERMINATION_IN_LNSRCH` si el gradiente es pequeño.
- [ ] Cerrar el `httpx.Client`; error claro si una fila de fixtures no tiene hora; "Le saca X pts" con valor sin redondear.

## De la fase 2
- [ ] Espejo JS de `matriz_final` para permitir ajustes en eliminatorias.
- [ ] Calibrar el peso modelo/cuotas de Champions y Copa cuando haya cuotas guardadas suficientes.
- [ ] Ligas extranjeras de co.uk (E0, D1, I1, F1…) en el modelo conjunto para valorar mejor a los rivales europeos (requiere tabla de nombres co.uk ↔ ESPN).
- [ ] Descarga ESPN más rápida (peticiones en paralelo) para el primer histórico.
- [ ] (Revisión fase 2) Guardar `_dias_sin_partidos.txt` aunque la descarga se corte a medias.
- [ ] (Revisión fase 2) Web: comprobar el hash tras `await cargar` (cambio rápido de pestaña).
- [ ] (Revisión fase 2) Ajustar el modelo conjunto una sola vez para Champions y Copa.

## De la investigación de empates
- [ ] Champions fase de liga: P(X) sobreestimada (20% previsto, 14% real). Multiplicar la diagonal ×0,8 mejora la log-loss fuera de muestra sin cambiar pronósticos (solo los % mostrados).
- [ ] Repetir `experimentos/empates/correcciones.py` con 2026/27 completa: el sesgo 0-0 arriba / 1-1 abajo (z ≈ ±3) podría empezar a pagar con dos temporadas de selección.

## Fase 3 (alineaciones + Telegram) — decidido dejarlo para después (2026-12-07)
- [ ] Fuente de alineaciones: **BSD / Bzzoiro** (ver `docs/FUENTES.md`): once **previsto** para los pronósticos de principio de semana y once **confirmado** (~75' antes) para el aviso. ESPN como respaldo. Pasos de Adrián: registrarse en sports.bzzoiro.com (gratis, sin tarjeta), poner `BZZOIRO_API_KEY` en `.env` y en los secretos de Actions.
- [ ] Probar con la clave: endpoints `/api/v2/events/`, `/events/{id}/lineups/` (`lineup_status`: predicted/confirmed), `/events/{id}/odds/`, `/events/{id}/prediction/`; rondas de Copa cubiertas; tabla de nombres de equipos BSD ↔ canónicos.
- [ ] "Once habitual" por equipo y ajuste de λ por titulares ausentes.
- [ ] Bot de Telegram (@BotFather: token + chat id) y cron externo (cron-job.org) que lance `workflow_dispatch` cada 10' en la hora previa a cada partido (token de GitHub de permisos mínimos, fuera del repo).
- [ ] Medir las predicciones propias de BSD como otro candidato "en prueba", igual que "cuotas 1X2 + más/menos 2,5".

## Porra del bar (Cacereño) — fuente encontrada (2026-12-07)
- [ ] Primera RFEF grupo 1 desde **TheSportsDB** (ver `docs/FUENTES.md`): bajar la temporada jornada a jornada con `eventsround` respetando ~30 req/min, caché en `data/raw/rfef/`; comprobar si hay temporadas anteriores (2025-2026 jornada 1 vino vacía) y en qué zona horaria va `strTime`.
- [ ] Modelo para el 1X2 del Cacereño: Dixon-Coles solo con la Primera RFEF grupo 1 (sin cuotas: solo modelo).
- [ ] Pestaña "Bar": exactos de los partidos del Madrid y del Barça del fin de semana (sábado y domingo) + 1X2 del Cacereño; los tres deben acertarse a la vez (elegir el más probable de cada uno).
