# Graph Report - reel_maker  (2026-12-31)

## Corpus Check
- 90 files · ~23,173 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 14 file(s) not represented in the graph (top: (none) 12, .example 1, .jsonc 1)

## Summary
- 574 nodes · 647 edges · 65 communities (44 shown, 21 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS · INFERRED: 1 edges (avg confidence: 0.95)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `af4e6167`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- UX.md
- 20261231000000_initial_schema.sql
- with
- AI MODELS
- test_domain.py
- ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)
- PRIVACY_SECURITY.md
- worker-api
- compilerOptions
- web/package.json
- Slices
- BUDGET (₹3,000/month cap; ~₹88/USD; researched 2026-12-30, verify)
- schemas/package.json
- ci.yml
- M0 spikes plan
- ARCHITECTURE
- PRD: reelmaker v1
- updates
- package.json
- pull_request_template.md
- health.test.ts
- CLAUDE.md: reelmaker
- docs/README.md
- EDIT ENGINE: AI director, code editor
- GIT WORKFLOW: AI implements via PRs, you merge
- RESOURCES (verify licences and activity before depending)
- main.py
- MEDIA PIPELINE
- PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))
- DEV PROCESS
- MUSIC
- ADR-0007: Three music modes, one pipeline; library default; no manual BPM
- ADR-0001: Standalone project; browser web app
- EVALUATION
- reelmaker: AI music-driven reel editor (design pack)
- ADR-0002: Owner + invited friends; production-ready portfolio project
- ADR-0004: Fast first cut + chat refinement + optional director's notes
- ADR-0011: Editor = player + story strip + chat
- ADR-0016: Agent context = intent docs + Graphify graph + CLAUDE.md/AGENTS.md
- ADR-0023: Isolated environments, lockfiles and containers
- KICKOFF: first prompt for Claude Code (personal laptop)
- reelmaker
- AGENTS.md: reelmaker (for Codex, Cursor, Gemini CLI and other agents)
- ADR-0012: Input limits and speed targets
- ADR-0017: Export and delivery
- 0018-dev-process.md
- rls.test.sql
- postcss.config.mjs
- pnpm-workspace.yaml
- supabase/README.md
- reelmaker-worker
- ADR-0005: Media sources: device, then Google Drive, then Google Photos
- ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness
- graphify

## God Nodes (most connected - your core abstractions)
1. `public.projects` - 17 edges
2. `compilerOptions` - 17 edges
3. `with` - 10 edges
4. `public.edit_versions` - 9 edges
5. `public.profiles` - 8 edges
6. `worker-api` - 8 edges
7. `Act` - 7 edges
8. `public.reject_edit_version_update()` - 7 edges
9. `jobs` - 7 edges
10. `web` - 7 edges

## Surprising Connections (you probably didn't know these)
- `test_act_rejects_unknown_fields_such_as_timings()` --uses--> `Act`  [INFERRED]
  services/worker/tests/test_domain.py → services/worker/reelmaker_worker/domain/story_plan.py
- `test_act_rejects_a_share_outside_the_reel()` --calls--> `Act`  [EXTRACTED]
  services/worker/tests/test_domain.py → services/worker/reelmaker_worker/domain/story_plan.py
- `test_schema_export_is_deterministic_and_contains_every_model()` --calls--> `render()`  [EXTRACTED]
  services/worker/tests/test_domain.py → services/worker/reelmaker_worker/domain/export_schemas.py

## Import Cycles
- None detected.

## Communities (65 total, 21 thin omitted)

### Community 0 - "UX.md"
Cohesion: 0.22
Nodes (7): ADR-0013: Five-part brief and a small v1 visual vocabulary, Consequences, Decision, Interaction rules, Screens, UX: screens and interactions (mobile-first), Visual vocabulary (v1, [ADR-0013](adr/0013-visual-vocabulary.md))

