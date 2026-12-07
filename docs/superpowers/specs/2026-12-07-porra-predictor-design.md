# Porra Predictor — Diseño

Fecha: 2026-12-07 · Autor: Adrián (con Claude)

## 1. Qué es y por qué

Una herramienta personal para rellenar mejor y más rápido dos porras de fútbol entre amigos:

1. **Porra del gimnasio (Kicktipp)** — prioridad. Se pronostica el marcador de **todos** los partidos de:
   - **LaLiga** (todas las jornadas),
   - **Champions League** desde el inicio de la fase de liga (ya en curso),
   - **Copa del Rey** desde octavos (16 equipos), confirmado.

   Reglas confirmadas en la pantalla de reglas de su Kicktipp:
   - **Victoria:** 2 por tendencia, 3 por diferencia de goles, 6 por resultado exacto.
   - **Empate:** 3 por tendencia (cualquier empate), 6 por resultado exacto.
   - **Plazo:** el pronóstico se cierra **0 minutos antes** del partido, es decir, justo al empezar.
   - **Resultado que se evalúa:** LaLiga **a los 90 minutos**; Champions y Copa del Rey **después de penaltis** (incluye la prórroga y, en Kicktipp, los goles de la tanda se suman al marcador; comprobarlo con algún resultado pasado de su liga). En la fase de liga de Champions no hay prórroga, así que solo afecta a las eliminatorias. En una eliminatoria no puede haber empate: el modelo tiene que simular la prórroga y la tanda de penaltis.
   - **Visibilidad:** los pronósticos de cada jugador solo se ven cuando se cierra el plazo.
   - **Preguntas extra** ("Points rule: 6 points", 6 por respuesta correcta): fuera del alcance de la herramienta.

   Adrián va 2º.
2. **Porra del bar (fin de semana)** — **aplazada, fuera de esta versión.** Hay que acertar las tres cosas a la vez o no hay premio: resultado exacto del partido del Real Madrid, resultado exacto del partido del Barça y 1X2 del **CP Cacereño** (Primera RFEF, grupo 1). Solo cuentan partidos de sábado y domingo, así que los partidos elegidos cambian según la jornada. Se rellena de miércoles a viernes, sin alineaciones.

**El problema hoy:** Adrián hace un ciclo manual para cada jornada (previas de Flashscore, tendencias y alineaciones en Forebet / BeSoccer, forma local/visitante, equipos goleadores o no) y elige un marcador a ojo. Le lleva mucho tiempo y **casi nunca retoca los pronósticos cuando salen las alineaciones**, que es donde cree que puede rascar puntos.

**La herramienta es un copiloto, no un oráculo.** Le da probabilidades frías y el marcador que más puntos da de media; la última palabra es suya. A Adrián le ha ido mejor siguiendo su intuición que copiando a Forebet/BeSoccer, así que la herramienta debe enseñar el *porqué* (perfil de goles de cada equipo, alineación) y no solo un número.

### Línea base real (estadísticas Kicktipp de Adrián, esta temporada)

| Métrica | Valor |
|---|---|
| 1X2 acertado (exacto + diferencia + tendencia) | **60%** |
| Resultado exacto | **11,7%** |
| Diferencia de goles | 12,9% |
| Solo tendencia | 35,4% |
| Fallo | 40% |
| Pronostica empate | 8,8% de los partidos (salen ~20%) |
| Marcadores que más pone | 2-1, 3-1, 2-0 / 1-1 / 1-2, 0-2, 1-3 |
| Marcadores que más salen | 1-0, 2-1, 3-1 / 1-1, 0-0, 2-2 / 0-1, 1-2, 2-3 |
| Puntos por equipo | Muchos en Barça/Atlético/Madrid; pocos en Champions (Man City, Porto, Bayern…) |

Hipótesis a comprobar con datos (no hechos):
- Infra-pronostica empates. Con estas reglas un empate acertado da **mínimo 3 puntos** (tendencia de empate = 3), frente a 2 de una victoria con solo la tendencia, así que el empate rinde más de lo que parece.
- Infra-usa marcadores cortos (1-0, 0-1).
- La fase de liga de Champions tiene más goles por ambos lados que LaLiga; necesita calibración propia.

## 2. Objetivos, no-objetivos y anti-objetivos

**Objetivos**
- Por cada partido: **los 3 marcadores más probables con su %**, el **% de 1X2**, y el **marcador recomendado para Kicktipp** (el que maximiza puntos esperados con la tabla 6/3/2, que no siempre es el más probable).
- Ver toda la jornada de un vistazo en el móvil.
- Recalcular automáticamente cuando salen las **alineaciones oficiales** (~1 h antes), comparándolas con el once habitual de cada equipo.
- Registrar: lo que recomendó el modelo, lo que puso Adrián y el resultado real, para saber con datos si el modelo o su intuición ganan, y en qué tipo de partidos.
- **Coste 0 €**: solo fuentes y servicios gratuitos.

