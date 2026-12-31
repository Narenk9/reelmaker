# DEV PROCESS

Coding tool: **Claude Code** (outside the project budget). One skill owner per phase ([ADR-0016](adr/0016-agent-context-graphify.md), [ADR-0018](adr/0018-dev-process.md)).

## 1. Skills by phase
| Phase | Skill | Source |
|---|---|---|
| Domain language | `domain-modeling` | Matt Pocock skills (github.com/mattpocock/skills) |
| Module boundaries | `codebase-design` | Matt Pocock |
| Unknowns / spikes | `research`, `prototype` | Matt Pocock |
| Plan per milestone | `writing-plans` | Superpowers (github.com/obra/superpowers) |
| Build | `subagent-driven-development` / `executing-plans` + `tdd` | Superpowers + Matt Pocock |
| Debug | `diagnosing-bugs` | Matt Pocock |
| Prompts and agent docs | `writing-for-agents` | Matt Pocock |
| Codebase knowledge graph | `/graphify` (+ CLI, MCP) | Graphify (github.com/Graphify-Labs/graphify) |
| Before merge | `/code-review`, `/simplify`, `/security-review` | Claude Code built-ins |

The Superpowers skill names were taken from its repo, so verify them after installing. Install plugins from the official repos or marketplaces on the personal machine.

## 2. Agent context: three layers
1. **Intent (hand-written):** `docs/PRD.md`, `docs/CONTEXT.md`, `docs/ARCHITECTURE.md`, `docs/EDIT_ENGINE.md`, `docs/adr/*`. Updated in the same PR as the change.
2. **Structure (generated, Graphify):** `graphify-out/graph.json` + `GRAPH_REPORT.md` (**committed**; `graph.html` ignored).
   - Setup: `uv tool install "graphifyy[mcp,sql]"` → `graphify install` → `/graphify .` → `graphify hook install` (rebuild on commit/checkout).
   - Code graph is built by tree-sitter **locally, no LLM, free**. Docs need an LLM pass (uses the Claude Code session).
   - **Local MCP server only** (`graphify-mcp` over `graphify-out/graph.json`) in `.mcp.json`. **Never use the hosted endpoint.**
   - CI rebuilds the graph and fails if the build fails.
3. **Entry points:** `CLAUDE.md` (Claude Code) and `AGENTS.md` (Codex/Cursor/others), with the same rules: read CONTEXT first, **query the graph before changing code** (`graphify query`, `graphify affected <file>`), follow the ADRs.

## 3. Workflow per milestone
Git/PR mechanics: see [GIT_WORKFLOW.md](GIT_WORKFLOW.md). The AI opens one PR per slice; you review and merge.

1. `writing-plans` → `docs/plans/Mx-*.md` (slices, tests, files).
2. Per slice: failing test → minimal code → refactor → `make check` (lint, types, tests, schema sync) → commit (conventional commits).
3. Milestone end: eval run (if AI or engine changed) → `/code-review` → `/security-review` → merge → tag → update ADRs and docs → graph rebuilt by the hook.

## 4. Tooling
- **Web:** Next.js (App Router) + TypeScript strict, Tailwind + shadcn/ui, TanStack Query, dnd-kit, Uppy, Supabase JS, Playwright, ESLint, Prettier. pnpm.
- **Worker:** Python 3.12, uv, FastAPI (worker-api), Pydantic v2, pytest + hypothesis, ruff, pyright (strict on `domain/` and `engine/`), ffmpeg (static build in the image), OpenCV, PySceneDetect, open_clip/transformers (SigLIP2), beat_this, allin1.
- **Schemas:** Pydantic → JSON Schema → `json-schema-to-typescript` into `packages/schemas`. CI sync check.
- **Infra:** one multi-stage Dockerfile each for the web app and the worker, bases pinned by digest, `compose.yaml` for local runs ([ADR-0023](adr/0023-isolated-environments.md)). Supabase CLI. GitHub Actions. Makefile tasks.

## 5. Rules (also in CLAUDE.md)
- No paid AI calls in tests (`AI_PROVIDER=mock|replay` in CI).
- The engine and solver are pure and deterministic. Every change gets a golden or property test.
- Every reel change goes through edit ops. No direct EDL mutation from the UI.
- Prompts are versioned files. A prompt or model change requires an eval run.
- RLS on every new table, plus a test that another user can't read it.
