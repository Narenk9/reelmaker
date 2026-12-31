# AGENTS.md: reelmaker (for Codex, Cursor, Gemini CLI and other agents)

The rules are identical to `CLAUDE.md`. Summary:

1. Read `docs/README.md` → `docs/CONTEXT.md` (use its terms) → `docs/ARCHITECTURE.md` → `docs/EDIT_ENGINE.md` → `docs/adr/`.
2. Query the **Graphify** knowledge graph before editing code: `graphify query`, `graphify affected <path>`, `graphify explain <symbol>`, or the local MCP server configured in `.mcp.json`. Orientation: `graphify-out/GRAPH_REPORT.md`.
3. Don't change recorded decisions without proposing an ADR.
4. The domain and engine are pure and deterministic, with tests. Reel changes = typed edit ops = new versions. LLMs output typed schemas only.
5. No paid AI calls in tests. RLS on every table. Private storage with presigned URLs. Strip EXIF before AI calls. Never persist OAuth tokens. No secrets in git.
6. A prompt or model change requires an eval-harness run.

## Git and GitHub (see docs/GIT_WORKFLOW.md)
- You MAY: create branches (`feat/m<N>-<slug>`, `fix/…`, `docs/…`), commit (Conventional Commits), push your branches, open/update PRs using `.github/pull_request_template.md`, reply to review comments, fix CI on the same branch.
- You must NEVER: push to `main`, merge any PR, enable auto-merge, force-push shared branches, change branch protection/repo settings/secrets/Actions permissions, add collaborators, or commit secrets or real user media.
- One PR = one roadmap slice (≈ ≤ 400 changed lines excluding generated files). Update the plan checkbox, CONTEXT/ADRs and graphify-out in the same PR.
- Before asking the owner to merge a code PR: run a code review, fix real problems, and give a short plain-language summary of the changes and remaining risks.
- Before opening a PR: `make check` passes. Attach eval metrics if AI/engine/prompt changed.
