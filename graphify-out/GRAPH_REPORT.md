# Graph Report - reel_maker  (2027-01-01)

## Corpus Check
- 118 files · ~32,229 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: (none) 12, .example 1, .csv 1)

## Summary
- 746 nodes · 943 edges · 84 communities (65 shown, 19 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS · INFERRED: 1 edges (avg confidence: 0.95)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `fe17f639`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- UX: screens and interactions (mobile-first)
- 20261231000000_initial_schema.sql
- with
- ARCHITECTURE
- sp3-faces/run.py
- ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)
- ADR-0006: Google sign-in with magic-link fallback; invite allow-list
- worker-api
- compilerOptions
- web/package.json
- Slices
- BUDGET (₹3,000/month cap; ~₹88/USD; researched 2026-12-30, verify)
- schemas/package.json
- ci.yml
- M1-walking-skeleton.md
- AI MODELS
- PRD: reelmaker v1
- updates
- package.json
- pull_request_template.md
- health.test.ts
- CLAUDE.md: reelmaker
- docs/README.md
- EDIT ENGINE: AI director, code editor
- DEV_PROCESS.md
- ADR-0026: Our own section finder replaces All-In-One
- main.py
- MEDIA PIPELINE
- PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))
- RESOURCES (verify licences and activity before depending)
- ADR-0029: A shorter reel when the media can't fill 60 seconds
- MUSIC
- ADR-0001: Standalone project; browser web app
- EVALUATION.md
- reelmaker: AI music-driven reel editor (design pack)
- ADR-0020: Cluster faces and resolve places before the AI call
- PRIVACY AND SECURITY ([ADR-0014](adr/0014-privacy-retention.md))
- ADR-0011: Editor = player + story strip + chat
- SP1 findings: Gemini understanding (2026-12-31)
- SP4 findings: smart crop and render (2026-12-31)
- M0 spikes plan
- reelmaker
- AGENTS.md: reelmaker (for Codex, Cursor, Gemini CLI and other agents)
- SP2 findings: music (2026-12-31)
- ADR-0017: Export and delivery
- SP6 findings: uploads from a phone (2027-01-01)
- rls.test.sql
- postcss.config.mjs
- actions.ts
- pnpm-workspace.yaml
- Supabase
- reelmaker-worker
- ADR-0004: Fast first cut + chat refinement + optional director's notes
- MEDIA_PIPELINE.md
- graphify
- docs/README.md
- ADR-0007: Three music modes, one pipeline; library default; no manual BPM
- test_purity.py
- ARCHITECTURE.md
- ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness
- ARCHITECTURE.md
- ADR-0024: The user can choose the song section before the reel is made
- ADR-0025: A quick review of the AI's suggested moments before the first cut
- UX: screens and interactions (mobile-first)
- dependencies
- ADR-0008: Hybrid: AI directs meaning, code edits timing
- GIT WORKFLOW: AI implements via PRs, you merge
- vitest
- scripts
- ADR-0019: Public GitHub repo
- eslint-config-next
- SP5 findings: worker hosting (2026-12-31)

## God Nodes (most connected - your core abstractions)
1. `public.projects` - 18 edges
2. `compilerOptions` - 17 edges
3. `with` - 12 edges
4. `createClient()` - 11 edges
5. `find_problems()` - 11 edges
6. `public.profiles` - 11 edges
7. `next` - 9 edges
8. `web` - 9 edges
9. `public.edit_versions` - 9 edges
10. `jobs` - 8 edges

## Surprising Connections (you probably didn't know these)
- `Home()` --calls--> `createClient()`  [EXTRACTED]
  apps/web/src/app/page.tsx → apps/web/src/lib/supabase/server.ts
- `test_act_rejects_unknown_fields_such_as_timings()` --uses--> `Act`  [INFERRED]
  services/worker/tests/test_domain.py → services/worker/reelmaker_worker/domain/story_plan.py
- `public.is_admin()` --reads_from--> `public.profiles`  [EXTRACTED]
  supabase/migrations/20270101000000_auth.sql → supabase/migrations/20261231000000_initial_schema.sql
- `public.hook_require_invite()` --reads_from--> `public.allowlist`  [EXTRACTED]
  supabase/migrations/20270101000000_auth.sql → supabase/migrations/20261231000000_initial_schema.sql
- `public.is_project_owner()` --reads_from--> `public.projects`  [EXTRACTED]
  supabase/migrations/20270101000000_auth.sql → supabase/migrations/20261231000000_initial_schema.sql

## Import Cycles
- None detected.

## Communities (84 total, 19 thin omitted)

### Community 0 - "UX: screens and interactions (mobile-first)"
Cohesion: 0.09
Nodes (15): accepted(), both(), either(), term(), problem(), web_packages(), content_problem(), find_problems() (+7 more)

