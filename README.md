# reelmaker

AI music-driven reel editor: turn trip photos and clips into a 60-second vertical reel, cut to the beat of one song. **The AI directs, code edits.**

Status: M0, foundations. There is no product logic yet. Start with the [design pack](docs/README.md).

## Run it
You need Docker.

```sh
docker compose up --build --wait   # web on :3000, worker-api on :8000
```

## Develop
You need Node 26, pnpm 12, [uv](https://docs.astral.sh/uv/) and make. Database tests also need Docker and the Supabase CLI.

```sh
pnpm install                  # web dependencies, from pnpm-lock.yaml
cd services/worker && uv sync # worker environment, from uv.lock
make check                    # lint, types, tests, schema sync
make check-worker-docker      # worker checks inside Docker instead
make check-db                 # migrations and row-level security tests
```

| Path | What it is |
|---|---|
| `apps/web` | Next.js app |
| `services/worker` | Python worker: ingest, analysis, edit engine, rendering |
| `packages/schemas` | TypeScript types generated from the worker's Pydantic models |
| `supabase` | Migrations and row-level security tests |
| `docs` | Product, architecture, decisions and plans |
