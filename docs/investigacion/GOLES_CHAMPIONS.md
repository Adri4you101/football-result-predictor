# ¿Faltan goles en la fase de liga de Champions? (2026-12-08)

Pregunta de Adrián: en la fase de liga los partidos se abren y hay más goles; ¿el modelo se queda corto?
Datos: 378 partidos de fase de liga desde 2024/25, walk-forward semanal (cada semana el modelo solo ve el pasado).
Scripts: `experimentos/goleadas/totales.py` y `experimentos/goleadas/champions.py`.

## Resultados
| | Previsto | Real |
|---|---|---|
| Goles por partido | 3,33 | 3,43 |
| Más de 2,5 | 64% | 66% |
| Más de 3,5 | 41% | **47%** |
| 1 gol o menos | 17% | 19% |
| Marcan los dos | 57% | 54% |
| Diferencia ≥ 3 | 23% | **28%** |
| Goles del marcador **recomendado** | 2,52 | 3,43 |

En 2026/27 la diferencia es mayor (3,54 → 3,76 goles; más de 3,5: 46% → 54%), con solo 90 partidos.

- El modelo **ya sabe** que en Champions hay más goles: prevé 3,3–3,5 por partido gracias al nivel por competición.
  En media se queda corto un 3% (un 6% esta temporada).
- Lo que falla son las **colas**: hay más partidos de 4+ goles y más goleadas de lo previsto, y a la vez algo más
  de partidos de 0–1 goles. Los resultados están más dispersos que en un Poisson, y un factor único no lo arregla.
- El factor de goles que mejor explica los marcadores es ×1,025–×1,05. Elegido con temporadas anteriores y medido
  en la siguiente: 25/26 +0,000 pts; 26/27 +0,033 pts (IC95% [0,000; +0,100]). Es una mejora pequeña y no se
  distingue del ruido.
- El marcador recomendado suma 2,5 goles y no 3,4 **por las reglas de Kicktipp**: los resultados reales más
  frecuentes siguen siendo cortos (1-0 9,3%, 2-0 6,9%, 2-1 6,6%). Sumar un gol al recomendado baja los puntos:
  +1 al ganador (2-1 → 3-1) da 1,65 pts/partido y +1 a cada uno (2-1 → 3-2) da 1,64, frente a 1,74.
- Separar más a favorito y débil calibra las goleadas (28,8% frente a 28,3% real), pero los puntos no cambian
  (1,746 frente a 1,743).

## Decisión
Sin cambios en el modelo por ahora: ninguna corrección mejora los puntos fuera de muestra más allá del ruido.
Repetir a final de temporada con 2026/27 completa, cuando haya más partidos con más goles. Si ×1,025–1,05 se
mantiene, subir el nivel de goles de Champions en ese factor.