### Community 1 - "20261231000000_initial_schema.sql"
Cohesion: 0.09
Nodes (39): edit_versions_immutable, public.allowlist, public.app_settings, public.audio_sources, public.audit_log, public.chat_messages, public.cost_ledger, public.dead_letters (+31 more)

### Community 2 - "with"
Cohesion: 0.08
Nodes (38): runs-on, steps, timeout-minutes, runs-on, steps, timeout-minutes, runs-on, steps (+30 more)

### Community 3 - "ARCHITECTURE"
Cohesion: 0.17
Nodes (12): 1. Principles, 2. Components and deployment, 3.1 Upload → analysis → director's notes, 3.2 First cut, 3.3 Refinement, 3.4 Export, 3. Key flows, 4. Repository layout (monorepo) (+4 more)

### Community 4 - "sp3-faces/run.py"
Cohesion: 0.12
Nodes (7): render(), Act, test_act_rejects_a_share_outside_the_reel(), test_act_rejects_unknown_fields_such_as_timings(), test_schema_export_is_deterministic_and_contains_every_model(), imported_modules(), test_domain_and_engine_import_nothing_impure()

### Community 5 - "ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)"
Cohesion: 0.22
Nodes (9): Later (not v1), M0: Foundations + spikes (~2 weeks), M1: Walking skeleton (~2–3 weeks), M2: The AI director (~3–4 weeks), M3: Refinement (~3 weeks), M4: Polish + music modes (~3 weeks), M5: Import sources (~2 weeks), M6: Production hardening + launch (~2–3 weeks) (+1 more)

### Community 6 - "ADR-0006: Google sign-in with magic-link fallback; invite allow-list"
Cohesion: 0.17
Nodes (9): ADR-0006: Google sign-in with magic-link fallback; invite allow-list, Consequences, Decision, ADR-0014: Privacy by design and retention, Consequences, Decision, ADR-0022: Privacy basics in M1; editing ends with the media; email invites only, Consequences (+1 more)

### Community 7 - "worker-api"
Cohesion: 0.08
Nodes (25): context, dockerfile, target, AI_PROVIDER, SUPABASE_PUBLISHABLE_KEY, SUPABASE_URL, name, services (+17 more)

### Community 8 - "compilerOptions"
Cohesion: 0.10
Nodes (19): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+11 more)

### Community 9 - "web/package.json"
Cohesion: 0.15
Nodes (18): devDependencies, eslint@^9, tailwindcss@4.3.5, @tailwindcss/postcss@4.3.5, @types/node@26.6.12, @types/react@19.3.4, @types/react-dom@19.3.0, typescript@^6 (+10 more)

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

### Community 14 - "M1-walking-skeleton.md"
Cohesion: 0.20
Nodes (4): ERD: Supabase Postgres schema, Invariants, RLS policies (summary), RISKS

### Community 15 - "AI MODELS"
Cohesion: 0.29
Nodes (7): 1. Roles, 2. Adapter, 3. Prompts, 4. Privacy rules for AI calls, 5. Evaluation harness (`evals/`), 6. Risks, AI MODELS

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

### Community 23 - "EDIT ENGINE: AI director, code editor"
Cohesion: 0.29
Nodes (7): 1. Inputs, 2. Solver steps, 3. EDL (output), schema `edl@1`, 4. Edit operations (refinement vocabulary), 5. Refinement LLM contract, 6. Tests, EDIT ENGINE: AI director, code editor

### Community 24 - "DEV_PROCESS.md"
Cohesion: 0.11
Nodes (14): ADR-0016: Agent context = intent docs + Graphify graph + CLAUDE.md/AGENTS.md, Consequences, Decision, ADR-0018: Development process, Decision, ADR-0023: Isolated environments, lockfiles and containers, Consequences, Decision (+6 more)

### Community 25 - "ADR-0026: Our own section finder replaces All-In-One"
Cohesion: 0.21
Nodes (8): ADR-0026: Our own section finder replaces All-In-One, Consequences, Context, Decision, ADR-0030: The user's own song with two exports is the default, Consequences, Context, Decision

### Community 27 - "MEDIA PIPELINE"
Cohesion: 0.29
Nodes (7): 1. Sources ([ADR-0005](adr/0005-media-sources.md)), 2. Limits and formats, 3. Ingest job (per item), 4. Analysis, 5. Rendering ([ADR-0013](adr/0013-visual-vocabulary.md)), 6. Performance budget (100 files, ~2 GB), MEDIA PIPELINE

### Community 28 - "PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))"
Cohesion: 0.29
Nodes (7): 1. Reliability, 2. Observability, 3. Testing, 4. Delivery, 5. Operations, 6. UX quality bar, PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))

