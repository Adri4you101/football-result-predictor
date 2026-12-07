# Fase 6 (porra del bar): plan

> Ejecución: superpowers:executing-plans, rama `fase-6-bar`. Restricciones globales de siempre (coste 0 €, sin claves
> en el repo, validación temporal, TDD, `PROGRESO.md` en cada commit).

**Reglas de la porra del bar:** solo partidos de sábado y domingo; hay que acertar a la vez el resultado exacto del
partido del Real Madrid, el exacto del partido del Barça y el 1X2 del CP Cacereño (Primera RFEF grupo 1). Si se falla
uno no hay premio. Por eso cada pronóstico es el **más probable** de su partido (no el de más puntos esperados), y se
muestra la probabilidad de acertar los tres (producto, partidos independientes).

## Tarea 1: datos de la Primera RFEF grupo 1 (TheSportsDB, clave pública `123`)
- `frp/datos/rfef.py`: `descargar_rfef(temporada, carpeta, cliente, rondas, pausa)` → `data/raw/rfef/{temporada}.json`
  (lista recortada de partidos por jornada con `eventsround`); la temporada cerrada se baja una vez (sondeando las
  jornadas 1-60, porque la 2025/26 tiene numeración rara); la actual se refresca a diario solo en las jornadas que
  tienen partidos sin resultado o con fecha en los últimos 10 días. Pausa ≥ 2,5 s entre peticiones (límite ~30/min).
- `cargar_rfef(carpeta) -> list[PartidoRfef]` y `a_dataframe` (solo terminados) con `competicion = "RFEF1"`.
- Horas: `strTimestamp` va en UTC (comprobado con Sevilla–Málaga).
- Tests con respuestas grabadas: recorte, caché, refresco selectivo, carga.

## Tarea 2: pronósticos del bar
- `frp/bar.py`: `fin_de_semana(ahora) -> (sábado, domingo)` del próximo fin de semana (o el actual si es sábado/domingo);
  `partido_del_finde(partidos, equipo, finde)`; `prediccion_bar(...) -> dict` con:
  - Madrid y Barça: marcador más probable de la matriz de LaLiga (la misma mezcla que la web), su probabilidad;
  - Cacereño: 1X2 más probable de un Dixon-Coles ajustado solo con la Primera RFEF grupo 1 (sin cuotas), con su probabilidad;
  - `prob_conjunta` = producto; avisos si alguno no juega en sábado/domingo.
- Backtest del modelo del Cacereño (validación temporal en la temporada actual y la anterior): acierto 1X2 frente a
  "siempre gana el local" y "siempre el más probable por frecuencia".
- Tests: fin de semana en distintos días, elección del más probable, producto, partidos que no son en finde.

## Tarea 3: integración y web
- `cli actualizar` descarga la RFEF (aislada: si falla, el resto sigue); `cli predecir` escribe `site/data/bar.json`.
- Pestaña "Bar": tres tarjetas (Madrid, Barça, Cacereño) con el pronóstico, su probabilidad y la probabilidad de acertar
  los tres. Prueba visual a 390×844.
