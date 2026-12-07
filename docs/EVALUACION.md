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

## En prueba: cuotas 1X2 + más/menos 2,5 goles

Candidato de la comparativa de modelos. Se sigue en los mismos partidos que producción (los que tienen cuotas de goles) hasta final de temporada; se cambia solo si la ventaja se mantiene con ~380 partidos.

| Temporada | Partidos | En prueba (pts/partido) | Producción (pts/partido) | Diferencia |
|---|---|---|---|---|
| 2025/26 | 380 | 1,79 | 1,84 | -0,05 |
| 2026/27 | 141 | 2,04 | 1,79 | +0,26 |

## Champions (resultado tras prórroga y penaltis, como puntúa Kicktipp)

Desde 2024-07-01, 468 partidos. Solo modelo: ESPN no guarda las cuotas de partidos pasados (las vamos guardando desde ahora). Modelo conjunto LaLiga + Champions + Copa + 10 ligas europeas, con nivel de goles por competición.

| Estrategia | Acierto 1X2 | Exactos | Puntos/partido | Log-loss 1X2 |
|---|---|---|---|---|
| Modelo | 61,5% | 7,7% | 1,68 | 0,885 |
| Fijo: 2-1 al local | 51,1% | 6,6% | 1,41 | 1,099 |
| Fijo: 1-1 | 15,0% | 5,1% | 0,60 | 1,099 |

## Copa (resultado tras prórroga y penaltis, como puntúa Kicktipp)

Desde 2024-07-01, 34 partidos (solo desde octavos). Solo modelo: ESPN no guarda las cuotas de partidos pasados (las vamos guardando desde ahora). Modelo conjunto LaLiga + Champions + Copa + 10 ligas europeas, con nivel de goles por competición.

| Estrategia | Acierto 1X2 | Exactos | Puntos/partido | Log-loss 1X2 |
|---|---|---|---|---|
| Modelo | 73,5% | 8,8% | 2,06 | 0,654 |
| Fijo: 2-1 al local | 38,2% | 2,9% | 1,00 | 1,099 |
| Fijo: 1-1 | 5,9% | 0,0% | 0,18 | 1,099 |

## Porra del bar: 1X2 de la Primera RFEF grupo 1

Validación temporal desde 2026-08-31 (141 partidos). Modelo Dixon-Coles solo con esa liga (sin cuotas). Se apuesta el resultado más probable.

| Estrategia | Acierto 1X2 |
|---|---|
| Modelo | 41,8% |
| Siempre gana el local | 44,0% |
