# kaicorplabs-ci

Preset de Renovate e imagen derivada endurecida (`nginx-alpine-slim`) para los repositorios de KaiCorp Labs.

## Contenido

- **`renovate-preset.json`**:
  - fijado de digests (`pinDigests: true` + `helpers:pinGitHubActionDigests`);
  - bloqueo de `automerge` para `actions/create-github-app-token`;
  - bloqueo de mayores;
  - agrupación de menores y parches;
  - mantenimiento semanal de lockfiles.
- **`images/nginx-alpine-slim/Dockerfile` + `.github/workflows/nginx-base.yml`**: imagen mínima `ghcr.io/ulzuhan/nginx-alpine-slim` con `apk upgrade --no-cache`, escaneo Trivy previo al push y reconstrucción semanal automática.

## Releases automáticas: en cada servicio, no aquí

Cada servicio (`linkup`, `docdrop`, `secretdrop`, `qr-forge`, `tabup`, `pixelforge`…) tiene su propio `release-auto` (`scripts/release-auto.py`), que decide la release por los PRs, no por `git log`:
- solo Renovate con auto-merge, o PRs que solo tocan ficheros fuera de la imagen;
- con el CI de `main` en verde, y sin tocar la persistencia;
- con un commit firmado de la App, y el tag sobre el commit exacto que pasó el CI.

El parche de una imagen base llega así: Renovate sube el digest, el PR se mezcla con auto-merge, sale la release del lunes y el despliegue es automático.

Los workflows `release-auto.yml` y `verified-oci.yml` que hubo aquí se retiraron el 2026-12-13 sin llegar a usarse: nadie los llamaba. El `release-auto` no leía las etiquetas de los PRs y no podía empujar la rama de la release.
