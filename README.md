# kaicorplabs-ci

Workflows reutilizables, presets de Renovate e imagen derivada endurecida (`nginx-alpine-slim`) para los repositorios de KaiCorp Labs.

## Contenido

- **`.github/workflows/verified-oci.yml`**: construcción nativa `ubuntu-24.04` + `ubuntu-24.04-arm`, pruebas opcionales previas y **puerta Trivy antes de escribir en GHCR**, atestación SLSA verificada con `--deny-self-hosted-runners` y promoción sin reconstruir.
- **`.github/workflows/release-auto.yml` + `scripts/release-auto.py`**: releases automáticas por calendario, al instante al fusionar PRs con etiqueta `seguridad`, opt-in `release-auto-ok` y modo `security-rebuild` sin commits nuevos cuando la imagen publicada acumula CVEs altos/críticos con arreglo resueltos por build `--no-cache`.
- **`renovate-preset.json`**: fijado de digests (`pinDigests: true` + `helpers:pinGitHubActionDigests`), bloqueo de `automerge` para `actions/create-github-app-token`, bloqueo de mayores, agrupación de menores/parches y mantenimiento semanal de lockfiles.
- **`images/nginx-alpine-slim/Dockerfile` + `.github/workflows/nginx-base.yml`**: imagen mínima `ghcr.io/ulzuhan/nginx-alpine-slim` con `apk upgrade --no-cache`, escaneo Trivy previo al push y reconstrucción semanal automática.

## Regla de consumo

Los repositorios consumidores fijan siempre los workflows de `Ulzuhan/kaicorplabs-ci` mediante SHA completo de commit (`@<40-hex>`), nunca por `@main`. `release-auto.yml` baja sus scripts de ese mismo commit (`job.workflow_sha`) y falla si no coinciden, así que fijar el SHA fija también el código que decide y prepara la release.
