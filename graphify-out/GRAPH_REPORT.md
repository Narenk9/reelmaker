# Graph Report - reel_maker  (2027-01-01)

## Corpus Check
- 188 files · ~57,357 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: (none) 12, .example 1, .csv 1)

## Summary
- 1348 nodes · 2624 edges · 117 communities (84 shown, 33 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 102 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a7ab89b8`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- UX: screens and interactions (mobile-first)
- 20261231000000_initial_schema.sql
- with
- sign.ts
- handlers/music.py
- ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)
- ADR-0006: Google sign-in with magic-link fallback; invite allow-list
- worker-api
- compilerOptions
- test_prepare.py
- Slices
- BUDGET (₹3,000/month cap; ~₹88/USD; researched 2026-12-30, verify)
- schemas/package.json
- projects/actions.ts
- M1-walking-skeleton.md
- AI MODELS
- PRD: reelmaker v1
- updates
- package.json
- pull_request_template.md
- test_simple_cut.py
- CLAUDE.md: reelmaker
- docs/README.md
- EDIT ENGINE: AI director, code editor
- DEV_PROCESS.md
- ADR-0030: The user's own song with two exports is the default
- main.py
- MEDIA PIPELINE
- PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))
- RESOURCES (verify licences and activity before depending)
- uploader.tsx
- MUSIC
- ADR-0001: Standalone project; browser web app
- EVALUATION.md
- reelmaker: AI music-driven reel editor (design pack)
- BadFile
- prepare.py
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
- createClient
- pnpm-workspace.yaml
- test_ingest.py
- Supabase
- reelmaker-worker
- ADR-0004: Fast first cut + chat refinement + optional director's notes
- ADR-0005: Media sources: device, then Google Drive, then Google Photos
- graphify
- song-upload.tsx
- server.ts
- test_purity.py
- ARCHITECTURE.md
- ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness
- ADR-0024: The user can choose the song section before the reel is made
- vitest
- runner.py
- web/package.json
- docs/README.md
- MusicAnalysis
- health.test.ts
- privacy/page.tsx
- pg_temp.file
- song
- ADR-0026: Our own section finder replaces All-In-One
- test_queue.py
- ERD.md
- dependencies
- songs.test.sql
- ARCHITECTURE
- GIT_WORKFLOW.md
- GIT WORKFLOW: AI implements via PRs, you merge
- test_purity.py
- ADR-0007: Three music modes, one pipeline; library default; no manual BPM
- ADR-0025: A quick review of the AI's suggested moments before the first cut
- UX: screens and interactions (mobile-first)
- ADR-0013: Five-part brief and a small v1 visual vocabulary
- 0015-production-ready-definition.md
- SongPicker
- test_preview.py
- scripts
- test_music.py
- eslint-config-next
- ADR-0031: Cuts follow the song's hits, not only its beats
- numpy
- conftest.py
- test_analyse.py
- analyse.py
- run
- test_a_slow_job_keeps_its_claim
- ready

## God Nodes (most connected - your core abstractions)
1. `BadFile` - 31 edges
2. `createClient()` - 28 edges
3. `prepare()` - 26 edges
4. `MemoryStorage` - 24 edges
5. `public.projects` - 24 edges
6. `drain()` - 22 edges
7. `song()` - 22 edges
8. `next` - 21 edges
9. `MusicAnalysis` - 20 edges
10. `JobQueue` - 20 edges

## Surprising Connections (you probably didn't know these)
- `5. Ingest` --references--> `Storage`  [INFERRED]
  docs/plans/M1-walking-skeleton.md → services/worker/reelmaker_worker/storage.py
- `1. Inputs` --references--> `MusicAnalysis`  [INFERRED]
  docs/EDIT_ENGINE.md → services/worker/reelmaker_worker/domain/music.py
- `1. Principles` --references--> `Storage`  [INFERRED]
  docs/ARCHITECTURE.md → services/worker/reelmaker_worker/storage.py
- `analyse_song()` --uses--> `BadFile`  [INFERRED]
  services/worker/reelmaker_worker/jobs/handlers/music.py → services/worker/reelmaker_worker/media/tools.py
- `upload()` --uses--> `MemoryStorage`  [INFERRED]
  services/worker/tests/integration/test_music.py → services/worker/tests/integration/conftest.py

## Import Cycles
- None detected.

## Communities (117 total, 33 thin omitted)

### Community 0 - "UX: screens and interactions (mobile-first)"
Cohesion: 0.09
Nodes (15): accepted(), both(), either(), term(), problem(), web_packages(), content_problem(), find_problems() (+7 more)

### Community 1 - "20261231000000_initial_schema.sql"
Cohesion: 0.05
Nodes (58): edit_versions_immutable, public.allowlist, public.app_settings, public.audio_sources, public.audit_log, public.chat_messages, public.cost_ledger, public.dead_letters (+50 more)

### Community 2 - "with"
Cohesion: 0.05
Nodes (51): concurrency, cancel-in-progress, group, runs-on, steps, timeout-minutes, runs-on, steps (+43 more)

### Community 3 - "sign.ts"
Cohesion: 0.15
Nodes (16): POST(), POST(), PART_BYTES, pendingFile(), refuse(), hasArrived(), PendingFile, signRead() (+8 more)

### Community 4 - "handlers/music.py"
Cohesion: 0.11
Nodes (8): ingest(), _skip(), _analyse(), analyse_song(), _prepare(), _saved_window(), Storage, overtaken()

### Community 5 - "ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)"
Cohesion: 0.22
Nodes (9): Later (not v1), M0: Foundations + spikes (~2 weeks), M1: Walking skeleton (~2–3 weeks), M2: The AI director (~3–4 weeks), M3: Refinement (~3 weeks), M4: Polish + music modes (~3 weeks), M5: Import sources (~2 weeks), M6: Production hardening + launch (~2–3 weeks) (+1 more)

### Community 6 - "ADR-0006: Google sign-in with magic-link fallback; invite allow-list"
Cohesion: 0.17
Nodes (9): ADR-0006: Google sign-in with magic-link fallback; invite allow-list, Consequences, Decision, ADR-0014: Privacy by design and retention, Consequences, Decision, ADR-0022: Privacy basics in M1; editing ends with the media; email invites only, Consequences (+1 more)

### Community 7 - "worker-api"
Cohesion: 0.05
Nodes (43): context, dockerfile, target, AI_PROVIDER, CONTACT_EMAIL, DATABASE_URL, R2_ACCESS_KEY_ID, R2_ACCOUNT_ID (+35 more)

### Community 8 - "compilerOptions"
Cohesion: 0.10
Nodes (19): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+11 more)

### Community 9 - "test_prepare.py"
Cohesion: 0.09
Nodes (31): _even(), _photo(), _photo_time(), prepare(), Prepared, _rate(), _srgb(), _video() (+23 more)

### Community 10 - "Slices"
Cohesion: 0.10
Nodes (21): 10. Retention and deletion, 11. Staging and observability, 12. End-to-end test, 1. Invite-only sign-in, 2. Projects and consent, 3. Device upload, 4. Job queue, 5. Ingest (+13 more)

### Community 11 - "BUDGET (₹3,000/month cap; ~₹88/USD; researched 2026-12-30, verify)"
Cohesion: 0.13
Nodes (12): ADR-0003: Budget ₹3,000/month, enforced, Consequences, Context, Decision, ADR-0021: ₹3,000 covers all spend; ₹700 AI cap, Consequences, Decision, 1. Monthly cost at 30 reels/month (after launch) (+4 more)

### Community 12 - "schemas/package.json"
Cohesion: 0.14
Nodes (12): devDependencies, json-schema-to-typescript@16.0.0, exports, name, private, scripts, generate, type (+4 more)

### Community 13 - "projects/actions.ts"
Cohesion: 0.18
Nodes (13): ChosenFile, createProject(), FileAnswer, SONG_PROBLEMS, NewProject(), Projects(), SubmitButton(), PROBLEMS (+5 more)

### Community 14 - "M1-walking-skeleton.md"
Cohesion: 0.50
Nodes (4): ADR-0029: A shorter reel when the media can't fill 60 seconds, Consequences, Context, Decision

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

### Community 20 - "test_simple_cut.py"
Cohesion: 0.06
Nodes (42): EDL, Moment, MusicRef, Slot, render(), Hit, Window, Act (+34 more)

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

### Community 25 - "ADR-0030: The user's own song with two exports is the default"
Cohesion: 0.50
Nodes (4): ADR-0030: The user's own song with two exports is the default, Consequences, Context, Decision

### Community 27 - "MEDIA PIPELINE"
Cohesion: 0.29
Nodes (7): 1. Sources ([ADR-0005](adr/0005-media-sources.md)), 2. Limits and formats, 3. Ingest job (per item), 4. Analysis, 5. Rendering ([ADR-0013](adr/0013-visual-vocabulary.md)), 6. Performance budget (100 files, ~2 GB), MEDIA PIPELINE

### Community 28 - "PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))"
Cohesion: 0.29
Nodes (7): 1. Reliability, 2. Observability, 3. Testing, 4. Delivery, 5. Operations, 6. UX quality bar, PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))

### Community 29 - "RESOURCES (verify licences and activity before depending)"
Cohesion: 0.29
Nodes (7): AI, Dev methodology and agent context, Infrastructure, Music and editing references, Music licensing, RESOURCES (verify licences and activity before depending), Vision models (CPU)

### Community 30 - "uploader.tsx"
Cohesion: 0.14
Nodes (25): addFiles(), removeFile(), Project(), ask(), createUppy(), finished(), isVisibleAndOnline(), Row (+17 more)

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

### Community 35 - "BadFile"
Cohesion: 0.40
Nodes (4): ADR-0020: Cluster faces and resolve places before the AI call, Consequences, Context, Decision

### Community 36 - "prepare.py"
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
Cohesion: 0.25
Nodes (6): RISKS, Consequences, Method, Not tested, Results, SP6 findings: uploads from a phone (2027-01-01)

### Community 48 - "createClient"
Cohesion: 0.18
Nodes (15): confirmLink(), emailLink(), signInWithGoogle(), signOut(), GET(), SignIn(), Home(), ProjectsLayout() (+7 more)

### Community 56 - "test_ingest.py"
Cohesion: 0.31
Nodes (15): MemoryStorage, item(), make_due(), test_a_file_deleted_meanwhile_is_ignored(), test_a_file_survives_storage_being_down(), test_a_file_that_failed_does_not_block_its_copy(), test_a_file_that_kills_every_worker_is_failed(), test_a_file_whose_job_gives_up_is_failed_and_can_be_tried_again() (+7 more)

### Community 59 - "Supabase"
Cohesion: 0.50
Nodes (3): Hosted projects, Supabase, Try sign-in locally

### Community 62 - "ADR-0004: Fast first cut + chat refinement + optional director's notes"
Cohesion: 0.50
Nodes (3): ADR-0004: Fast first cut + chat refinement + optional director's notes, Consequences, Decision

### Community 63 - "ADR-0005: Media sources: device, then Google Drive, then Google Photos"
Cohesion: 0.50
Nodes (3): ADR-0005: Media sources: device, then Google Drive, then Google Photos, Consequences, Decision

### Community 64 - "graphify"
Cohesion: 0.50
Nodes (3): GRAPHIFY_QUERY_LOG_DISABLE, uv, graphify

### Community 65 - "song-upload.tsx"
Cohesion: 0.19
Nodes (12): react@19.3.1, metadata, finishSong(), startSong(), persist(), send(), sleep(), SongUpload() (+4 more)

### Community 66 - "server.ts"
Cohesion: 0.29
Nodes (9): @supabase/ssr@0.12.7, cookieOptions, supabaseEnv(), config, proxy(), PUBLIC, visit(), next (+1 more)

### Community 67 - "test_purity.py"
Cohesion: 0.33
Nodes (5): Consequences, Licence, Method, Results, SP3 findings: faces (2026-12-31)

### Community 68 - "ARCHITECTURE.md"
Cohesion: 0.11
Nodes (14): ADR-0008: Hybrid: AI directs meaning, code edits timing, Consequences, Decision, ADR-0009: Next.js + Supabase + R2 + Python workers, Consequences, Decision, ADR-0027: Workers run on Modal, Consequences (+6 more)

### Community 69 - "ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness"
Cohesion: 0.50
Nodes (3): ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness, Consequences, Decision

### Community 71 - "ADR-0024: The user can choose the song section before the reel is made"
Cohesion: 0.50
Nodes (4): ADR-0024: The user can choose the song section before the reel is made, Consequences, Context, Decision

### Community 72 - "vitest"
Cohesion: 0.33
Nodes (3): nextConfig, vitest@5.1.2, vitest

### Community 73 - "runner.py"
Cohesion: 0.13
Nodes (6): _alive(), connect(), drain(), main(), storage_from_env(), R2Storage

### Community 74 - "web/package.json"
Cohesion: 0.13
Nodes (15): devDependencies, eslint@^9, tailwindcss@4.3.5, @tailwindcss/postcss@4.3.5, @types/node@26.6.12, @types/react@19.3.4, @types/react-dom@19.3.0, typescript@^6 (+7 more)

### Community 76 - "MusicAnalysis"
Cohesion: 0.22
Nodes (5): MusicAnalysis, analyses(), quick(), test_impossible_analyses_are_refused(), test_uneven_bars_fall_back_to_beats()

### Community 78 - "health.test.ts"
Cohesion: 0.28
Nodes (6): GET(), Act, EDL, MusicRef, ReelmakerSchemas, Slot

### Community 79 - "privacy/page.tsx"
Cohesion: 0.40
Nodes (5): KEPT, metadata, Privacy(), SERVICES, Table()

### Community 81 - "song"
Cohesion: 0.18
Nodes (10): best_windows(), find_sections(), song(), grid(), test_a_beat_that_starts_too_late_gives_no_window(), test_a_section_change_is_found_on_its_downbeat(), test_a_song_of_barely_a_minute_still_gets_a_window(), test_at_most_five_windows_that_differ_and_fit() (+2 more)

### Community 82 - "ADR-0026: Our own section finder replaces All-In-One"
Cohesion: 0.50
Nodes (4): ADR-0026: Our own section finder replaces All-In-One, Consequences, Context, Decision

### Community 84 - "test_queue.py"
Cohesion: 0.15
Nodes (18): Job, JobQueue, sweep(), SweepResult, add(), claim(), make_due(), row() (+10 more)

### Community 86 - "ERD.md"
Cohesion: 0.67
Nodes (3): ERD: Supabase Postgres schema, Invariants, RLS policies (summary)

### Community 90 - "dependencies"
Cohesion: 0.14
Nodes (19): dependencies, @aws-sdk/client-s3@3.1200.0, @aws-sdk/s3-request-presigner@3.1200.0, next@16.5.3, react-dom@19.3.1, @reelmaker/schemas@workspace:*, @supabase/supabase-js@2.121.0, @uppy/aws-s3@6.4.1 (+11 more)

### Community 93 - "ARCHITECTURE"
Cohesion: 0.17
Nodes (12): 1. Principles, 2. Components and deployment, 3.1 Upload → analysis → director's notes, 3.2 First cut, 3.3 Refinement, 3.4 Export, 3. Key flows, 4. Repository layout (monorepo) (+4 more)

### Community 94 - "GIT_WORKFLOW.md"
Cohesion: 0.18
Nodes (8): ADR-0019: Public GitHub repo, Consequences, Context, Decision, Before you paste, KICKOFF: first prompt for Claude Code (personal laptop), Later sessions, Prompt to paste

### Community 95 - "GIT WORKFLOW: AI implements via PRs, you merge"
Cohesion: 0.25
Nodes (8): 1. One-time setup (new laptop, ~30 min), 2. AI permissions (mirrored in CLAUDE.md and AGENTS.md), 3. Branches, commits, PRs, 4. The loop, 5. Review checklist (you), 6. Releases, 7. Cadence (typical), GIT WORKFLOW: AI implements via PRs, you merge

### Community 97 - "ADR-0007: Three music modes, one pipeline; library default; no manual BPM"
Cohesion: 0.50
Nodes (4): ADR-0007: Three music modes, one pipeline; library default; no manual BPM, Consequences, Context, Decision

### Community 98 - "ADR-0025: A quick review of the AI's suggested moments before the first cut"
Cohesion: 0.50
Nodes (4): ADR-0025: A quick review of the AI's suggested moments before the first cut, Consequences, Context, Decision

### Community 99 - "UX: screens and interactions (mobile-first)"
Cohesion: 0.50
Nodes (4): Interaction rules, Screens, UX: screens and interactions (mobile-first), Visual vocabulary (v1, [ADR-0013](adr/0013-visual-vocabulary.md))

### Community 100 - "ADR-0013: Five-part brief and a small v1 visual vocabulary"
Cohesion: 0.67
Nodes (3): ADR-0013: Five-part brief and a small v1 visual vocabulary, Consequences, Decision

### Community 103 - "SongPicker"
Cohesion: 0.19
Nodes (15): chooseSection(), SongPart(), SongPicker(), choose(), glide(), onScroll(), pixels(), settle() (+7 more)

### Community 104 - "test_preview.py"
Cohesion: 0.17
Nodes (6): beats_per_bar(), cut_points(), waveform(), possible_starts(), test_a_part_never_runs_past_the_end_of_the_song(), test_the_waveform_shows_how_loud_each_half_second_is()

### Community 105 - "scripts"
Cohesion: 0.33
Nodes (6): scripts, build, dev, lint, test, typecheck

### Community 106 - "test_music.py"
Cohesion: 0.22
Nodes (9): section(), source(), test_a_bad_song_is_skipped_with_a_reason(), test_a_replaced_song_is_not_analysed(), test_a_song_is_analysed_once_per_file(), test_a_song_without_a_preview_is_skipped_too(), fail(), upload() (+1 more)

### Community 107 - "eslint-config-next"
Cohesion: 0.50
Nodes (3): config, eslint-config-next@16.5.3, eslint-config-next

### Community 108 - "ADR-0031: Cuts follow the song's hits, not only its beats"
Cohesion: 0.50
Nodes (4): ADR-0031: Cuts follow the song's hits, not only its beats, Consequences, Context, Decision

### Community 109 - "numpy"
Cohesion: 0.24
Nodes (8): find_hits(), _listen(), click(), test_a_break_in_the_beat_is_counted_on(), test_a_hit_moves_onto_a_strong_sound_nearby(), test_bright_parts_are_marked(), test_hits_are_the_beats_and_the_points_between(), test_two_beats_on_the_same_sound_give_one_hit()

### Community 110 - "conftest.py"
Cohesion: 0.19
Nodes (5): as_user(), connect(), db(), project(), storage()

### Community 111 - "test_analyse.py"
Cohesion: 0.24
Nodes (6): analyse(), load_audio(), test_a_song_is_understood(), test_common_audio_files_can_be_read(), test_songs_of_the_wrong_length_are_refused(), test_sound_without_a_beat_is_refused()

### Community 113 - "run"
Cohesion: 0.25
Nodes (3): run(), make_preview(), test_the_preview_keeps_the_timing()

### Community 114 - "test_a_slow_job_keeps_its_claim"
Cohesion: 0.67
Nodes (3): test_a_slow_job_keeps_its_claim(), slow(), sweep_finds_nothing()

## Knowledge Gaps
- **3 isolated node(s):** `reelmaker-worker`, `GRAPHIFY_QUERY_LOG_DISABLE`, `uv`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 574 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **33 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Storage` connect `handlers/music.py` to `Slices`, `test_ingest.py`, `runner.py`, `ARCHITECTURE`, `test_a_slow_job_keeps_its_claim`?**
  _High betweenness centrality (0.105) - this node is a cross-community bridge._
- **Are the 10 inferred relationships involving `BadFile` (e.g. with `ingest()` and `analyse_song()`) actually correct?**
  _`BadFile` has 10 INFERRED edges - model-reasoned connections that need verification._
- **What connects `reelmaker-worker`, `GRAPHIFY_QUERY_LOG_DISABLE`, `uv` to the rest of the system?**
  _3 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `UX: screens and interactions (mobile-first)` be split into smaller, more focused modules?**
  _Cohesion score 0.08859357696567 - nodes in this community are weakly interconnected._
- **Why does `MusicAnalysis` connect `MusicAnalysis` to `test_simple_cut.py`, `EDIT ENGINE: AI director, code editor`, `song`, `test_preview.py`, `test_music.py`, `test_analyse.py`, `analyse.py`?**
  _High betweenness centrality (0.078) - this node is a cross-community bridge._
- **Should `20261231000000_initial_schema.sql` be split into smaller, more focused modules?**
  _Cohesion score 0.05048766494549627 - nodes in this community are weakly interconnected._
- **Why does `ARCHITECTURE` connect `ARCHITECTURE` to `ARCHITECTURE.md`?**
  _High betweenness centrality (0.076) - this node is a cross-community bridge._