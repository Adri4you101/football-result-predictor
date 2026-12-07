# Evaluación del modelo (LaLiga)

Generado el 2026-12-07 con `python -m frp backtest`. Validación temporal: cada semana el modelo se ajusta solo con partidos anteriores. Pronóstico = marcador de máximos puntos esperados (victoria 2/3/6, empate 3/6). Cuotas: media previa al partido (`Avg`), las mismas que hay en producción.

- **Selección del peso** modelo/mercado: temporada 2025/26 (380 partidos) → peso modelo **0,5**.
- **Medición** (fuera de muestra): temporada 2026/27 hasta hoy (141 partidos), sin usarla para elegir nada.

## Medición fuera de muestra (2026/27)

| Estrategia | Acierto 1X2 | Exactos | Puntos/partido | Log-loss 1X2 |
|---|---|---|---|---|
| Modelo solo (peso 1) | 53,9% | 11,3% | 1,66 | 0,962 |
| Mercado solo (peso 0) | 57,4% | 14,2% | 1,86 | 0,932 |
| **Mezcla (peso modelo 0,5)** | 56,0% | 13,5% | 1,79 | 0,944 |
| Ingenuo: 2-1 al favorito, 1-1 si no hay cuotas | 55,3% | 12,1% | 1,74 | 0,932 |
| Adrián en Kicktipp (esta temporada, LaLiga + Champions) | 60,0% | 11,7% | ≈1,8 (estimado) | – |

La fila de Adrián no se calcula sobre los mismos partidos: sale de sus estadísticas de Kicktipp, e incluye Champions. Sus puntos por partido se estiman con sus porcentajes: 6×11,7% + 3×12,9% + ~2,05×35,4% ≈ 1,8. Sirve de referencia, no como comparación exacta. Con ~150 partidos, diferencias de ±0,1 pts/partido son ruido.

## Selección del peso (2025/26, dentro de muestra)

| Peso modelo | Acierto 1X2 | Exactos | Puntos/partido | Log-loss 1X2 |
|---|---|---|---|---|
| 0,0 | 53,4% | 15,0% | 1,81 | 0,964 |
| 0,1 | 53,7% | 15,0% | 1,82 | 0,965 |
| 0,2 | 53,4% | 15,5% | 1,82 | 0,966 |
| 0,3 | 53,2% | 15,5% | 1,82 | 0,967 |
| 0,4 | 53,2% | 15,5% | 1,82 | 0,968 |
| 0,5 | 53,7% | 15,8% | 1,84 | 0,970 |
| 0,6 | 53,2% | 15,5% | 1,82 | 0,971 |
| 0,7 | 53,2% | 15,3% | 1,81 | 0,973 |
| 0,8 | 53,2% | 15,3% | 1,81 | 0,976 |
| 0,9 | 52,9% | 15,3% | 1,80 | 0,978 |
| 1,0 | 52,4% | 15,0% | 1,78 | 0,980 |
