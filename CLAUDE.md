# CLAUDE.md: reelmaker

AI music-driven reel editor: a web app that turns trip photos/clips into a 60s 9:16 reel cut to one song. **The AI directs, code edits.** The design pack is in `docs/`; start at `docs/README.md`.

## Before you change anything
1. Read `docs/CONTEXT.md` and use its terms exactly.
2. **Query the knowledge graph** before editing code: `graphify query "<question>"`, `graphify affected <path>`, `graphify callers <symbol>` (or the `graphify` MCP tools). Read `graphify-out/GRAPH_REPORT.md` for orientation.
3. Check `docs/adr/`. **Do not silently change a decision.** Propose a new or superseding ADR and ask the owner.
4. Ask instead of assuming thresholds, prices, model IDs, licences or UX copy. Verify current model IDs and prices on official pages.

## Architecture rules
- `services/worker/reelmaker_worker/domain` and `engine/` are **pure and deterministic** (no IO). Every change gets a golden-EDL or property test.
- **Every reel change is an edit op** → new immutable `edit_versions` row. The UI never mutates an EDL directly.
- LLMs output **typed Pydantic schemas** only (StoryPlan, MediaAnalysis, RefineResult…). Validate. Never let an LLM produce timings.
- All AI calls go through `ModelProvider`; check cap + kill switch; write `cost_ledger`.
- Analyses are cached by checksum; refinements never re-analyse media.
- Jobs are idempotent (`idempotency_key`), retried with backoff, and dead-lettered.
- **RLS on every table**, with a test proving another user can't read it. Service role only in workers.
- R2 is private: presigned URLs only. Strip EXIF/GPS before any AI call. Never persist Google OAuth tokens.
- Schemas: Pydantic is the source of truth → JSON Schema → TS in `packages/schemas` (CI sync check).

## Safety and cost
- Tests and CI never call paid AI (`AI_PROVIDER=mock|replay`). Real AI only in staging/prod or explicit eval runs.
- Never commit secrets or golden-set media.
- Prompt or model change ⇒ run the eval harness (`evals/`) and report the metrics.

## Commands (target)
- Web: `pnpm --filter web dev | test | lint | typecheck | e2e`
- Worker: `uv run pytest`, `uv run ruff check .`, `uv run pyright`
- All: `make check` · Graph: `graphify . --update` (the hook does this on commit)

## Skills
- Plan: Superpowers `writing-plans`. Build: `executing-plans` / `subagent-driven-development` + `tdd`.
- Design: `domain-modeling`, `codebase-design`. Unknowns: `research`, `prototype` (throwaway in `spikes/`).
- Prompts/agent docs: `writing-for-agents`. Before merge: `/code-review`, `/simplify`, `/security-review`.

## Git and GitHub (see docs/GIT_WORKFLOW.md)
- You MAY: create branches (`feat/m<N>-<slug>`, `fix/…`, `docs/…`), commit (Conventional Commits), push your branches, open/update PRs using `.github/pull_request_template.md`, reply to review comments, fix CI on the same branch.
- You must NEVER: push to `main`, merge any PR, enable auto-merge, force-push shared branches, change branch protection/repo settings/secrets/Actions permissions, add collaborators, or commit secrets or real user media.
- One PR = one roadmap slice (≈ ≤ 400 changed lines excluding generated files). Update the plan checkbox, CONTEXT/ADRs and graphify-out in the same PR.
- Before asking the owner to merge a code PR: run a code review, fix real problems, and give a short plain-language summary of the changes and remaining risks.
- Before opening a PR: `make check` passes. Attach eval metrics if AI/engine/prompt changed.
