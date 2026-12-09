# Avisos de alineaciones: cómo se disparan

El 8 de diciembre de 2026 el `schedule` de GitHub Actions casi no funcionó:
- de las ~70 ejecuciones cada 10' solo hubo una, a las 02:55 UTC;
- la diaria de las 06:17 llegó con 12 h de retraso.

GitHub avisa de que, con carga, retrasa o se salta las ejecuciones programadas. Por eso el disparo fiable es
externo: **cron-job.org** (gratis) llama a la API de GitHub para lanzar `predicciones` con `workflow_dispatch`.
Los `schedule` del workflow se quedan solo de respaldo.

## 1. Token de GitHub (solo para cron-job.org)
GitHub → Settings → Developer settings → Personal access tokens → **Fine-grained tokens** → Generate new token:
- Repository access: **Only select repositories** → `football-result-predictor`.
- Permissions → Repository permissions → **Actions: Read and write** (nada más; Metadata se añade solo).
- Caducidad: la máxima que permita. Cuando caduque, se genera otro y se cambia en cron-job.org.

El token solo puede lanzar o cancelar workflows de este repo. No se guarda en el repo ni en `.env`: solo en
cron-job.org.

## 2. Tareas en cron-job.org
Las dos tareas usan la misma petición. Solo cambian el horario y el `modo` del cuerpo:
- URL: `https://api.github.com/repos/Adri4you101/football-result-predictor/actions/workflows/predicciones.yml/dispatches`
- Método: **POST**
- Cabeceras:
  - `Accept: application/vnd.github+json`
  - `Authorization: Bearer <token>`
  - `X-GitHub-Api-Version: 2022-11-28`
- Respuesta correcta: **204**.

| Tarea | Horario (Europe/Madrid) | Cuerpo |
|---|---|---|
| Alineaciones | cada 10', de 10:00 a 22:59 | `{"ref":"main","inputs":{"modo":"avisos"}}` |
| Diaria | 07:17 | `{"ref":"main","inputs":{"modo":"completo"}}` |

Con `modo=avisos`, el job `comprobar` termina en segundos si ningún partido empieza en la próxima hora sin
avisar. Con `modo=completo` se hace la descarga y la predicción de siempre.
