# Evaluación del modelo (LaLiga)

Generado el 2026-12-07 con `python -m frp backtest`. Validación temporal: cada semana el modelo se ajusta solo con partidos anteriores. Periodo: desde 2025-07-01, 521 partidos. Pronóstico = marcador de máximos puntos esperados (victoria 2/3/6, empate 3/6).

| Estrategia | Acierto 1X2 | Exactos | Puntos/partido | Log-loss 1X2 |
|---|---|---|---|---|
| Modelo solo (peso 1) | 52,8% | 14,0% | 1,75 | 0,975 |
| Mercado solo (peso 0) | 53,4% | 14,4% | 1,79 | 0,957 |
| **Mezcla elegida (peso modelo 0,5)** | 53,7% | 14,8% | 1,80 | 0,963 |
| Ingenuo: 2-1 al favorito, 1-1 si no hay cuotas | 54,3% | 11,5% | 1,70 | 0,957 |
| Adrián en Kicktipp (esta temporada, LaLiga + Champions) | 60,0% | 11,7% | ≈1,8 (estimado) | – |

La fila de Adrián no se calcula sobre los mismos partidos: sale de sus estadísticas de Kicktipp, e incluye Champions. Sus puntos por partido se estiman con sus porcentajes: 6×11,7% + 3×12,9% + ~2,05×35,4% ≈ 1,8. Sirve de referencia, no como comparación exacta. Las diferencias entre pesos son pequeñas (ruido de ~500 partidos).

## Todos los pesos probados

| Peso modelo | Acierto 1X2 | Exactos | Puntos/partido | Log-loss 1X2 |
|---|---|---|---|---|
| 0,0 | 53,4% | 14,4% | 1,79 | 0,957 |
| 0,1 | 53,4% | 14,2% | 1,78 | 0,958 |
| 0,2 | 53,6% | 14,4% | 1,79 | 0,959 |
| 0,3 | 53,6% | 14,4% | 1,79 | 0,960 |
| 0,4 | 53,2% | 14,4% | 1,78 | 0,961 |
| 0,5 | 53,7% | 14,8% | 1,80 | 0,963 |
| 0,6 | 53,6% | 15,0% | 1,80 | 0,965 |
| 0,7 | 53,7% | 14,8% | 1,80 | 0,967 |
| 0,8 | 53,6% | 14,6% | 1,79 | 0,970 |
| 0,9 | 53,2% | 14,2% | 1,77 | 0,972 |
| 1,0 | 52,8% | 14,0% | 1,75 | 0,975 |
