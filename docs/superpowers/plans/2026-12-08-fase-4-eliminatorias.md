# Fase 4 (eliminatorias y Champions a punto): plan

> Ejecución: superpowers:executing-plans, en la rama `fase-4-eliminatorias`. Restricciones globales de las fases 1-2
> (coste 0 €, sin claves en el repo, validación temporal, TDD, `PROGRESO.md` en cada commit).

**Objetivo:** que Champions y Copa estén listas para las eliminatorias (enero y febrero): ajustes manuales también
con prórroga, % de empate de Champions bien calibrado y rivales europeos mejor valorados.

## Tarea 1: empates de la fase de liga de Champions
- `frp/modelo/eliminatoria.py`: `FACTOR_EMPATE_LIGA_CHAMPIONS = 0.8` y
  `ajustar_empates(m: np.ndarray, factor: float) -> np.ndarray` (diagonal × factor, renormaliza).
- `frp/evaluacion.matriz_partido` lo aplica a la matriz a 90' en Champions cuando `ronda` está en
  `RONDAS_SIN_PRORROGA` (fase de liga y fase de grupos antigua). Origen: `docs/investigacion/EMPATES.md` (20% previsto
  frente a 14% real; mejora la log-loss fuera de muestra).
- Tests: `test_ajustar_empates` (diagonal ×0,8, suma 1, fuera de la diagonal proporcional);
  `test_champions_liga_con_menos_empates` (P(X) de un partido de fase de liga < la del mismo partido como Copa a 90').

## Tarea 2: ajustes manuales en eliminatorias (espejo JS de `matriz_final`)
- JSON: `eliminatoria.prorroga` = diferencia con la que hay prórroga (int) o `null`.
- `site/calculo.js`: `matrizFinal(m90, lh, la, d, max = 15)` y `TANDAS`, espejo exacto de Python.
- `site/app.js`: `calcular()` aplica `matrizFinal` si hay prórroga (mezcla con cuotas a 90' antes) y busca el mejor
  marcador hasta 9 goles; se reactivan los chips y la línea "Le saca X pts" en eliminatorias.
- Tests: paridad JS ↔ Python en `site/test/calculo.test.mjs` (valores de `matriz_final` calculados en Python para un
  partido único y una vuelta con d = 2); `test_json_eliminatoria` comprueba `prorroga`.

## Tarea 3: ligas extranjeras en el modelo conjunto
- `frp/datos/europa.py`: descarga y carga de co.uk `E0, D1, I1, F1, N1, P1, B1, T1, SC0, G1` (2023/24-2026/27) en
  `data/raw/europa/`; `competicion` = código de liga.
- Tabla de nombres co.uk ↔ ESPN (`frp/equipos_europa.py`): emparejado automático por similitud de nombre entre los
  equipos de Champions de ESPN y los de cada liga, con correcciones manuales; test que exige que todo equipo de
  Champions 2024-2027 de esas ligas quede emparejado.
- `cli.entrenamiento()` añade las ligas europeas; el modelo conjunto les da su propio `nivel`.
- Validación: backtest de Champions tras penaltis antes/después (hoy 1,61 pts/partido, 59,8% 1X2, log-loss 0,927).
  Se queda solo si mejora la log-loss y no empeora los puntos; si no, se documenta y se descarta.

## Fuera de esta fase
- Calibrar el peso modelo/cuotas de Champions y Copa: solo hay ~18 partidos con cuotas guardadas; se hará con más datos.
- Prueba en directo de octavos de Copa (enero) y primera eliminatoria de Champions (febrero).