### Community 29 - "RESOURCES (verify licences and activity before depending)"
Cohesion: 0.29
Nodes (7): AI, Dev methodology and agent context, Infrastructure, Music and editing references, Music licensing, RESOURCES (verify licences and activity before depending), Vision models (CPU)

### Community 30 - "ADR-0029: A shorter reel when the media can't fill 60 seconds"
Cohesion: 0.50
Nodes (4): ADR-0029: A shorter reel when the media can't fill 60 seconds, Consequences, Context, Decision

### Community 31 - "MUSIC"
Cohesion: 0.33
Nodes (6): 1. Facts that shaped the design (researched 2026-12-30; Instagram points partly from blogs, verify), 2. Three modes, one pipeline ([ADR-0007](adr/0007-music-modes.md)), 3. Library catalogue, 4. Analysis, 5. Handling uploaded audio (B and C), MUSIC

### Community 32 - "ADR-0001: Standalone project; browser web app"
Cohesion: 0.40
Nodes (4): ADR-0001: Standalone project; browser web app, Consequences, Context, Decision

### Community 33 - "EVALUATION.md"
Cohesion: 0.40
Nodes (5): 1. Quality metrics (targets; finalise thresholds after M0), 2. Golden set, 3. When to run, 4. Portfolio evidence, EVALUATION

### Community 34 - "reelmaker: AI music-driven reel editor (design pack)"
Cohesion: 0.40
Nodes (5): Note on prices, models and APIs, Read in this order, reelmaker: AI music-driven reel editor (design pack), Stack at a glance, The product in 30 seconds

### Community 35 - "ADR-0020: Cluster faces and resolve places before the AI call"
Cohesion: 0.40
Nodes (4): ADR-0020: Cluster faces and resolve places before the AI call, Consequences, Context, Decision

### Community 36 - "PRIVACY AND SECURITY ([ADR-0014](adr/0014-privacy-retention.md))"
Cohesion: 0.40
Nodes (5): 1. Retention, 2. AI data handling, 3. Security controls, 4. User-facing, PRIVACY AND SECURITY ([ADR-0014](adr/0014-privacy-retention.md))

### Community 37 - "ADR-0011: Editor = player + story strip + chat"
Cohesion: 0.50
Nodes (3): ADR-0011: Editor = player + story strip + chat, Consequences, Decision

### Community 38 - "SP1 findings: Gemini understanding (2026-12-31)"
Cohesion: 0.29
Nodes (6): Consequences, Cost, Method, Results, SP1 findings: Gemini understanding (2026-12-31), Story plans (3.8 Flash)

### Community 39 - "SP4 findings: smart crop and render (2026-12-31)"
Cohesion: 0.13
Nodes (12): ADR-0012: Input limits and speed targets, Decision, ADR-0028: Larger working copies for landscape clips above 1080p, Consequences, Context, Decision, Consequences, Crop results (+4 more)

### Community 40 - "M0 spikes plan"
Cohesion: 0.15
Nodes (13): Budget, Done when, Global constraints, M0 spikes plan, Order, SP1: Gemini understanding, SP2: Music, SP3: Faces (+5 more)

### Community 41 - "reelmaker"
Cohesion: 0.50
Nodes (3): Develop, reelmaker, Run it

### Community 43 - "SP2 findings: music (2026-12-31)"
Cohesion: 0.40
Nodes (5): Consequences, Extra: skipping a slow intro, Licences, Results, SP2 findings: music (2026-12-31)

### Community 45 - "SP6 findings: uploads from a phone (2027-01-01)"
Cohesion: 0.40
Nodes (5): Consequences, Method, Not tested, Results, SP6 findings: uploads from a phone (2027-01-01)

### Community 48 - "actions.ts"
Cohesion: 0.14
Nodes (22): @supabase/ssr@0.12.7, confirmLink(), emailLink(), signInWithGoogle(), signOut(), GET(), SignIn(), Home() (+14 more)

### Community 59 - "Supabase"
Cohesion: 0.50
Nodes (3): Hosted projects, Supabase, Try sign-in locally

### Community 62 - "ADR-0004: Fast first cut + chat refinement + optional director's notes"
Cohesion: 0.50
Nodes (3): ADR-0004: Fast first cut + chat refinement + optional director's notes, Consequences, Decision

### Community 63 - "MEDIA_PIPELINE.md"
Cohesion: 0.22
Nodes (6): ADR-0005: Media sources: device, then Google Drive, then Google Photos, Consequences, Decision, ADR-0013: Five-part brief and a small v1 visual vocabulary, Consequences, Decision

### Community 64 - "graphify"
Cohesion: 0.50
Nodes (3): GRAPHIFY_QUERY_LOG_DISABLE, uv, graphify

