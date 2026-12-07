# Fase 2 (Champions + Copa del Rey): plan de implementación

> **Para agentes:** SUB-SKILL OBLIGATORIA: superpowers:executing-plans. Pasos con casillas `- [ ]`.

**Objetivo:** las pestañas Champions y Copa de la web funcionan igual que LaLiga, con el resultado que puntúa Kicktipp en cada competición.

**Arquitectura:**
- Una sola fuente nueva, gratuita y sin clave: los JSON no oficiales del scoreboard de ESPN (`site.api.espn.com/apis/site/v2/sports/soccer/{uefa.champions|esp.copa_del_rey}/scoreboard?dates=YYYYMMDD`). Dan partidos, resultados, ronda (`season.slug`), ida o vuelta (`notes`), prórroga y penaltis (`STATUS_FINAL_AET/PEN`, `shootoutScore`) y cuotas de DraftKings en formato americano.
- Se ajusta un único Dixon-Coles con LaLiga + Champions + Copa, con un nivel de goles propio por competición, ventaja local nula en campo neutral y un "prior" de categoría inferior para los equipos de Copa sin historial.
- En las eliminatorias, la matriz a 90' se transforma en la matriz "tras penaltis".

**Diseño:** `docs/superpowers/specs/2026-12-07-porra-predictor-design.md` (§1 reglas, §7 fase 2).

## Restricciones globales
- Las de la fase 1: coste 0 €, sin claves en el repo, validación temporal, verde y sencillo, horas en Madrid.
- Kicktipp evalúa **Champions y Copa tras penaltis**, y **los goles de la tanda se suman** (confirmado en la ayuda de Kicktipp: 2-2 con 6-5 en penaltis = 8:7). **LaLiga se evalúa a los 90'.**
- Fase de liga de Champions: sin prórroga, así que el resultado a 90' es el final.
- Eliminatoria a partido único (Copa desde octavos hasta cuartos, y la final): si hay empate a 90', se juega prórroga.
- Ida de una eliminatoria a doble partido: nunca hay prórroga.
- Vuelta: hay prórroga si el global está empatado tras los 90'; si sigue empatado tras la prórroga, penaltis.
- Final: campo neutral (sin ventaja local).

## Foco de revisión
1. Una vuelta cuya ida no está en los datos debe dar una predicción a 90' con el aviso "ida desconocida", sin romperse.
2. Un equipo de Copa de categoría inferior (sin historial) se trata como más débil que la media de Primera, no como uno medio.
3. Nombres ESPN de equipos españoles ("Atlético Madrid", "Racing Santander"…) deben unificarse con los de co.uk; si un equipo de LaLiga aparece con un nombre nuevo, debe fallar el test de nombres, no duplicarse en silencio.
4. Cuotas americanas: +150 → 2,50 y −200 → 1,50; si faltan, se usa solo el modelo.
5. Un fallo de ESPN durante la ejecución diaria no debe tumbar LaLiga: cada competición se escribe por separado y se conserva su último JSON.

---

### Tarea 1: Cliente ESPN
**Ficheros:** `frp/datos/espn.py`, `tests/fixtures/espn_*.json` (respuestas reales recortadas: fase de liga, vuelta con prórroga y partido con penaltis) y `tests/test_espn.py`. Se modifica `frp/equipos.py` (variantes ESPN).

**Produce:**
- `@dataclass PartidoEspn(id: str, competicion: str, inicio_utc: datetime, local: str, visitante: str, ronda: str, pierna: int | None, neutral: bool, estado: str, goles_local: int | None, goles_visitante: int | None, penaltis_local: int | None, penaltis_visitante: int | None, cuotas: tuple[float,float,float] | None)`. `pierna` vale 1 en la ida, 2 en la vuelta y `None` en partido único.
- `parsear_scoreboard(json: dict, competicion: str) -> list[PartidoEspn]`
- `partidos_dia(liga_espn: str, dia: date, cliente) -> list[PartidoEspn]`
- `americana_a_decimal(ml: int) -> float`
- `nombre_equipo(nombre_espn: str) -> str`: intenta `normalizar` y, si no lo conoce, devuelve el nombre ESPN tal cual (equipos extranjeros y de categorías inferiores).

**Tests:**
- `test_parsea_fase_liga`
- `test_parsea_vuelta_con_prorroga`: `pierna == 2`, `estado == "AET"`
- `test_parsea_penaltis`: 2-2 con 4-3 en penaltis
- `test_americana_a_decimal`: 150 → 2,5 y −200 → 1,5
- `test_nombres_espanoles_espn` (foco 3): los nombres ESPN de los 29 equipos de LaLiga del histórico normalizan a su nombre canónico.

### Tarea 2: Histórico ESPN en caché
**Ficheros:** `frp/datos/espn.py` y `tests/test_espn_historial.py`.

**Produce:**
- `descargar_rango(liga_espn, desde: date, hasta: date, carpeta: Path, cliente) -> None`: un JSON por día en `data/raw/espn/{liga}/{YYYYMMDD}.json`. Los días de más de 7 días de antigüedad ya descargados no se vuelven a pedir.
- `cargar(carpeta) -> list[PartidoEspn]`
- `a_dataframe(partidos) -> pd.DataFrame`: las columnas de co.uk más `competicion`, `neutral`, `ronda` y `pierna`. Solo incluye los partidos terminados **a 90'**: se excluyen los AET/PEN, porque ESPN no da el marcador a los 90'.

