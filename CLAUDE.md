# Porra Predictor

Copiloto personal para la porra de Kicktipp de Adrián (LaLiga, Champions, Copa del Rey desde octavos). Para cada partido da el 1X2 en %, los 3 marcadores más probables y el marcador que más puntos esperados da con las reglas de su Kicktipp. Más adelante: porra del bar (Madrid + Barça exactos + 1X2 del Cacereño).

## Al empezar cualquier sesión
1. Lee `docs/PROGRESO.md` (dónde estamos y qué toca).
2. Lee `docs/DECISIONES.md` antes de replantear algo ya decidido.
3. El diseño completo está en `docs/superpowers/specs/2026-12-07-porra-predictor-design.md`.
4. Lo pendiente, por fases, está en `docs/FASES.md`.

## Al terminar cada tarea
- Actualiza `docs/PROGRESO.md` (y `docs/DECISIONES.md` / `docs/FUENTES.md` si aplica) **en el mismo commit**.
- Commit y push frecuentes.

## Reglas
- Coste 0 €: solo fuentes y servicios gratuitos.
- Nunca subir claves: van en secretos de GitHub Actions o en `.env` (ignorado).
- No prometer cifras de acierto no medidas; evaluar siempre con validación temporal.
- Mantenerlo simple. Estética: sencilla, verde.
- Hablar con Adrián en español.