**Métrica de éxito:** puntos Kicktipp por jornada frente a la media actual de Adrián. Secundarias: % 1X2 y % exacto frente a la línea base de arriba. Los objetivos iniciales "40% 1X2 / 20% exacto" quedan descartados: el primero ya lo supera Adrián y el segundo es irreal (las casas rondan el 10-12%).

**No-objetivos (por ahora)**
- Apostar o buscar value bets. (Las **cuotas previas al partido sí se usan** como información de entrada del modelo; ver §4.)
- Valorar jugadores individualmente más allá de "titular habitual o no" (posible fase 2).
- Integración con Kicktipp (no hay API; no se automatiza el envío de pronósticos).
- Multiusuario.

**Anti-objetivos** (sería un fracaso aunque funcione)
- Prometer o mostrar cifras de acierto no medidas.
- Que dependa de que el Mac esté encendido para usarlo desde el móvil.
- Que dependa de scraping frágil de Flashscore/Forebet/BeSoccer/Transfermarkt para funcionar.
- Que se convierta en algo complejo: debe seguir siendo simple.

## 3. Decisiones tomadas

### Del usuario
- **Prioridad: Kicktipp.** La porra del bar va después.
- **Uso principal en el móvil**; a veces en ordenador.
- **Solo fuentes gratuitas.** Nada de pago.
- **Alineaciones automáticas** a partir de APIs (no las pasa él a mano).
- **Comprobación de alineaciones según la hora de cada partido:** cada **10 minutos** desde **1 hora antes** del inicio, y solo para los partidos en esa ventana.
- **La web puede ser pública** (sus amigos no son técnicos; no le preocupa que la vean).
- **Estética: sencilla, verde** (le gustó el verde de los bocetos).
- **Ajustes manuales**: se mantienen, pero como algo secundario. Con las alineaciones automáticas casi no hacen falta.
- **Si el plan gratis de API-Football no cubre la temporada actual** (o se queda corto): usar **fuentes gratuitas no oficiales** (los JSON que usan por dentro ESPN o Sofascore), aceptando que pueden romperse. No se paga y no se vuelve a meter las alineaciones a mano.
- **Avisos a Telegram** (bot gratuito) cuando sale una alineación oficial y cambia el marcador recomendado. Como el cron de GitHub Actions puede retrasarse 10-30 min, un **servicio de cron externo gratuito** dispara el workflow por webhook (`workflow_dispatch`/`repository_dispatch`) cada 10 min; el job sale enseguida si no hay ningún partido en la ventana de 1 h.
- **Ritmo:** algo usable cuanto antes, avanzando poco a poco.
- **Pestaña del bar:** para más adelante.
- **Cuotas:** se pueden y se deben tener en cuenta como entrada del modelo.
- **Memoria del proyecto en ficheros `.md`:** el progreso, las decisiones y el estado se guardan en el repo para poder retomar en otra sesión sin que Adrián tenga que repetir nada (ver §8).
- **Repo en GitHub** desde el principio, con commits y push frecuentes.

### Propuestas de Claude que el usuario aceptó
- **Lenguaje: Python** para datos y modelo. Se investigó: Python tiene librerías específicas (p. ej. `penaltyblog`: Dixon-Coles, ponderación temporal) y todo el ecosistema (NumPy/SciPy/pandas). R tiene `goalmodel` pero es peor para la web. En Rust y Go no hay librerías de modelos de fútbol y su ventaja de velocidad no importa aquí.
- **Modelo de goles por equipo tipo Poisson / Dixon-Coles**, con ataque/defensa local/visitante y más peso a los partidos recientes. Captura patrones como "el Barça casi siempre encaja pero marca 3+".
- **Champions calibrada aparte** de LaLiga.
- **Infraestructura gratuita en GitHub:** GitHub Actions para el proceso automático + GitHub Pages para la web estática. Los datos y pronósticos viven en el repo.

### Pantallas (bocetos aprobados, "dejarlo así de momento")
1. **Lista de la jornada.** Pestañas LaLiga · Champions · Copa · Bar. Por partido: marcador recomendado grande, barra 1X2 con %, hora y estado de la alineación (oficial ✓ / pendiente).
2. **Detalle del partido.** 1X2 grande; "Mejor para Kicktipp" con puntos esperados y por qué difiere del más probable; los 3 marcadores más probables con %; alineación oficial vs once habitual (qué titulares faltan y cuánto cambia ataque/defensa); botones de ajuste manual (falta su goleador, falta defensa clave, rotación, partido sin nada en juego); campo "lo que pongo en Kicktipp".

Boceto de referencia: `.superpowers/brainstorm/*/content/movil-v1.html` (local, no versionado).

## 4. Datos (investigación hecha; verificar al construir)

