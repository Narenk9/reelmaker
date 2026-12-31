# ADR-0023: Isolated environments, lockfiles and containers
Status: Accepted (2026-12-31)

## Decision
- Each language has its own environment and lockfile: `services/worker/.venv` with `uv.lock`, and pnpm with `pnpm-lock.yaml`. CI installs from lockfiles only.
- The web app and the worker each have one multi-stage Dockerfile: base images pinned by digest, non-root user, health check, no secrets in the image. `compose.yaml` runs both locally with a read-only filesystem and no extra privileges.
- Supabase runs in the containers its own CLI manages.
- `docker build --target check services/worker` runs every worker check, so a machine that can't run the local Python environment needs only Docker.
## Consequences
The container tested in CI is the one Cloud Run or Modal will run. Local database tests and containers need Docker.
