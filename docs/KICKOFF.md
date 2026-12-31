# KICKOFF: first prompt for Claude Code (personal laptop)

## Before you paste
1. Create an empty git repo `reelmaker`. Copy this design pack into `docs/` (ADRs end up in `docs/adr/`). Move `CLAUDE.md` and `AGENTS.md` to the repo root.
2. Install Claude Code, then the plugins/tools: Matt Pocock skills, Superpowers, and **Graphify** (`uv tool install graphifyy && graphify install`).
3. Have ready (personal accounts): GitHub, Vercel, Supabase (free project for dev), Cloudflare (R2), Google Cloud project (Gemini paid API key + OAuth client for sign-in/Picker), Sentry, Resend. Modal is optional (for spike SP5).
4. Set up your **personal GitHub repo** per [GIT_WORKFLOW.md](GIT_WORKFLOW.md) §1: `gh auth login`, branch protection on `main`, copy `templates/` into `.github/`.
5. Put 20 photos + 10 clips from one of your own trips somewhere private for the M0 spikes (not in the repo).

## Prompt to paste
```
You are working on reelmaker, an AI music-driven reel editor (web app). The full design is in
docs/ (start with docs/README.md, then PRD, CONTEXT, ARCHITECTURE, EDIT_ENGINE, ERD, and docs/adr/).
CLAUDE.md has the rules. All decisions are recorded as ADRs. Don't re-litigate them; if
something looks wrong or contradictory, propose an ADR change and ask me.

Goal of this session: milestone M0 (docs/ROADMAP.md).

1. Read the design pack. Give me a 10-bullet summary and list any contradictions or gaps
   across documents. Wait for my answers.
2. Use domain-modeling to confirm docs/CONTEXT.md against ERD.md and EDIT_ENGINE.md, then
   codebase-design to confirm the ports (MediaSource, ModelProvider, Storage, Renderer) and
   the monorepo layout in ARCHITECTURE §4.
3. Scaffold the monorepo: apps/web (Next.js, TS strict), services/worker (uv, FastAPI,
   pytest, ruff, pyright), packages/schemas (Pydantic → JSON Schema → TS generation with a
   CI sync check), supabase/ (CLI, first migration from ERD.md with RLS), GitHub Actions CI
   (AI_PROVIDER=mock), Makefile `make check`. No product logic yet.
4. Set up Graphify: build the graph, install the git hook, add the local graphify MCP server
   to .mcp.json, commit graphify-out/GRAPH_REPORT.md and graph.json (ignore graph.html),
   add a CI step that rebuilds it.
5. Use Superpowers writing-plans to write docs/plans/M0-spikes.md (SP1–SP6 with explicit
   questions, success criteria, ≤ ₹200 spend, and which decision each result drives) and
   docs/plans/M1-walking-skeleton.md (slices with tests).
6. Commit the scaffold on a branch `chore/m0-scaffold` and open a PR (never push to main or
   merge; see GIT_WORKFLOW.md). Then stop and show me both plans before running anything
   that costs money.

Constraints: ₹3,000/month cap; tests never call paid AI; verify current model IDs, prices
and Google API rules on official pages before relying on them; ask before assuming any
threshold, price, model id, licence or UX copy.
```

## Later sessions
```
Continue reelmaker. Read CLAUDE.md, docs/ROADMAP.md, the latest docs/plans/*.md and
graphify-out/GRAPH_REPORT.md. Write or update the plan for milestone Mx with writing-plans,
show it to me, then execute slice by slice with TDD. Run the eval harness if AI/engine
changed, then /code-review and /security-review before merging.
```