### Community 1 - "20261231000000_initial_schema.sql"
Cohesion: 0.13
Nodes (30): edit_versions_immutable, public.allowlist, public.app_settings, public.audio_sources, public.audit_log, public.chat_messages, public.cost_ledger, public.dead_letters (+22 more)

### Community 2 - "with"
Cohesion: 0.09
Nodes (33): runs-on, steps, timeout-minutes, runs-on, steps, timeout-minutes, runs-on, steps (+25 more)

### Community 3 - "AI MODELS"
Cohesion: 0.29
Nodes (7): 1. Roles, 2. Adapter, 3. Prompts, 4. Privacy rules for AI calls, 5. Evaluation harness (`evals/`), 6. Risks, AI MODELS

### Community 4 - "test_domain.py"
Cohesion: 0.12
Nodes (7): render(), Act, test_act_rejects_a_share_outside_the_reel(), test_act_rejects_unknown_fields_such_as_timings(), test_schema_export_is_deterministic_and_contains_every_model(), imported_modules(), test_domain_and_engine_import_nothing_impure()

### Community 5 - "ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)"
Cohesion: 0.08
Nodes (18): ADR-0008: Hybrid: AI directs meaning, code edits timing, Consequences, Decision, ADR-0009: Next.js + Supabase + R2 + Python workers, Consequences, Decision, ERD: Supabase Postgres schema, Invariants (+10 more)

### Community 6 - "PRIVACY_SECURITY.md"
Cohesion: 0.09
Nodes (18): ADR-0006: Google sign-in with magic-link fallback; invite allow-list, Consequences, Decision, ADR-0014: Privacy by design and retention, Consequences, Decision, ADR-0020: Cluster faces and resolve places before the AI call, Consequences (+10 more)

### Community 7 - "worker-api"
Cohesion: 0.10
Nodes (21): context, dockerfile, target, AI_PROVIDER, name, services, web, worker-api (+13 more)

### Community 8 - "compilerOptions"
Cohesion: 0.10
Nodes (19): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+11 more)

### Community 9 - "web/package.json"
Cohesion: 0.06
Nodes (40): config, nextConfig, dependencies, next@16.5.3, react@19.3.1, react-dom@19.3.1, @reelmaker/schemas@workspace:*, devDependencies (+32 more)

### Community 10 - "Slices"
Cohesion: 0.11
Nodes (19): 10. Retention and deletion, 11. Staging and observability, 12. End-to-end test, 1. Invite-only sign-in, 2. Projects and consent, 3. Device upload, 4. Job queue, 5. Ingest (+11 more)

### Community 11 - "BUDGET (₹3,000/month cap; ~₹88/USD; researched 2026-12-30, verify)"
Cohesion: 0.13
Nodes (12): ADR-0003: Budget ₹3,000/month, enforced, Consequences, Context, Decision, ADR-0021: ₹3,000 covers all spend; ₹700 AI cap, Consequences, Decision, 1. Monthly cost at 30 reels/month (after launch) (+4 more)

### Community 12 - "schemas/package.json"
Cohesion: 0.14
Nodes (12): devDependencies, json-schema-to-typescript@16.0.0, exports, name, private, scripts, generate, type (+4 more)

### Community 13 - "ci.yml"
Cohesion: 0.14
Nodes (13): concurrency, cancel-in-progress, group, env, AI_PROVIDER, name, on, pull_request (+5 more)

### Community 14 - "M0 spikes plan"
Cohesion: 0.15
Nodes (13): Budget, Done when, Global constraints, M0 spikes plan, Order, SP1: Gemini understanding, SP2: Music, SP3: Faces (+5 more)

### Community 15 - "ARCHITECTURE"
Cohesion: 0.17
Nodes (12): 1. Principles, 2. Components and deployment, 3.1 Upload → analysis → director's notes, 3.2 First cut, 3.3 Refinement, 3.4 Export, 3. Key flows, 4. Repository layout (monorepo) (+4 more)