**Tests:**
- `test_cache_no_repite_dias_antiguos`, con `MockTransport` contando llamadas;
- `test_dataframe_excluye_prorrogas`.

### Tarea 3: Modelo multi-competición
**Ficheros:** `frp/modelo/dixon_coles.py` y `tests/test_dixon_coles.py`.

**Cambios compatibles hacia atrás:**
- `ModeloDC` gana `nivel: dict[str, float]` (offset de log-goles por competición, con LaLiga = 0) y `ventaja_local` se aplica solo si `neutral` es falso.
- `ajustar` usa las columnas `competicion`/`neutral` si existen; si no, todo cuenta como LaLiga y no neutral.
- `lambdas(modelo, local, visitante, competicion="LaLiga", neutral=False)`.
- Un equipo desconocido en Copa recibe `PRIOR_INFERIOR = (-0.4, +0.4)` (ataque, defensa).

**Tests:**
- `test_nivel_por_competicion`: con datos sintéticos donde la "Champions" tiene +0,3 log-goles, `nivel["Champions"]` queda entre 0,15 y 0,45;
- `test_neutral_sin_ventaja`;
- `test_copa_desconocido_es_inferior` (foco 2);
- los tests de la fase 1 siguen en verde.

### Tarea 4: Matriz tras penaltis
**Ficheros:** `frp/modelo/eliminatoria.py` y `tests/test_eliminatoria.py`.

**Produce:**
- `matriz_final(m90, lh, la, prorroga_si_diferencia: int | None, max_goles=15) -> np.ndarray`:
  - con `None` (sin prórroga posible) devuelve `m90` ampliada;
  - si no, para cada celda `(i, j)` con `i - j == d` añade goles de prórroga ~ Poisson(λ/3) para cada equipo; si sigue `i' - j' == d`, añade una tanda de penaltis según `TANDAS`, una distribución fija de marcadores de tanda (4-3, 5-4, 4-2, 3-2, 5-3, 3-1, 6-5, 7-6, 2-0…), con un 50% de victorias para cada equipo.
- `diferencia_prorroga(ronda, pierna, ida: tuple[int,int] | None, local_ida_es_visitante: bool) -> int | None`: `None` en fase de liga y en idas; 0 en partido único; en la vuelta, el valor que iguala el global. Sin datos de la ida, `None` y aviso (foco 1).

**Tests:**
- `test_partido_unico_sin_empates`: la probabilidad de empate final es 0 y la masa total es 1;
- `test_ejemplo_kicktipp`: la celda 8-7 solo recibe masa desde un 2-2;
- `test_vuelta_con_ida_2_0`: la prórroga se aplica en las celdas de la vuelta con `i - j == 2` cuando el local de la vuelta perdió la ida 0-2;
- `test_fase_liga_identidad`.

### Tarea 5: Backtest por competición
**Ficheros:** `frp/evaluacion.py`, `frp/cli.py` y `tests/test_evaluacion.py`.
- `predicciones` admite `competicion` y aplica `matriz_final` cuando toca. Se puntúa contra el resultado real tras penaltis (90' + prórroga + tanda): para los AET/PEN se usa el marcador de ESPN más la tanda.
- `data/config.json` pasa a `{"LaLiga": {...}, "Champions": {...}, "Copa": {...}}`; se sigue leyendo el formato antiguo.
- Champions: el peso se elige con 2024/25 + 2025/26 y se mide en 2026/27. Copa, con menos de 60 partidos, usa el peso de Champions.
- `docs/EVALUACION.md` gana una sección por competición.

**Test:** `test_config_formato_antiguo`.

### Tarea 6: Predicción multi-competición
**Ficheros:** `frp/prediccion.py`, `frp/cli.py` y `tests/test_prediccion.py`.
- `predecir(..., competicion, eliminatorias: dict[id, info] | None)` escribe `site/data/{laliga,champions,copa}.json` con el mismo esquema más `"eliminatoria": {"tipo": "liga"|"ida"|"vuelta"|"unico"|"final", "ida": "2-1"|null, "aviso": str|null}` y `"evalua": "90"|"penaltis"`.
- En `actualizar`, ESPN para hoy−3 … hoy+10 más el histórico desde 2024-07-01, solo la primera vez.
- Cada competición va en su propio `try`, con aviso en la salida y código ≠0 al final si alguna falló (foco 5).

**Test:** `test_json_eliminatoria`.

### Tarea 7: Web
**Ficheros:** `site/app.js`, `site/index.html`, `site/estilos.css` y `site/test/calculo.test.mjs`.
- Las pestañas Champions y Copa se activan; cada una carga su JSON.
- En el detalle de las eliminatorias: "Kicktipp puntúa tras penaltis (los goles de la tanda suman)" y la ida si la hay.
- Los chips de ajuste se desactivan en los partidos donde puede haber prórroga, con la nota "Ajustes solo a 90' por ahora" (el espejo JS de `matriz_final` queda pendiente).

**Prueba:** revisión visual con Playwright a 390×844.

### Tarea 8: Workflow y documentación
- `predicciones.yml` no cambia de pasos (los JSON nuevos están dentro de `site/`).
- Actualizar `PROGRESO`, `DECISIONES`, `FUENTES` y el `README`.
