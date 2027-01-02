# Graph Report - reel_maker  (2027-01-02)

## Corpus Check
- 217 files · ~73,243 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: (none) 12, .example 1, .csv 1)

## Summary
- 1606 nodes · 3421 edges · 117 communities (84 shown, 33 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 170 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a7f65551`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- UX: screens and interactions (mobile-first)
- public.audio_sources
- with
- sign.ts
- test_render.py
- ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)
- ADR-0006: Google sign-in with magic-link fallback; invite allow-list
- worker-api
- compilerOptions
- test_prepare.py
- handlers/music.py
- BUDGET (₹3,000/month cap; ~₹88/USD; researched 2026-12-30, verify)
- schemas/package.json
- projects/actions.ts
- ADR-0029: A shorter reel when the media can't fill 60 seconds
- AI MODELS
- PRD: reelmaker v1
- updates
- package.json
- pull_request_template.md
- test_simple_cut.py
- CLAUDE.md: reelmaker
- docs/README.md
- EDIT ENGINE: AI director, code editor
- GIT WORKFLOW: AI implements via PRs, you merge
- ADR-0030: The user's own song with two exports is the default
- main.py
- MEDIA PIPELINE
- PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))
- RESOURCES (verify licences and activity before depending)
- uploader.tsx
- MUSIC
- ADR-0001: Standalone project; browser web app
- reel.py
- 20261231000000_initial_schema.sql
- BadFile
- prepare.py
- ADR-0011: Editor = player + story strip + chat
- SP1 findings: Gemini understanding (2026-12-31)
- SP4 findings: smart crop and render (2026-12-31)
- M0 spikes plan
- public.jobs
- AGENTS.md: reelmaker (for Codex, Cursor, Gemini CLI and other agents)
- SP2 findings: music (2026-12-31)
- ADR-0017: Export and delivery
- SP6 findings: uploads from a phone (2027-01-01)
- rls.test.sql
- postcss.config.mjs
- createClient
- pnpm-workspace.yaml
- test_ingest.py
- test_drive.py
- Supabase
- reelmaker-worker
- ADR-0004: Fast first cut + chat refinement + optional director's notes
- runner.py
- graphify
- SongPicker
- cut-tapper.tsx
- test_purity.py
- ARCHITECTURE.md
- public.media_items
- ADR-0024: The user can choose the song section before the reel is made
- reel.py
- prepare.py
- public.media_items
- docs/README.md
- MusicAnalysis
- health.test.ts
- privacy/page.tsx
- pg_temp.file
- numpy
- Moment
- runner.py
- ERD.md
- web/package.json
- songs.test.sql
- ARCHITECTURE
- public.profiles
- 20261231000000_initial_schema.sql
- test_purity.py
- ADR-0007: Three music modes, one pipeline; library default; no manual BPM
- ADR-0025: A quick review of the AI's suggested moments before the first cut
- UX: screens and interactions (mobile-first)
- reels.ts
- export_schemas.py
- dependencies
- public.jobs
- ADR-0026: Our own section finder replaces All-In-One
- SongPicker
- public.create_project
- vitest
- public.finish_upload
- test_every_reel_keeps_the_rules
- media
- ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness
- public.enqueue

## God Nodes (most connected - your core abstractions)
1. `MemoryStorage` - 43 edges
2. `drain()` - 36 edges
3. `BadFile` - 36 edges
4. `createClient()` - 36 edges
5. `public.projects` - 30 edges
6. `simple_cut()` - 29 edges
7. `prepare()` - 26 edges
8. `Uploader()` - 24 edges
9. `MusicAnalysis` - 23 edges
10. `song()` - 23 edges

## Surprising Connections (you probably didn't know these)
- `5. Ingest` --references--> `Storage`  [INFERRED]
  docs/plans/M1-walking-skeleton.md → services/worker/reelmaker_worker/storage.py
- `8. Render and export` --references--> `simple_cut()`  [INFERRED]
  docs/plans/M1-walking-skeleton.md → services/worker/reelmaker_worker/engine/simple_cut.py
- `9. Progress and download` --references--> `make_reel()`  [INFERRED]
  docs/plans/M1-walking-skeleton.md → services/worker/reelmaker_worker/jobs/handlers/reel.py
- `1. Principles` --references--> `Storage`  [INFERRED]
  docs/ARCHITECTURE.md → services/worker/reelmaker_worker/storage.py
- `1. Inputs` --references--> `MusicAnalysis`  [INFERRED]
  docs/EDIT_ENGINE.md → services/worker/reelmaker_worker/domain/music.py

## Import Cycles
- None detected.

## Communities (117 total, 33 thin omitted)

### Community 0 - "UX: screens and interactions (mobile-first)"
Cohesion: 0.09
Nodes (15): accepted(), both(), either(), term(), problem(), web_packages(), content_problem(), find_problems() (+7 more)

### Community 1 - "public.audio_sources"
Cohesion: 0.21
Nodes (14): public.audio_sources, public.music_analyses, public.fail_song_of_dead_job(), public.finish_song(), public.song_uploads, public.start_song(), forget_song_preview, public.choose_section() (+6 more)

### Community 2 - "with"
Cohesion: 0.05
Nodes (51): concurrency, cancel-in-progress, group, runs-on, steps, timeout-minutes, runs-on, steps (+43 more)

### Community 3 - "sign.ts"
Cohesion: 0.19
Nodes (14): POST(), POST(), PART_BYTES, pendingFile(), refuse(), hasArrived(), PendingFile, signUpload() (+6 more)

### Community 4 - "test_render.py"
Cohesion: 0.20
Nodes (6): ingest(), _skip(), BadFile, overtaken(), fail(), bad()

### Community 5 - "ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)"
Cohesion: 0.22
Nodes (9): Later (not v1), M0: Foundations + spikes (~2 weeks), M1: Walking skeleton (~2–3 weeks), M2: The AI director (~3–4 weeks), M3: Refinement (~3 weeks), M4: Polish + music modes (~3 weeks), M5: Import sources (~2 weeks), M6: Production hardening + launch (~2–3 weeks) (+1 more)

### Community 6 - "ADR-0006: Google sign-in with magic-link fallback; invite allow-list"
Cohesion: 0.17
Nodes (9): ADR-0006: Google sign-in with magic-link fallback; invite allow-list, Consequences, Decision, ADR-0014: Privacy by design and retention, Consequences, Decision, ADR-0022: Privacy basics in M1; editing ends with the media; email invites only, Consequences (+1 more)

### Community 7 - "worker-api"
Cohesion: 0.05
Nodes (44): context, dockerfile, target, AI_PROVIDER, CONTACT_EMAIL, DATABASE_URL, GOOGLE_DRIVE_API_KEY, R2_ACCESS_KEY_ID (+36 more)

### Community 8 - "compilerOptions"
Cohesion: 0.10
Nodes (19): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+11 more)

### Community 9 - "test_prepare.py"
Cohesion: 0.21
Nodes (20): prepare(), video(), assert_no_private_data(), stream(), test_a_16_bit_grey_photo_keeps_its_shades(), test_a_changing_frame_rate_becomes_constant(), test_a_conversion_that_takes_too_long_is_stopped(), test_a_phone_jpeg_with_two_pictures_inside_works() (+12 more)

### Community 10 - "handlers/music.py"
Cohesion: 0.09
Nodes (23): 10. Retention and deletion, 11. Staging and observability, 12. End-to-end test, 1. Invite-only sign-in, 2. Projects and consent, 3. Device upload, 4. Job queue, 5. Ingest (+15 more)

### Community 11 - "BUDGET (₹3,000/month cap; ~₹88/USD; researched 2026-12-30, verify)"
Cohesion: 0.13
Nodes (12): ADR-0003: Budget ₹3,000/month, enforced, Consequences, Context, Decision, ADR-0021: ₹3,000 covers all spend; ₹700 AI cap, Consequences, Decision, 1. Monthly cost at 30 reels/month (after launch) (+4 more)

### Community 12 - "schemas/package.json"
Cohesion: 0.20
Nodes (10): devDependencies, json-schema-to-typescript@16.0.0, exports, name, private, scripts, generate, type (+2 more)

### Community 13 - "projects/actions.ts"
Cohesion: 0.16
Nodes (15): ChosenFile, createProject(), FileAnswer, REEL_PROBLEMS, SONG_PROBLEMS, NewProject(), Projects(), SubmitButton() (+7 more)

### Community 14 - "ADR-0029: A shorter reel when the media can't fill 60 seconds"
Cohesion: 0.21
Nodes (8): ADR-0029: A shorter reel when the media can't fill 60 seconds, Consequences, Context, Decision, ADR-0031: Cuts follow the song's hits, not only its beats, Consequences, Context, Decision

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
Cohesion: 0.21
Nodes (25): cut(), cuts_of(), photos(), song(), test_a_big_trip_is_covered_from_start_to_end(), test_a_break_in_the_beat_keeps_the_pace(), test_a_few_photos_make_a_shorter_reel(), test_a_trip_of_short_clips_still_fills_the_reel() (+17 more)

### Community 21 - "CLAUDE.md: reelmaker"
Cohesion: 0.25
Nodes (7): Architecture rules, Before you change anything, CLAUDE.md: reelmaker, Commands (target), Git and GitHub (see docs/GIT_WORKFLOW.md), Safety and cost, Skills

### Community 22 - "docs/README.md"
Cohesion: 0.50
Nodes (3): ADR-0002: Owner + invited friends; production-ready portfolio project, Consequences, Decision

### Community 23 - "EDIT ENGINE: AI director, code editor"
Cohesion: 0.29
Nodes (7): 1. Inputs, 2. Solver steps, 3. EDL (output), schema `edl@1`, 4. Edit operations (refinement vocabulary), 5. Refinement LLM contract, 6. Tests, EDIT ENGINE: AI director, code editor

### Community 24 - "GIT WORKFLOW: AI implements via PRs, you merge"
Cohesion: 0.05
Nodes (30): ADR-0016: Agent context = intent docs + Graphify graph + CLAUDE.md/AGENTS.md, Consequences, Decision, ADR-0018: Development process, Decision, ADR-0019: Public GitHub repo, Consequences, Context (+22 more)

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
Cohesion: 0.25
Nodes (7): AI, Dev methodology and agent context, Infrastructure, Music and editing references, Music licensing, RESOURCES (verify licences and activity before depending), Vision models (CPU)

### Community 30 - "uploader.tsx"
Cohesion: 0.07
Nodes (50): addFiles(), importDrive(), removeFile(), Project(), AutoRefresh(), useRefresh(), DriveFolder(), submit() (+42 more)

### Community 31 - "MUSIC"
Cohesion: 0.33
Nodes (6): 1. Facts that shaped the design (researched 2026-12-30; Instagram points partly from blogs, verify), 2. Three modes, one pipeline ([ADR-0007](adr/0007-music-modes.md)), 3. Library catalogue, 4. Analysis, 5. Handling uploaded audio (B and C), MUSIC

### Community 32 - "ADR-0001: Standalone project; browser web app"
Cohesion: 0.40
Nodes (4): ADR-0001: Standalone project; browser web app, Consequences, Context, Decision

### Community 33 - "reel.py"
Cohesion: 0.40
Nodes (5): 1. Quality metrics (targets; finalise thresholds after M0), 2. Golden set, 3. When to run, 4. Portfolio evidence, EVALUATION

### Community 34 - "20261231000000_initial_schema.sql"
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
Cohesion: 0.07
Nodes (22): ADR-0005: Media sources: device, then Google Drive, then Google Photos, Consequences, Decision, ADR-0012: Input limits and speed targets, Decision, ADR-0013: Five-part brief and a small v1 visual vocabulary, Consequences, Decision (+14 more)

### Community 40 - "M0 spikes plan"
Cohesion: 0.15
Nodes (13): Budget, Done when, Global constraints, M0 spikes plan, Order, SP1: Gemini understanding, SP2: Music, SP3: Faces (+5 more)

### Community 41 - "public.jobs"
Cohesion: 0.50
Nodes (3): Develop, reelmaker, Run it

### Community 43 - "SP2 findings: music (2026-12-31)"
Cohesion: 0.40
Nodes (5): Consequences, Extra: skipping a slow intro, Licences, Results, SP2 findings: music (2026-12-31)

### Community 45 - "SP6 findings: uploads from a phone (2027-01-01)"
Cohesion: 0.25
Nodes (6): RISKS, Consequences, Method, Not tested, Results, SP6 findings: uploads from a phone (2027-01-01)

### Community 48 - "createClient"
Cohesion: 0.12
Nodes (25): next@16.5.3, @supabase/ssr@0.12.7, confirmLink(), emailLink(), signInWithGoogle(), signOut(), GET(), SignIn() (+17 more)

### Community 56 - "test_ingest.py"
Cohesion: 0.06
Nodes (49): drain(), as_user(), MemoryStorage, storage(), item(), make_due(), ready(), test_a_file_deleted_meanwhile_is_ignored() (+41 more)

### Community 58 - "test_drive.py"
Cohesion: 0.06
Nodes (30): _claims(), _copy(), drive_from_env(), import_drive(), _is_last_try(), Drive, DriveError, DriveFile (+22 more)

### Community 59 - "Supabase"
Cohesion: 0.50
Nodes (3): Hosted projects, Supabase, Try sign-in locally

### Community 62 - "ADR-0004: Fast first cut + chat refinement + optional director's notes"
Cohesion: 0.50
Nodes (3): ADR-0004: Fast first cut + chat refinement + optional director's notes, Consequences, Decision

### Community 63 - "runner.py"
Cohesion: 0.13
Nodes (5): _alive(), connect(), main(), storage_from_env(), R2Storage

### Community 64 - "graphify"
Cohesion: 0.50
Nodes (3): GRAPHIFY_QUERY_LOG_DISABLE, uv, graphify

### Community 65 - "SongPicker"
Cohesion: 0.26
Nodes (12): finishSong(), startSong(), persist(), send(), sleep(), SongUpload(), submit(), cutsState() (+4 more)

### Community 66 - "cut-tapper.tsx"
Cohesion: 0.14
Nodes (22): chooseCuts(), Cuts(), CutTapper(), finish(), interrupt(), play(), save(), startOver() (+14 more)

### Community 67 - "test_purity.py"
Cohesion: 0.33
Nodes (5): Consequences, Licence, Method, Results, SP3 findings: faces (2026-12-31)

### Community 68 - "ARCHITECTURE.md"
Cohesion: 0.09
Nodes (18): ADR-0008: Hybrid: AI directs meaning, code edits timing, Consequences, Decision, ADR-0009: Next.js + Supabase + R2 + Python workers, Consequences, Decision, ADR-0027: Workers run on Modal, Consequences (+10 more)

### Community 69 - "public.media_items"
Cohesion: 0.21
Nodes (6): add_song(), _facts(), join(), _loudness(), render_segment(), run()

### Community 71 - "ADR-0024: The user can choose the song section before the reel is made"
Cohesion: 0.50
Nodes (4): ADR-0024: The user can choose the song section before the reel is made, Consequences, Context, Decision

### Community 72 - "reel.py"
Cohesion: 0.23
Nodes (5): make_reel(), _render(), _save(), _segments(), Storage

### Community 73 - "prepare.py"
Cohesion: 0.18
Nodes (8): _even(), _photo(), _photo_time(), Prepared, _rate(), _srgb(), _video(), _video_time()

### Community 74 - "public.media_items"
Cohesion: 0.15
Nodes (11): public.embeddings, public.media_analyses, public.media_items, public.add_media(), public.finish_upload(), public.remove_upload(), public.remove_upload(), public.restart_progress() (+3 more)

### Community 75 - "docs/README.md"
Cohesion: 0.18
Nodes (3): ADR-0015: Definition of production-ready, Decision, CONTEXT: glossary

### Community 76 - "MusicAnalysis"
Cohesion: 0.11
Nodes (12): Hit, MusicAnalysis, Window, _best_paths(), _cut_times(), _make_room(), _pace(), test_the_last_bar_is_not_lost_to_rounding() (+4 more)

### Community 78 - "health.test.ts"
Cohesion: 0.28
Nodes (6): GET(), Act, EDL, MusicRef, ReelmakerSchemas, Slot

### Community 79 - "privacy/page.tsx"
Cohesion: 0.40
Nodes (5): KEPT, metadata, Privacy(), SERVICES, Table()

### Community 81 - "numpy"
Cohesion: 0.07
Nodes (29): beats_per_bar(), cut_points(), analyse(), load_audio(), find_beats(), _model(), find_hits(), _listen() (+21 more)

### Community 82 - "Moment"
Cohesion: 0.15
Nodes (11): EDL, Moment, MusicRef, Slot, _edl(), _frames(), _parts(), _share_out() (+3 more)

### Community 84 - "runner.py"
Cohesion: 0.10
Nodes (21): Job, JobQueue, sweep(), SweepResult, connect(), db(), project(), add() (+13 more)

### Community 86 - "ERD.md"
Cohesion: 0.50
Nodes (3): ERD: Supabase Postgres schema, Invariants, RLS policies (summary)

### Community 90 - "web/package.json"
Cohesion: 0.05
Nodes (46): config, dependencies, @aws-sdk/client-s3@3.1200.0, @aws-sdk/s3-request-presigner@3.1200.0, react@19.3.1, react-dom@19.3.1, @reelmaker/schemas@workspace:*, @supabase/supabase-js@2.121.0 (+38 more)

### Community 93 - "ARCHITECTURE"
Cohesion: 0.17
Nodes (12): 1. Principles, 2. Components and deployment, 3.1 Upload → analysis → director's notes, 3.2 First cut, 3.3 Refinement, 3.4 Export, 3. Key flows, 4. Repository layout (monorepo) (+4 more)

### Community 94 - "public.profiles"
Cohesion: 0.22
Nodes (13): public.allowlist, public.is_admin(), public.is_allowlisted(), public.profiles, drop_password, handle_confirmed_user, public.drop_password(), public.handle_confirmed_user() (+5 more)

### Community 95 - "20261231000000_initial_schema.sql"
Cohesion: 0.21
Nodes (17): edit_versions_immutable, public.app_settings, public.chat_messages, public.director_notes, public.edit_versions, public.faces, public.feedback, public.is_project_owner() (+9 more)

### Community 97 - "ADR-0007: Three music modes, one pipeline; library default; no manual BPM"
Cohesion: 0.50
Nodes (4): ADR-0007: Three music modes, one pipeline; library default; no manual BPM, Consequences, Context, Decision

### Community 98 - "ADR-0025: A quick review of the AI's suggested moments before the first cut"
Cohesion: 0.50
Nodes (4): ADR-0025: A quick review of the AI's suggested moments before the first cut, Consequences, Context, Decision

### Community 99 - "UX: screens and interactions (mobile-first)"
Cohesion: 0.50
Nodes (4): Interaction rules, Screens, UX: screens and interactions (mobile-first), Visual vocabulary (v1, [ADR-0013](adr/0013-visual-vocabulary.md))

### Community 100 - "reels.ts"
Cohesion: 0.19
Nodes (16): GET(), makeReel(), FinishedReel(), renew(), ReelMaker(), ask(), fileName(), isShort() (+8 more)

### Community 101 - "export_schemas.py"
Cohesion: 0.21
Nodes (5): render(), Act, test_act_rejects_a_share_outside_the_reel(), test_act_rejects_unknown_fields_such_as_timings(), test_schema_export_is_deterministic_and_contains_every_model()

### Community 103 - "dependencies"
Cohesion: 0.19
Nodes (7): _analyse(), analyse_song(), _prepare(), _saved_window(), make_preview(), waveform(), test_the_waveform_shows_how_loud_each_half_second_is()

### Community 104 - "public.jobs"
Cohesion: 0.18
Nodes (9): public.cost_ledger, public.dead_letters, public.jobs, fail_song_of_dead_job, end_drive_job, public.end_drive_job(), public.end_import(), public.import_drive() (+1 more)

### Community 105 - "ADR-0026: Our own section finder replaces All-In-One"
Cohesion: 0.50
Nodes (4): ADR-0026: Our own section finder replaces All-In-One, Consequences, Context, Decision

### Community 106 - "SongPicker"
Cohesion: 0.19
Nodes (14): chooseSection(), songLink(), SongPart(), SongPicker(), choose(), glide(), onScroll(), pixels() (+6 more)

### Community 107 - "public.create_project"
Cohesion: 0.40
Nodes (3): public.audit_log, public.create_project(), public.reels_left()

### Community 109 - "public.finish_upload"
Cohesion: 0.50
Nodes (3): fail_media_of_dead_job, public.fail_media_of_dead_job(), public.finish_upload()

### Community 110 - "test_every_reel_keeps_the_rules"
Cohesion: 0.28
Nodes (4): TooLittleMedia, lands_on(), test_any_taps_give_a_reel_that_keeps_the_rules(), test_every_reel_keeps_the_rules()

### Community 113 - "ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness"
Cohesion: 0.50
Nodes (3): ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness, Consequences, Decision

## Knowledge Gaps
- **4 isolated node(s):** `ADR-0029`, `reelmaker-worker`, `GRAPHIFY_QUERY_LOG_DISABLE`, `uv`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 633 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **33 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ARCHITECTURE` connect `ARCHITECTURE` to `ARCHITECTURE.md`?**
  _High betweenness centrality (0.079) - this node is a cross-community bridge._
- **Are the 33 inferred relationships involving `MemoryStorage` (e.g. with `test_a_file_google_keeps_back_is_named()` and `test_a_folder_is_copied()`) actually correct?**
  _`MemoryStorage` has 33 INFERRED edges - model-reasoned connections that need verification._
- **What connects `ADR-0029`, `reelmaker-worker`, `GRAPHIFY_QUERY_LOG_DISABLE` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `UX: screens and interactions (mobile-first)` be split into smaller, more focused modules?**
  _Cohesion score 0.08943089430894309 - nodes in this community are weakly interconnected._
- **Why does `Storage` connect `reel.py` to `test_render.py`, `handlers/music.py`, `test_ingest.py`, `test_drive.py`, `runner.py`, `ARCHITECTURE`, `dependencies`?**
  _High betweenness centrality (0.074) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `drain()` (e.g. with `JobQueue` and `Storage`) actually correct?**
  _`drain()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `with` be split into smaller, more focused modules?**
  _Cohesion score 0.05203619909502263 - nodes in this community are weakly interconnected._