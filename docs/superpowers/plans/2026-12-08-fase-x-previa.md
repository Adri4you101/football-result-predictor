# Fase X (previa del partido, versión 1: LaLiga): plan

Previa escrita en el detalle de cada partido de LaLiga, **generada con nuestros datos y plantillas** (sin copiar
Flashscore/Opta ni scraping, sin IA de pago). Datos: CSV de co.uk (resultados, goles al descanso, tiros, tiros a puerta,
córners) de 2023/24 en adelante. Champions/Copa y jugadores/bajas quedan para cuando haya BSD (fase 3).

## Tarea 1: cálculos (`frp/previa.py`)
- `cargar_estadisticas(rutas) -> DataFrame` (fecha, temporada, local, visitante, goles, goles al descanso, tiros, a puerta, córners).
- `clasificacion(df_temporada)`, `forma(df, equipo, n)`, `racha(df, equipo, tipo, donde)` (victorias / sin ganar /
  sin perder; total, en casa o fuera), `h2h(df, a, b, n)`.
- `datos_destacados(df_temporada, equipo, donde)`: candidatos (goles por partido, % de goles en la segunda parte,
  % de partidos con más de 2,5, ambos marcan, tiros a puerta, córners) con una "rareza" frente a la media de la liga;
  se eligen los más llamativos.
- Tests con una mini temporada sintética de resultados conocidos.

## Tarea 2: texto y salida
- `generar_previa(local, visitante, df_todo, df_temporada, prob_1x2) -> dict` con `titular`, `forma` (párrafo por
  equipo), `h2h`, `datos` (3-4 frases) y `probabilidad`.
- `predecir` añade `previa` a cada partido de LaLiga; la web la muestra en el detalle.
