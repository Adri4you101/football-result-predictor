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
