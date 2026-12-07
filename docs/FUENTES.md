# Fuentes de datos

Estado comprobado de cada fuente. "Sin verificar" = solo investigado en la web, no probado con clave.

| Fuente | Para qué | Límite gratis | Estado |
|---|---|---|---|
| API-Football | Alineaciones (oficiales y pasadas), Copa del Rey, Primera RFEF | 100 req/día, 10/min | Sin verificar: temporadas cubiertas, Copa, varios ids por llamada |
| football-data.org | Calendario y resultados LaLiga / Champions | 10 req/min | Sin verificar |
| football-data.co.uk (CSV) | Histórico LaLiga con cuotas; `fixtures.csv` con próximos partidos | Gratis, sin clave | **Comprobado 2026-12-07.** `2627/SP1.csv`: 141 partidos hasta el 02/12, cuotas `AvgH/D/A` y `B365*` (ya no trae Pinnacle `PS*`). `fixtures.csv`: partidos de la semana en curso con cuotas `Avg*`, hora (Reino Unido) incluida; los de la jornada siguiente aparecen unos días antes. Ojo: el fichero empieza con BOM UTF-8 y el resto es latin-1. Nombres cortos: `Ath Madrid`, `Ath Bilbao`, `Espanol`, `La Coruna`, `Santander`, `Vallecano`, `Sociedad`. |
| The Odds API | Cuotas previas LaLiga / Champions | ~500 créditos/mes | Sin verificar |
| ESPN / Sofascore (JSON no oficial) | Plan B de alineaciones | — | Solo si falla API-Football |
| dcaribou/transfermarkt-datasets | Minutos por jugador (alternativa) | Gratis | Sin verificar si sigue actualizándose |
| Sportmonks / LeagueSpy | Alineaciones previstas | Solo de pago | Descartado |