### Community 16 - "PRD: reelmaker v1"
Cohesion: 0.17
Nodes (12): 1. Vision, 2. Goals (in order), 3. Users, 4. Scope (v1), 5. User stories, 6. Functional requirements, 7. Non-functional requirements, 8. Definition of done (v1) (+4 more)

### Community 17 - "updates"
Cohesion: 0.18
Nodes (10): minor-and-patch, update-types, interval, updates, directories, directory, groups, package-ecosystem (+2 more)

### Community 18 - "package.json"
Cohesion: 0.20
Nodes (10): devDependencies, prettier@3.10.3, engines, node, name, packageManager, private, scripts (+2 more)

### Community 19 - "pull_request_template.md"
Cohesion: 0.22
Nodes (8): AI / engine / prompt changes, Changes, Cost impact, Docs, Screenshots / video (UI changes), Security & privacy checklist, Tests, What & why

### Community 20 - "health.test.ts"
Cohesion: 0.47
Nodes (3): GET(), Act, ReelmakerSchemas

### Community 21 - "CLAUDE.md: reelmaker"
Cohesion: 0.25
Nodes (7): Architecture rules, Before you change anything, CLAUDE.md: reelmaker, Commands (target), Git and GitHub (see docs/GIT_WORKFLOW.md), Safety and cost, Skills

### Community 22 - "docs/README.md"
Cohesion: 0.19
Nodes (4): ADR-0015: Definition of production-ready, Decision, CONTEXT: glossary, RISKS

### Community 23 - "EDIT ENGINE: AI director, code editor"
Cohesion: 0.25
Nodes (7): 1. Inputs, 2. Solver steps, 3. EDL (output), schema `edl@1`, 4. Edit operations (refinement vocabulary), 5. Refinement LLM contract, 6. Tests, EDIT ENGINE: AI director, code editor

### Community 24 - "GIT WORKFLOW: AI implements via PRs, you merge"
Cohesion: 0.14
Nodes (12): ADR-0019: Public GitHub repo, Consequences, Context, Decision, 1. One-time setup (new laptop, ~30 min), 2. AI permissions (mirrored in CLAUDE.md and AGENTS.md), 3. Branches, commits, PRs, 4. The loop (+4 more)

### Community 25 - "RESOURCES (verify licences and activity before depending)"
Cohesion: 0.25
Nodes (7): AI, Dev methodology and agent context, Infrastructure, Music and editing references, Music licensing, RESOURCES (verify licences and activity before depending), Vision models (CPU)

### Community 27 - "MEDIA PIPELINE"
Cohesion: 0.29
Nodes (7): 1. Sources ([ADR-0005](adr/0005-media-sources.md)), 2. Limits and formats, 3. Ingest job (per item), 4. Analysis, 5. Rendering ([ADR-0013](adr/0013-visual-vocabulary.md)), 6. Performance budget (100 files, ~2 GB), MEDIA PIPELINE

### Community 28 - "PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))"
Cohesion: 0.29
Nodes (7): 1. Reliability, 2. Observability, 3. Testing, 4. Delivery, 5. Operations, 6. UX quality bar, PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))

### Community 29 - "DEV PROCESS"
Cohesion: 0.33
Nodes (6): 1. Skills by phase, 2. Agent context: three layers, 3. Workflow per milestone, 4. Tooling, 5. Rules (also in CLAUDE.md), DEV PROCESS

### Community 30 - "MUSIC"
Cohesion: 0.33
Nodes (6): 1. Facts that shaped the design (researched 2026-12-30; Instagram points partly from blogs, verify), 2. Three modes, one pipeline ([ADR-0007](adr/0007-music-modes.md)), 3. Library catalogue, 4. Analysis, 5. Handling uploaded audio (B and C), MUSIC