### Community 65 - "docs/README.md"
Cohesion: 0.16
Nodes (7): ADR-0015: Definition of production-ready, Decision, CONTEXT: glossary, Before you paste, KICKOFF: first prompt for Claude Code (personal laptop), Later sessions, Prompt to paste

### Community 66 - "ADR-0007: Three music modes, one pipeline; library default; no manual BPM"
Cohesion: 0.50
Nodes (4): ADR-0007: Three music modes, one pipeline; library default; no manual BPM, Consequences, Context, Decision

### Community 67 - "test_purity.py"
Cohesion: 0.33
Nodes (5): Consequences, Licence, Method, Results, SP3 findings: faces (2026-12-31)

### Community 68 - "ARCHITECTURE.md"
Cohesion: 0.33
Nodes (3): ADR-0009: Next.js + Supabase + R2 + Python workers, Consequences, Decision

### Community 69 - "ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness"
Cohesion: 0.50
Nodes (3): ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness, Consequences, Decision

### Community 70 - "ARCHITECTURE.md"
Cohesion: 0.50
Nodes (4): ADR-0027: Workers run on Modal, Consequences, Context, Decision

### Community 71 - "ADR-0024: The user can choose the song section before the reel is made"
Cohesion: 0.50
Nodes (4): ADR-0024: The user can choose the song section before the reel is made, Consequences, Context, Decision

### Community 72 - "ADR-0025: A quick review of the AI's suggested moments before the first cut"
Cohesion: 0.50
Nodes (4): ADR-0025: A quick review of the AI's suggested moments before the first cut, Consequences, Context, Decision

### Community 73 - "UX: screens and interactions (mobile-first)"
Cohesion: 0.50
Nodes (4): Interaction rules, Screens, UX: screens and interactions (mobile-first), Visual vocabulary (v1, [ADR-0013](adr/0013-visual-vocabulary.md))

### Community 74 - "dependencies"
Cohesion: 0.14
Nodes (11): dependencies, next@16.5.3, react@19.3.1, react-dom@19.3.1, @reelmaker/schemas@workspace:*, @supabase/supabase-js@2.121.0, metadata, react (+3 more)

### Community 76 - "ADR-0008: Hybrid: AI directs meaning, code edits timing"
Cohesion: 0.50
Nodes (3): ADR-0008: Hybrid: AI directs meaning, code edits timing, Consequences, Decision

### Community 77 - "GIT WORKFLOW: AI implements via PRs, you merge"
Cohesion: 0.25
Nodes (8): 1. One-time setup (new laptop, ~30 min), 2. AI permissions (mirrored in CLAUDE.md and AGENTS.md), 3. Branches, commits, PRs, 4. The loop, 5. Review checklist (you), 6. Releases, 7. Cadence (typical), GIT WORKFLOW: AI implements via PRs, you merge

### Community 78 - "vitest"
Cohesion: 0.33
Nodes (3): nextConfig, vitest@5.1.2, vitest

### Community 79 - "scripts"
Cohesion: 0.33
Nodes (6): scripts, build, dev, lint, test, typecheck

### Community 80 - "ADR-0019: Public GitHub repo"
Cohesion: 0.40
Nodes (4): ADR-0019: Public GitHub repo, Consequences, Context, Decision

### Community 81 - "eslint-config-next"
Cohesion: 0.50
Nodes (3): config, eslint-config-next@16.5.3, eslint-config-next

### Community 82 - "SP5 findings: worker hosting (2026-12-31)"
Cohesion: 0.50
Nodes (4): Cost, Limits of this test, SP5 findings: worker hosting (2026-12-31), Test

## Knowledge Gaps
- **3 isolated node(s):** `uv`, `GRAPHIFY_QUERY_LOG_DISABLE`, `reelmaker-worker`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 407 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **19 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `M1 walking skeleton implementation plan` connect `Slices` to `M1-walking-skeleton.md`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **What connects `uv`, `GRAPHIFY_QUERY_LOG_DISABLE`, `reelmaker-worker` to the rest of the system?**
  _3 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `UX: screens and interactions (mobile-first)` be split into smaller, more focused modules?**
  _Cohesion score 0.08637873754152824 - nodes in this community are weakly interconnected._
- **Why does `M0 spikes plan` connect `M0 spikes plan` to `PRD.md`?**
  _High betweenness centrality (0.014) - this node is a cross-community bridge._
- **Should `20261231000000_initial_schema.sql` be split into smaller, more focused modules?**
  _Cohesion score 0.09393939393939393 - nodes in this community are weakly interconnected._
- **Should `with` be split into smaller, more focused modules?**
  _Cohesion score 0.07823613086770982 - nodes in this community are weakly interconnected._
- **Should `sp3-faces/run.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12307692307692308 - nodes in this community are weakly interconnected._