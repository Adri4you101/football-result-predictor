# Lineup alerts: how they're triggered

On 8 December 2026 the GitHub Actions `schedule` barely worked:
- of the ~70 runs every 10' there was only one, at 02:55 UTC;
- the daily one at 06:17 arrived 12 h late.

GitHub warns that under load it delays or skips scheduled runs. That's why the reliable trigger is
external: **cron-job.org** (free) calls the GitHub API to launch `predicciones.yml` with `workflow_dispatch`.
The workflow's `schedule` entries stay only as a fallback.

The workflow file name (`predicciones.yml`) and its `modo` input with the values `completo` / `avisos` are the
interface these tasks call, so they keep their Spanish names on purpose.

## 1. GitHub token (only for cron-job.org)
GitHub → Settings → Developer settings → Personal access tokens → **Fine-grained tokens** → Generate new token:
- Repository access: **Only select repositories** → `football-result-predictor`.
- Permissions → Repository permissions → **Actions: Read and write** (nothing else; Metadata is added automatically).
- Expiration: the maximum allowed. When it expires, generate another one and replace it on cron-job.org.

The token can only launch or cancel this repo's workflows. It isn't stored in the repo or in `.env`: only on
cron-job.org.

## 2. Tasks on cron-job.org
Both tasks use the same request. Only the schedule and the body's `modo` change:
- URL: `https://api.github.com/repos/Adri4you101/football-result-predictor/actions/workflows/predicciones.yml/dispatches`
- Method: **POST**
- Headers:
  - `Accept: application/vnd.github+json`
  - `Authorization: Bearer <token>`
  - `X-GitHub-Api-Version: 2026-03-10` (`2022-11-28` is deprecated since 2026-03-10; check `https://api.github.com/versions`)
- Correct response: **204** (or **200** with newer API versions).

| Task | Schedule (Europe/Madrid) | Body |
|---|---|---|
| Lineups | every 10', from 10:00 to 22:59 | `{"ref":"main","inputs":{"modo":"avisos"}}` |
| Daily | 07:17 | `{"ref":"main","inputs":{"modo":"completo"}}` |

With `modo=avisos` (alerts), the `check` job finishes in seconds if no match starts in the next hour without an
alert. With `modo=completo` (full), the usual download and prediction run.

## Corrections
BSD's "confirmed" XI is not always final (it was fixed 10' later in Zaragoza–Barcelona). An alerted match keeps
being checked every 10' until kick-off; if the confirmed XI changes, a "⚠️ XI corrected" message is sent with who
comes in and out, and the website is refreshed. `data/alerts.json` stores `{"start", "xi"}` per match.
