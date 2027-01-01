# Graph Report - reel_maker  (2027-01-01)

## Corpus Check
- 103 files · ~28,688 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: (none) 13, .example 1, .csv 1)

## Summary
- 679 nodes · 809 edges · 57 communities (36 shown, 21 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS · INFERRED: 1 edges (avg confidence: 0.95)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b5827f1d`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- UX: screens and interactions (mobile-first)
- 20261231000000_initial_schema.sql
- with
- DEV PROCESS
- sp3-faces/run.py
- ADR-0006: Google sign-in with magic-link fallback; invite allow-list
- worker-api
- compilerOptions
- web/package.json
- Slices
- BUDGET (₹3,000/month cap; ~₹88/USD; researched 2026-12-30, verify)
- schemas/package.json
- ci.yml
- PRD: reelmaker v1
- updates
- package.json
- pull_request_template.md
- health.test.ts
- CLAUDE.md: reelmaker
- docs/README.md
- DEV_PROCESS.md
- 0024-choose-song-section-first.md
- main.py
- PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))
- ADR-0001: Standalone project; browser web app
- EVALUATION.md
- reelmaker: AI music-driven reel editor (design pack)
- ADR-0011: Editor = player + story strip + chat
- 0025-review-suggested-moments.md
- MEDIA_PIPELINE.md
- ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)
- reelmaker
- AGENTS.md: reelmaker (for Codex, Cursor, Gemini CLI and other agents)
- ADR-0017: Export and delivery
- rls.test.sql
- postcss.config.mjs
- pnpm-workspace.yaml
- supabase/README.md
- reelmaker-worker
- graphify
- docs/README.md
- test_purity.py
- GIT_WORKFLOW.md
- PRIVACY AND SECURITY ([ADR-0014](adr/0014-privacy-retention.md))
- GIT WORKFLOW: AI implements via PRs, you merge
- 0015-production-ready-definition.md

## God Nodes (most connected - your core abstractions)
1. `public.projects` - 17 edges
2. `compilerOptions` - 17 edges
3. `with` - 12 edges
4. `find_problems()` - 11 edges
5. `public.edit_versions` - 9 edges
6. `public.profiles` - 8 edges
7. `jobs` - 8 edges
8. `worker-api` - 8 edges
9. `Act` - 7 edges
10. `problem()` - 7 edges

## Surprising Connections (you probably didn't know these)
- `test_act_rejects_unknown_fields_such_as_timings()` --uses--> `Act`  [INFERRED]
  services/worker/tests/test_domain.py → services/worker/reelmaker_worker/domain/story_plan.py
- `test_act_rejects_a_share_outside_the_reel()` --calls--> `Act`  [EXTRACTED]
  services/worker/tests/test_domain.py → services/worker/reelmaker_worker/domain/story_plan.py
- `test_schema_export_is_deterministic_and_contains_every_model()` --calls--> `render()`  [EXTRACTED]
  services/worker/tests/test_domain.py → services/worker/reelmaker_worker/domain/export_schemas.py

## Import Cycles
- None detected.

## Communities (57 total, 21 thin omitted)

### Community 0 - "UX: screens and interactions (mobile-first)"
Cohesion: 0.07
Nodes (17): accepted(), both(), either(), term(), problem(), web_packages(), content_problem(), find_problems() (+9 more)

### Community 1 - "20261231000000_initial_schema.sql"
Cohesion: 0.13
Nodes (30): edit_versions_immutable, public.allowlist, public.app_settings, public.audio_sources, public.audit_log, public.chat_messages, public.cost_ledger, public.dead_letters (+22 more)

### Community 2 - "with"
Cohesion: 0.08
Nodes (38): runs-on, steps, timeout-minutes, runs-on, steps, timeout-minutes, runs-on, steps (+30 more)

### Community 3 - "DEV PROCESS"
Cohesion: 0.33
Nodes (6): 1. Skills by phase, 2. Agent context: three layers, 3. Workflow per milestone, 4. Tooling, 5. Rules (also in CLAUDE.md), DEV PROCESS

### Community 4 - "sp3-faces/run.py"
Cohesion: 0.18
Nodes (5): render(), Act, test_act_rejects_a_share_outside_the_reel(), test_act_rejects_unknown_fields_such_as_timings(), test_schema_export_is_deterministic_and_contains_every_model()

### Community 6 - "ADR-0006: Google sign-in with magic-link fallback; invite allow-list"
Cohesion: 0.17
Nodes (9): ADR-0006: Google sign-in with magic-link fallback; invite allow-list, Consequences, Decision, ADR-0014: Privacy by design and retention, Consequences, Decision, ADR-0022: Privacy basics in M1; editing ends with the media; email invites only, Consequences (+1 more)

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
Cohesion: 0.06
Nodes (31): ADR-0020: Cluster faces and resolve places before the AI call, Consequences, Context, Decision, ERD: Supabase Postgres schema, Invariants, RLS policies (summary), 10. Retention and deletion (+23 more)

### Community 11 - "BUDGET (₹3,000/month cap; ~₹88/USD; researched 2026-12-30, verify)"
Cohesion: 0.13
Nodes (12): ADR-0003: Budget ₹3,000/month, enforced, Consequences, Context, Decision, ADR-0021: ₹3,000 covers all spend; ₹700 AI cap, Consequences, Decision, 1. Monthly cost at 30 reels/month (after launch) (+4 more)

### Community 12 - "schemas/package.json"
Cohesion: 0.14
Nodes (12): devDependencies, json-schema-to-typescript@16.0.0, exports, name, private, scripts, generate, type (+4 more)

### Community 13 - "ci.yml"
Cohesion: 0.14
Nodes (13): concurrency, cancel-in-progress, group, env, AI_PROVIDER, name, on, pull_request (+5 more)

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
Cohesion: 0.20
Nodes (9): AI / engine / prompt changes, Changes, Cost impact, Docs, In plain words, Screenshots / video (UI changes), Security & privacy checklist, Tests (+1 more)

### Community 20 - "health.test.ts"
Cohesion: 0.47
Nodes (3): GET(), Act, ReelmakerSchemas

### Community 21 - "CLAUDE.md: reelmaker"
Cohesion: 0.25
Nodes (7): Architecture rules, Before you change anything, CLAUDE.md: reelmaker, Commands (target), Git and GitHub (see docs/GIT_WORKFLOW.md), Safety and cost, Skills

### Community 22 - "docs/README.md"
Cohesion: 0.50
Nodes (3): ADR-0002: Owner + invited friends; production-ready portfolio project, Consequences, Decision

### Community 24 - "DEV_PROCESS.md"
Cohesion: 0.17
Nodes (8): ADR-0016: Agent context = intent docs + Graphify graph + CLAUDE.md/AGENTS.md, Consequences, Decision, ADR-0018: Development process, Decision, ADR-0023: Isolated environments, lockfiles and containers, Consequences, Decision

### Community 25 - "0024-choose-song-section-first.md"
Cohesion: 0.05
Nodes (37): ADR-0007: Three music modes, one pipeline; library default; no manual BPM, Consequences, Context, Decision, ADR-0024: The user can choose the song section before the reel is made, Consequences, Context, Decision (+29 more)

### Community 28 - "PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))"
Cohesion: 0.29
Nodes (7): 1. Reliability, 2. Observability, 3. Testing, 4. Delivery, 5. Operations, 6. UX quality bar, PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))

### Community 32 - "ADR-0001: Standalone project; browser web app"
Cohesion: 0.40
Nodes (4): ADR-0001: Standalone project; browser web app, Consequences, Context, Decision

### Community 33 - "EVALUATION.md"
Cohesion: 0.40
Nodes (5): 1. Quality metrics (targets; finalise thresholds after M0), 2. Golden set, 3. When to run, 4. Portfolio evidence, EVALUATION

### Community 34 - "reelmaker: AI music-driven reel editor (design pack)"
Cohesion: 0.40
Nodes (5): Note on prices, models and APIs, Read in this order, reelmaker: AI music-driven reel editor (design pack), Stack at a glance, The product in 30 seconds

### Community 37 - "ADR-0011: Editor = player + story strip + chat"
Cohesion: 0.50
Nodes (3): ADR-0011: Editor = player + story strip + chat, Consequences, Decision

### Community 38 - "0025-review-suggested-moments.md"
Cohesion: 0.10
Nodes (17): ADR-0004: Fast first cut + chat refinement + optional director's notes, Consequences, Decision, ADR-0025: A quick review of the AI's suggested moments before the first cut, Consequences, Context, Decision, Consequences (+9 more)

### Community 39 - "MEDIA_PIPELINE.md"
Cohesion: 0.06
Nodes (25): ADR-0005: Media sources: device, then Google Drive, then Google Photos, Consequences, Decision, ADR-0012: Input limits and speed targets, Decision, ADR-0013: Five-part brief and a small v1 visual vocabulary, Consequences, Decision (+17 more)

### Community 40 - "ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)"
Cohesion: 0.06
Nodes (32): ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness, Consequences, Decision, 1. Roles, 2. Adapter, 3. Prompts, 4. Privacy rules for AI calls, 5. Evaluation harness (`evals/`) (+24 more)

### Community 41 - "reelmaker"
Cohesion: 0.50
Nodes (3): Develop, reelmaker, Run it

### Community 64 - "graphify"
Cohesion: 0.50
Nodes (3): GRAPHIFY_QUERY_LOG_DISABLE, uv, graphify

### Community 67 - "test_purity.py"
Cohesion: 0.33
Nodes (5): Consequences, Licence, Method, Results, SP3 findings: faces (2026-12-31)

### Community 69 - "GIT_WORKFLOW.md"
Cohesion: 0.18
Nodes (8): ADR-0019: Public GitHub repo, Consequences, Context, Decision, Before you paste, KICKOFF: first prompt for Claude Code (personal laptop), Later sessions, Prompt to paste

### Community 70 - "PRIVACY AND SECURITY ([ADR-0014](adr/0014-privacy-retention.md))"
Cohesion: 0.07
Nodes (26): ADR-0008: Hybrid: AI directs meaning, code edits timing, Consequences, Decision, ADR-0009: Next.js + Supabase + R2 + Python workers, Consequences, Decision, ADR-0027: Workers run on Modal, Consequences (+18 more)

### Community 76 - "GIT WORKFLOW: AI implements via PRs, you merge"
Cohesion: 0.25
Nodes (8): 1. One-time setup (new laptop, ~30 min), 2. AI permissions (mirrored in CLAUDE.md and AGENTS.md), 3. Branches, commits, PRs, 4. The loop, 5. Review checklist (you), 6. Releases, 7. Cadence (typical), GIT WORKFLOW: AI implements via PRs, you merge

## Knowledge Gaps
- **3 isolated node(s):** `reelmaker-worker`, `GRAPHIFY_QUERY_LOG_DISABLE`, `uv`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 392 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **21 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **What connects `reelmaker-worker`, `GRAPHIFY_QUERY_LOG_DISABLE`, `uv` to the rest of the system?**
  _3 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `UX: screens and interactions (mobile-first)` be split into smaller, more focused modules?**
  _Cohesion score 0.07183673469387755 - nodes in this community are weakly interconnected._
- **Should `20261231000000_initial_schema.sql` be split into smaller, more focused modules?**
  _Cohesion score 0.1265597147950089 - nodes in this community are weakly interconnected._
- **Should `with` be split into smaller, more focused modules?**
  _Cohesion score 0.07823613086770982 - nodes in this community are weakly interconnected._
- **Should `worker-api` be split into smaller, more focused modules?**
  _Cohesion score 0.09523809523809523 - nodes in this community are weakly interconnected._
- **Should `compilerOptions` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._
- **Should `web/package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.05550416281221091 - nodes in this community are weakly interconnected._