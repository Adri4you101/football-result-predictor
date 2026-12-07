# Fuentes de datos

Estado comprobado de cada fuente. "Sin verificar" = solo investigado en la web, no probado con clave.

| Fuente | Para qué | Límite gratis | Estado |
|---|---|---|---|
| API-Football | Alineaciones (oficiales y pasadas), Copa del Rey, Primera RFEF | 100 req/día, 10/min | Sin verificar: temporadas cubiertas, Copa, varios ids por llamada |
| football-data.org | Calendario LaLiga (10 días) | 10 req/min | **En uso** desde 2026-12-07 (secreto de Actions). No tiene Copa ni cuotas. |
| football-data.co.uk (CSV) | Histórico LaLiga con cuotas; `fixtures.csv` con próximos partidos | Gratis, sin clave | **Comprobado 2026-12-07.** `2627/SP1.csv`: 141 partidos hasta el 02/12, cuotas `AvgH/D/A` y `B365*` (ya no trae Pinnacle `PS*`). `fixtures.csv`: partidos de la semana en curso con cuotas `Avg*`, hora (Reino Unido) incluida; los de la jornada siguiente aparecen unos días antes. Ojo: el fichero empieza con BOM UTF-8 y el resto es latin-1. Nombres cortos: `Ath Madrid`, `Ath Bilbao`, `Espanol`, `La Coruna`, `Santander`, `Vallecano`, `Sociedad`. |
| The Odds API | Cuotas previas LaLiga / Champions | ~500 créditos/mes | Sin verificar |
| ESPN (JSON no oficial del scoreboard) | **Champions y Copa**: partidos, resultados, ronda, ida/vuelta, prórroga y penaltis, cuotas DraftKings | Sin clave; un día por petición (`?dates=YYYYMMDD`) | **Comprobado 2026-12-07.** Histórico desde 2023. **Borra las cuotas cuando se juega el partido**: guardamos las previas en `data/raw/espn/` (caché recortada; días sin partidos en `_dias_sin_partidos.txt`). Responde lento (~1 s por petición). |
| Sofascore (JSON no oficial) | Plan B de alineaciones | — | Sin usar |
| dcaribou/transfermarkt-datasets | Minutos por jugador (alternativa) | Gratis | Sin verificar si sigue actualizándose |
| Sportmonks / LeagueSpy | Alineaciones previstas | Solo de pago | Descartado |
| **BSD / Bzzoiro** (sports.bzzoiro.com, API v2) | **Alineaciones previstas** (desde ~3-14 días antes) y **confirmadas** (buscan desde 75' antes), cuotas consenso (1X2, más/menos, etc.), predicciones propias, estadísticas, xG | Gratis, sin tarjeta, con clave; 7.500 req/día (reinicio 00:00 UTC), 25 req/s por IP | **Evaluada 2026-12-07 (solo documentación, sin probar con clave).** Cubre LaLiga (100% alineaciones), Champions (100%) y Copa del Rey "Basic" (80% alineaciones; rondas no detalladas). **No cubre Primera RFEF** (Cacereño). Servicio nuevo (licencia v4.0 de oct-2026), sin SLA ni fuentes declaradas → usar con ESPN de respaldo. Licencia: uso en apps propias y guardar para uso interno sí; **no redistribuir los datos en bruto** (la web solo muestra cálculos propios). Candidata para la fase 3. |
