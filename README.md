# kaicorplabs-ci

Preset de Renovate e imágenes derivadas endurecidas (`nginx-alpine-slim`, `supabase-gotrue` y `supabase-postgres`) para los repositorios de KaiCorp Labs.

## Contenido

- **`renovate-preset.json`**:
  - fijado de digests (`pinDigests: true` + `helpers:pinGitHubActionDigests`);
  - bloqueo de `automerge` para `actions/create-github-app-token`;
  - bloqueo de mayores;
  - agrupación de menores y parches;
  - mantenimiento semanal de lockfiles.
- **`images/nginx-alpine-slim/Dockerfile` + `.github/workflows/nginx-base.yml`**: imagen mínima `ghcr.io/ulzuhan/nginx-alpine-slim` con `apk upgrade --no-cache`, escaneo Trivy previo al push y reconstrucción semanal automática.
- **`images/supabase-gotrue/Dockerfile` + `.github/workflows/supabase-gotrue-base.yml`**. Publica `ghcr.io/ulzuhan/supabase-gotrue` al integrar cambios en la receta o su flujo en main.
  - El origen queda fijado por versión y digest. Se actualizan los paquetes de Alpine y se recupera el usuario `supabase`.
  - En amd64 y arm64 se comparan el binario, las migraciones, el usuario y el arranque con el origen. Se exige Trivy sin hallazgos HIGH o CRITICAL con arreglo disponible.
  - La publicación incluye índice atestado, etiquetas de versión y revisión. El despliegue se autoriza por separado y usa el digest del índice.
- **`images/supabase-postgres/Dockerfile` + `.github/workflows/supabase-postgres-base.yml`**: la base de la identidad, `ghcr.io/ulzuhan/supabase-postgres`.
  - `FROM` el digest de `supabase/postgres` fijado, más `apk upgrade --no-cache`: quita las CVE de Alpine (OpenSSL 3.5, busybox) que upstream no arregla.
  - Postgres y sus extensiones vienen de Nix, no de `apk`. El workflow comprueba que el binario y el almacén de Nix son idénticos a los de upstream; si no, falla.
  - Trivy es la puerta en amd64 y arm64 (también en los PR). Publica índice con atestación y las etiquetas `<versión del FROM>` y `sha-<commit>`, sin `latest`.
  - Se reconstruye los lunes a las 05:00 UTC. Una reconstrucción no llega sola a producción: la identidad se fija por digest y se releva a mano.
  - **Trivy no ve el almacén de Nix.** Las CVE del propio Postgres o de su OpenSSL 3.6 solo llegan subiendo la versión de upstream (Renovate).
- **`renovate.json`**: este repo usa su propio preset, y la base de la identidad no salta de major desde un bot. Solo actúa si la app de Renovate tiene acceso a este repositorio.

## Releases automáticas: en cada servicio, no aquí

Cada servicio (`linkup`, `docdrop`, `secretdrop`, `qr-forge`, `tabup`, `pixelforge`…) tiene su propio `release-auto` (`scripts/release-auto.py`), que decide la release por los PRs, no por `git log`:
- solo Renovate con auto-merge, o PRs que solo tocan ficheros fuera de la imagen;
- con el CI de `main` en verde, y sin tocar la persistencia;
- con un commit firmado de la App, y el tag sobre el commit exacto que pasó el CI.

El parche de una imagen base llega así: Renovate sube el digest, el PR se mezcla con auto-merge, sale la release del lunes y el despliegue es automático.

Los workflows `release-auto.yml` y `verified-oci.yml` que hubo aquí se retiraron el 2026-12-13 sin llegar a usarse: nadie los llamaba. El `release-auto` no leía las etiquetas de los PRs y no podía empujar la rama de la release.
