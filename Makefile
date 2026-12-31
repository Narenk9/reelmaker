.PHONY: check check-web check-worker check-worker-docker check-schemas check-db schemas graph up down

export AI_PROVIDER ?= mock

check: check-web check-worker check-schemas

check-web:
	pnpm install --frozen-lockfile
	pnpm format:check
	pnpm --filter web lint
	pnpm --filter web typecheck
	pnpm --filter web test

check-worker:
	cd services/worker && uv sync --locked && uv run ruff check . && uv run ruff format --check . && uv run pyright && uv run pytest

# Same checks inside Docker, for machines that can't run the local Python environment.
check-worker-docker:
	docker build --target check services/worker

schemas:
	cd services/worker && uv run python -m reelmaker_worker.domain.export_schemas ../../packages/schemas/schema/reelmaker.schema.json
	pnpm --filter @reelmaker/schemas generate

check-schemas: schemas
	git diff --exit-code -- packages/schemas

# Needs Docker.
check-db:
	supabase db start
	supabase test db

graph:
	uv tool run --python 3.12 --from "graphifyy[mcp,sql]==0.9.139" python -m graphify update .

up:
	docker compose up --build --wait

down:
	docker compose down