| Necesidad | Fuente propuesta | Notas |
|---|---|---|
| Calendario y resultados LaLiga/Champions | football-data.org (gratis, 10 req/min) | No da alineaciones ni cuotas. |
| Alineaciones oficiales y pasadas, Copa del Rey, Primera RFEF | API-Football (plan gratis: todos los endpoints, **100 req/día**) | Verificar cobertura de Copa del Rey y Primera RFEF grupo 1 y si el plan gratis da temporadas pasadas. |
| Histórico de temporadas anteriores (con cuotas de cierre) | CSV de football-data.co.uk | LaLiga; útil para entrenar y para comparar con las casas. |
| Minutos jugados por jugador (alternativa) | `dcaribou/transfermarkt-datasets` | Verificar que sigue actualizándose. No leer Transfermarkt directamente. |
| Cuotas previas al partido (actuales e históricas) | CSV de football-data.co.uk (cuotas de cierre por partido y `fixtures.csv` con próximos partidos) + The Odds API (plan gratis ~500 créditos/mes, LaLiga y Champions) | Verificar cobertura de Copa y frecuencia de actualización. Las probabilidades implícitas (quitando el margen de la casa) se combinan con las del modelo; la mezcla se ajusta con validación temporal. |
| Alineaciones *previstas* | — | Solo existen en APIs de pago (Sportmonks, LeagueSpy). Descartado. |

Se guarda **al menos la temporada actual** y, si se puede, **2-3 anteriores**.

**Presupuesto de peticiones:** 100/día en API-Football. Una jornada de LaLiga tiene 10 partidos y la última de la fase de liga de Champions tiene 18 a la vez, así que la ventana de alineaciones debe pedir **solo los partidos en ventana que aún no tengan alineación**, **agrupar varios partidos en una sola petición** (API-Football admite varios ids por llamada; verificarlo) y dejar de pedirlos en cuanto la tengan. El once habitual se construye una vez y se actualiza de forma incremental, sin volver a descargar todo.

## 5. Comportamiento clave

- **Recomendación Kicktipp:** para cada marcador candidato, puntos esperados = Σ P(resultado real) × puntos(candidato, real) con la tabla de arriba (victoria 2/3/6, empate 3/6). Se recomienda el máximo. En las eliminatorias de Champions y Copa, la distribución de "resultado real" es la de después de penaltis.
- **Once habitual:** se deduce de las alineaciones de los partidos pasados (titularidades / minutos). Al salir la oficial, cada titular habitual ausente reduce el ataque o la defensa de su equipo según su peso. Se muestra en palabras ("Man City sin 2 titulares → ataque −8%").
- **Ajustes manuales:** cada botón aplica un % fijo a ataque/defensa y recalcula al momento en el navegador.
- **Registro:** se guardan modelo, pronóstico de Adrián y resultado real. Con eso se calculan los puntos de cada uno por jornada.
- **Porra del bar (más adelante):** como hay que acertar los tres pronósticos, lo que importa es la probabilidad conjunta; cada pronóstico se elige como el más probable de su partido (exacto más probable del Madrid, del Barça y 1X2 más probable del Cacereño). Los dos exactos salen del modelo de LaLiga; el Cacereño necesita datos de Primera RFEF.

## 6. Lo que se deja al constructor

- Estructura del repo, librerías concretas (usar `penaltyblog` o implementar Dixon-Coles con SciPy), formato de almacenamiento (CSV/Parquet/SQLite/JSON).
- Framework de la web estática. Sugerencia: SvelteKit con adapter-static, que Adrián ya usa en su portfolio; vale cualquier opción ligera.
- Cómo se guarda el pronóstico de Adrián desde una web estática.
- Pesos de los ajustes, la ponderación temporal y la evaluación del modelo (validación ordenada en el tiempo, nunca con datos del futuro).
- Seguridad: claves de API como secretos de GitHub Actions, nunca en el repo.

## 7. Fases sugeridas

0. Comprobar fuentes con claves gratis: temporadas que cubre API-Football, Copa del Rey, alineaciones agrupadas. Decide si hace falta el plan B (ESPN/Sofascore).
1. **Primera versión usable lo antes posible:** datos de LaLiga + modelo + recomendación Kicktipp + web de la lista y el detalle.
2. Champions (fase de liga ya en curso; eliminatorias desde febrero, con simulación de prórroga y penaltis) y Copa del Rey (octavos en enero, a partido único).
3. Alineaciones automáticas (ventana de 1 h, cada 10 min) + avisos a Telegram.
4. Registro y comparación modelo vs Adrián.
5. Porra del bar (Cacereño).
6. (Futuro) Peso por jugador.

## 8. Memoria del proyecto (ficheros de progreso)

Para que cualquier sesión nueva pueda retomar el trabajo sin preguntar lo ya decidido:

- `CLAUDE.md` (raíz): qué es el proyecto, dónde está cada cosa y la regla de **leer `docs/PROGRESO.md` al empezar y actualizarlo al terminar cada tarea**.
- `docs/PROGRESO.md`: fase actual, lo hecho (con fecha), lo siguiente y bloqueos.
- `docs/DECISIONES.md`: registro de decisiones con fecha y motivo (una línea o párrafo por decisión).
- `docs/FUENTES.md`: estado real de cada fuente de datos tras comprobarla (qué cubre, límites, problemas).
- Este documento de diseño y los planes en `docs/superpowers/`.

Se actualizan en el mismo commit que el cambio que describen.
