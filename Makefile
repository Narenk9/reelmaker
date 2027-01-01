.PHONY: check check-private check-licences check-licences-web check-licences-worker check-web check-worker check-worker-docker check-schemas check-db schemas graph up down

export AI_PROVIDER ?= mock

# uv supplies Python, so this works on Windows too.
PYTHON ?= uv run --no-project --python 3.12 python

check: check-private check-web check-worker check-schemas check-licences

# The repo is public: no media or secret files, now or in the history.
check-private:
	$(PYTHON) -m unittest discover -s scripts/tests
	$(PYTHON) scripts/check_private_files.py

# Needs the web and worker packages installed (check-web and check-worker do that).
check-licences: check-licences-web check-licences-worker

check-licences-web:
	pnpm -r licenses list --json > .licences.json
	$(PYTHON) scripts/check_licences.py web < .licences.json

check-licences-worker:
	cd services/worker && uv run python ../../scripts/check_licences.py worker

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

# Needs Docker. The queue tests run in the worker image, next to the database.
check-db:
	supabase db start
	supabase test db
	docker build --target check --tag reelmaker-worker-check services/worker
	docker run --rm --network supabase_network_reelmaker \
	  --env TEST_DATABASE_URL=postgresql://postgres:postgres@supabase_db_reelmaker:5432/postgres \
	  reelmaker-worker-check uv run --no-sync pytest tests/integration

graph:
	uv tool run --python 3.12 --from "graphifyy[mcp,sql]==0.9.139" python -m graphify update .

up:
	docker compose up --build --wait

down:
	docker compose down