### Community 31 - "ADR-0007: Three music modes, one pipeline; library default; no manual BPM"
Cohesion: 0.40
Nodes (4): ADR-0007: Three music modes, one pipeline; library default; no manual BPM, Consequences, Context, Decision

### Community 32 - "ADR-0001: Standalone project; browser web app"
Cohesion: 0.40
Nodes (4): ADR-0001: Standalone project; browser web app, Consequences, Context, Decision

### Community 33 - "EVALUATION"
Cohesion: 0.40
Nodes (5): 1. Quality metrics (targets; finalise thresholds after M0), 2. Golden set, 3. When to run, 4. Portfolio evidence, EVALUATION

### Community 34 - "reelmaker: AI music-driven reel editor (design pack)"
Cohesion: 0.40
Nodes (5): Note on prices, models and APIs, Read in this order, reelmaker: AI music-driven reel editor (design pack), Stack at a glance, The product in 30 seconds

### Community 35 - "ADR-0002: Owner + invited friends; production-ready portfolio project"
Cohesion: 0.50
Nodes (3): ADR-0002: Owner + invited friends; production-ready portfolio project, Consequences, Decision

### Community 36 - "ADR-0004: Fast first cut + chat refinement + optional director's notes"
Cohesion: 0.50
Nodes (3): ADR-0004: Fast first cut + chat refinement + optional director's notes, Consequences, Decision

### Community 37 - "ADR-0011: Editor = player + story strip + chat"
Cohesion: 0.50
Nodes (3): ADR-0011: Editor = player + story strip + chat, Consequences, Decision

### Community 38 - "ADR-0016: Agent context = intent docs + Graphify graph + CLAUDE.md/AGENTS.md"
Cohesion: 0.50
Nodes (3): ADR-0016: Agent context = intent docs + Graphify graph + CLAUDE.md/AGENTS.md, Consequences, Decision

### Community 39 - "ADR-0023: Isolated environments, lockfiles and containers"
Cohesion: 0.50
Nodes (3): ADR-0023: Isolated environments, lockfiles and containers, Consequences, Decision

### Community 40 - "KICKOFF: first prompt for Claude Code (personal laptop)"
Cohesion: 0.50
Nodes (4): Before you paste, KICKOFF: first prompt for Claude Code (personal laptop), Later sessions, Prompt to paste

### Community 41 - "reelmaker"
Cohesion: 0.50
Nodes (3): Develop, reelmaker, Run it

### Community 62 - "ADR-0005: Media sources: device, then Google Drive, then Google Photos"
Cohesion: 0.50
Nodes (3): ADR-0005: Media sources: device, then Google Drive, then Google Photos, Consequences, Decision

### Community 63 - "ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness"
Cohesion: 0.50
Nodes (3): ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness, Consequences, Decision

### Community 64 - "graphify"
Cohesion: 0.50
Nodes (3): GRAPHIFY_QUERY_LOG_DISABLE, uv, graphify

## Knowledge Gaps
- **3 isolated node(s):** `uv`, `GRAPHIFY_QUERY_LOG_DISABLE`, `reelmaker-worker`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 345 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **21 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `M1 walking skeleton implementation plan` connect `Slices` to `ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._
- **What connects `uv`, `GRAPHIFY_QUERY_LOG_DISABLE`, `reelmaker-worker` to the rest of the system?**
  _3 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `20261231000000_initial_schema.sql` be split into smaller, more focused modules?**
  _Cohesion score 0.1265597147950089 - nodes in this community are weakly interconnected._
- **Why does `M0 spikes plan` connect `M0 spikes plan` to `ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Should `with` be split into smaller, more focused modules?**
  _Cohesion score 0.08901515151515152 - nodes in this community are weakly interconnected._
- **Should `test_domain.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12307692307692308 - nodes in this community are weakly interconnected._
- **Should `ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)` be split into smaller, more focused modules?**
  _Cohesion score 0.08333333333333333 - nodes in this community are weakly interconnected._