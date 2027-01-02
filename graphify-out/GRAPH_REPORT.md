# Graph Report - reel_maker  (2027-01-02)

## Corpus Check
- 245 files · ~96,652 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: (none) 12, .example 1, .csv 1)

## Summary
- 1918 nodes · 4361 edges · 136 communities (100 shown, 36 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 210 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3d661688`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- UX: screens and interactions (mobile-first)
- public.restart_progress
- with
- sign.ts
- pytest
- ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)
- ADR-0006: Google sign-in with magic-link fallback; invite allow-list
- worker-api
- compilerOptions
- BadFile
- handlers/music.py
- BUDGET (₹3,000/month cap; ~₹88/USD; researched 2026-12-30, verify)
- drive.ts
- ADR-0034: Google Photos files are copied while the page is open
- shots.ts
- AI MODELS
- PRD: reelmaker v1
- updates
- package.json
- pull_request_template.md
- test_simple_cut.py
- CLAUDE.md: reelmaker
- docs/README.md
- json
- GIT WORKFLOW: AI implements via PRs, you merge
- runner.py
- main.py
- MusicAnalysis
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
- files.ts
- M0 spikes plan
- public.jobs
- AGENTS.md: reelmaker (for Codex, Cursor, Gemini CLI and other agents)
- SP2 findings: music (2026-12-31)
- ADR-0017: Export and delivery
- SP6 findings: uploads from a phone (2027-01-01)
- rls.test.sql
- postcss.config.mjs
- media-grid.tsx
- pnpm-workspace.yaml
- test_ingest.py
- handlers/drive.py
- Supabase
- reelmaker-worker
- simple_cut.py
- edit.py
- graphify
- song-upload.tsx
- CutTapper
- test_purity.py
- ARCHITECTURE.md
- reel-maker.tsx
- ADR-0024: The user can choose the song section before the reel is made
- reel.py
- test_music.py
- public.media_items
- docs/README.md
- public
- next
- privacy/page.tsx
- pg_temp.asked
- song
- google-photos.tsx
- runner.py
- ERD.md
- web/package.json
- songs.test.sql
- test_edit.py
- public.profiles
- 20261231000000_initial_schema.sql
- test_purity.py
- app/layout.tsx
- index.ts
- UX: screens and interactions (mobile-first)
- photos.ts
- EDIT ENGINE: AI director, code editor
- pathlib
- public.jobs
- TooLittleMedia
- shot-editor.tsx
- test_edit.py
- applyOp
- SP4 findings: smart crop and render (2026-12-31)
- pytest
- numpy
- createClient
- app/layout.tsx
- public.enqueue
- projects.ts
- schemas/package.json
- Shared
- ADR-0004: Fast first cut + chat refinement + optional director's notes
- 0013-visual-vocabulary.md
- MEDIA PIPELINE
- ADR-0037: Files that come later are put into the reel, not into a new one
- SongPicker
- ADR-0031: Cuts follow the song's hits, not only its beats
- ADR-0036: Change single shots in a finished reel, already in M1
- 0015-production-ready-definition.md
- ADR-0025: A quick review of the AI's suggested moments before the first cut
- ADR-0007: Three music modes, one pipeline; library default; no manual BPM
- ADR-0033: Import from a pasted Google Drive link, moved into M1
- ADR-0025: A quick review of the AI's suggested moments before the first cut
- ADR-0005: Media sources: device, then Google Drive, then Google Photos

## God Nodes (most connected - your core abstractions)
1. `MemoryStorage` - 48 edges
2. `drain()` - 42 edges
3. `createClient()` - 38 edges
4. `ShotEditor()` - 37 edges
5. `public.projects` - 37 edges
6. `BadFile` - 36 edges
7. `simple_cut()` - 31 edges
8. `Uploader()` - 27 edges
9. `prepare()` - 26 edges
10. `public.media_items` - 26 edges

## Surprising Connections (you probably didn't know these)
- `9. Progress and download` --references--> `make_reel()`  [INFERRED]
  docs/plans/M1-walking-skeleton.md → services/worker/reelmaker_worker/jobs/handlers/reel.py
- `1. Principles` --references--> `Storage`  [INFERRED]
  docs/ARCHITECTURE.md → services/worker/reelmaker_worker/storage.py
- `5. Ingest` --references--> `Storage`  [INFERRED]
  docs/plans/M1-walking-skeleton.md → services/worker/reelmaker_worker/storage.py
- `8. Render and export` --references--> `simple_cut()`  [INFERRED]
  docs/plans/M1-walking-skeleton.md → services/worker/reelmaker_worker/engine/simple_cut.py
- `1. Inputs` --references--> `MusicAnalysis`  [INFERRED]
  docs/EDIT_ENGINE.md → services/worker/reelmaker_worker/domain/music.py

## Import Cycles
- None detected.

## Communities (136 total, 36 thin omitted)

### Community 0 - "UX: screens and interactions (mobile-first)"
Cohesion: 0.09
Nodes (15): accepted(), both(), either(), term(), problem(), web_packages(), content_problem(), find_problems() (+7 more)

### Community 1 - "public.restart_progress"
Cohesion: 0.21
Nodes (12): public.remove_upload(), public.fail_song_of_dead_job(), public.forget_song_preview(), forget_user_cuts, public.choose_cuts(), public.forget_user_cuts(), public.end_reel_job(), public.remove_upload() (+4 more)

### Community 2 - "with"
Cohesion: 0.05
Nodes (51): concurrency, cancel-in-progress, group, runs-on, steps, timeout-minutes, runs-on, steps (+43 more)

### Community 3 - "sign.ts"
Cohesion: 0.13
Nodes (21): answer(), maxDuration, POST(), POST(), POST(), counted(), PART_BYTES, pendingFile() (+13 more)

### Community 4 - "pytest"
Cohesion: 0.15
Nodes (18): add_song(), render_segment(), ffmpeg(), frame(), loudness(), packets(), probe(), reel() (+10 more)

### Community 5 - "ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)"
Cohesion: 0.22
Nodes (9): Later (not v1), M0: Foundations + spikes (~2 weeks), M1: Walking skeleton (~2–3 weeks), M2: The AI director (~3–4 weeks), M3: Refinement (~3 weeks), M4: Polish + music modes (~3 weeks), M5: Import sources (~2 weeks), M6: Production hardening + launch (~2–3 weeks) (+1 more)

### Community 6 - "ADR-0006: Google sign-in with magic-link fallback; invite allow-list"
Cohesion: 0.17
Nodes (9): ADR-0006: Google sign-in with magic-link fallback; invite allow-list, Consequences, Decision, ADR-0014: Privacy by design and retention, Consequences, Decision, ADR-0022: Privacy basics in M1; editing ends with the media; email invites only, Consequences (+1 more)

### Community 7 - "worker-api"
Cohesion: 0.05
Nodes (45): context, dockerfile, target, AI_PROVIDER, CONTACT_EMAIL, DATABASE_URL, GOOGLE_CLIENT_ID, GOOGLE_DRIVE_API_KEY (+37 more)

### Community 8 - "compilerOptions"
Cohesion: 0.10
Nodes (19): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+11 more)

### Community 9 - "BadFile"
Cohesion: 0.10
Nodes (29): _even(), _photo(), _photo_time(), prepare(), Prepared, _rate(), _srgb(), _video() (+21 more)

### Community 10 - "handlers/music.py"
Cohesion: 0.08
Nodes (26): 10. Retention and deletion, 11. Staging and observability, 12. End-to-end test, 1. Invite-only sign-in, 2. Projects and consent, 3. Device upload, 4. Job queue, 5. Ingest (+18 more)

### Community 11 - "BUDGET (₹3,000/month cap; ~₹88/USD; researched 2026-12-30, verify)"
Cohesion: 0.13
Nodes (12): ADR-0003: Budget ₹3,000/month, enforced, Consequences, Context, Decision, ADR-0021: ₹3,000 covers all spend; ₹700 AI cap, Consequences, Decision, 1. Monthly cost at 30 reels/month (after launch) (+4 more)

### Community 12 - "drive.ts"
Cohesion: 0.29
Nodes (11): importDrive(), DriveFolder(), submit(), SourceLabel(), DriveImport, driveProblem(), importSummary(), parseFolder() (+3 more)

### Community 13 - "ADR-0034: Google Photos files are copied while the page is open"
Cohesion: 0.19
Nodes (8): ADR-0034: Google Photos files are copied while the page is open, Consequences, Context, Decision, ADR-0035: Leaving a file out keeps the rest of the reel, Consequences, Context, Decision

### Community 14 - "shots.ts"
Cohesion: 0.12
Nodes (29): apply(), change(), applyOp(), arrange(), fill(), check(), EditOp, fits() (+21 more)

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
Cohesion: 0.15
Nodes (32): simple_cut(), cut(), cuts_of(), lands_on(), photos(), song(), test_a_big_trip_is_covered_from_start_to_end(), test_a_break_in_the_beat_keeps_the_pace() (+24 more)

### Community 21 - "CLAUDE.md: reelmaker"
Cohesion: 0.25
Nodes (7): Architecture rules, Before you change anything, CLAUDE.md: reelmaker, Commands (target), Git and GitHub (see docs/GIT_WORKFLOW.md), Safety and cost, Skills

### Community 22 - "docs/README.md"
Cohesion: 0.50
Nodes (3): ADR-0002: Owner + invited friends; production-ready portfolio project, Consequences, Decision

### Community 23 - "json"
Cohesion: 0.22
Nodes (5): render(), Act, test_act_rejects_a_share_outside_the_reel(), test_act_rejects_unknown_fields_such_as_timings(), test_schema_export_is_deterministic_and_contains_every_model()

### Community 24 - "GIT WORKFLOW: AI implements via PRs, you merge"
Cohesion: 0.05
Nodes (30): ADR-0016: Agent context = intent docs + Graphify graph + CLAUDE.md/AGENTS.md, Consequences, Decision, ADR-0018: Development process, Decision, ADR-0019: Public GitHub repo, Consequences, Context (+22 more)

### Community 25 - "runner.py"
Cohesion: 0.50
Nodes (4): ADR-0030: The user's own song with two exports is the default, Consequences, Context, Decision

### Community 27 - "MusicAnalysis"
Cohesion: 0.11
Nodes (12): beats_per_bar(), cut_points(), Hit, MusicAnalysis, Window, _best_paths(), _cut_times(), _make_room() (+4 more)

### Community 28 - "PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))"
Cohesion: 0.29
Nodes (7): 1. Reliability, 2. Observability, 3. Testing, 4. Delivery, 5. Operations, 6. UX quality bar, PRODUCTION READINESS ([ADR-0015](adr/0015-production-ready-definition.md))

### Community 29 - "RESOURCES (verify licences and activity before depending)"
Cohesion: 0.29
Nodes (7): AI, Dev methodology and agent context, Infrastructure, Music and editing references, Music licensing, RESOURCES (verify licences and activity before depending), Vision models (CPU)

### Community 30 - "uploader.tsx"
Cohesion: 0.16
Nodes (25): addFiles(), removeFile(), ask(), createUppy(), FileList(), finished(), isVisibleAndOnline(), sleep() (+17 more)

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

### Community 39 - "files.ts"
Cohesion: 0.12
Nodes (15): canRemove(), fileState(), isMoving(), Kind, KINDS, mergeRows(), ofKind(), PROBLEMS (+7 more)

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

### Community 48 - "media-grid.tsx"
Cohesion: 0.25
Nodes (9): Home(), createProject(), ProjectsLayout(), NewProject(), Page(), SubmitButton(), NOT_INVITED, isInvited() (+1 more)

### Community 56 - "test_ingest.py"
Cohesion: 0.05
Nodes (59): drain(), as_user(), db(), MemoryStorage, project(), storage(), ask(), file() (+51 more)

### Community 58 - "handlers/drive.py"
Cohesion: 0.09
Nodes (17): _claims(), _copy(), drive_from_env(), import_drive(), _is_last_try(), Drive, DriveError, DriveFile (+9 more)

### Community 59 - "Supabase"
Cohesion: 0.50
Nodes (3): Hosted projects, Supabase, Try sign-in locally

### Community 62 - "simple_cut.py"
Cohesion: 0.13
Nodes (7): Moment, MusicRef, _edl(), _frames(), _parts(), _share_out(), media()

### Community 63 - "edit.py"
Cohesion: 0.14
Nodes (19): InsertSlot, MoveSlot, ReplaceSlot, ResizeSlot, Slot, apply_edits(), _arrange(), fill() (+11 more)

### Community 64 - "graphify"
Cohesion: 0.50
Nodes (3): GRAPHIFY_QUERY_LOG_DISABLE, uv, graphify

### Community 65 - "song-upload.tsx"
Cohesion: 0.20
Nodes (15): finishSong(), startSong(), AutoRefresh(), useRefresh(), persist(), send(), sleep(), SongUpload() (+7 more)

### Community 66 - "CutTapper"
Cohesion: 0.14
Nodes (21): chooseCuts(), CutsChoice(), automatic(), CutTapper(), finish(), interrupt(), play(), save() (+13 more)

### Community 67 - "test_purity.py"
Cohesion: 0.33
Nodes (5): Consequences, Licence, Method, Results, SP3 findings: faces (2026-12-31)

### Community 68 - "ARCHITECTURE.md"
Cohesion: 0.09
Nodes (18): ADR-0008: Hybrid: AI directs meaning, code edits timing, Consequences, Decision, ADR-0009: Next.js + Supabase + R2 + Python workers, Consequences, Decision, ADR-0027: Workers run on Modal, Consequences (+10 more)

### Community 69 - "reel-maker.tsx"
Cohesion: 0.11
Nodes (32): leaveOut(), makeReel(), Project(), Icon(), PATHS, MediaGrid(), useLeaveOut(), toggle() (+24 more)

### Community 71 - "ADR-0024: The user can choose the song section before the reel is made"
Cohesion: 0.50
Nodes (4): ADR-0024: The user can choose the song section before the reel is made, Consequences, Context, Decision

### Community 72 - "reel.py"
Cohesion: 0.19
Nodes (8): EDL, TooLittleMedia, _cut(), _edit(), make_reel(), _render(), _save(), _segments()

### Community 73 - "test_music.py"
Cohesion: 0.23
Nodes (9): section(), source(), test_a_bad_song_is_skipped_with_a_reason(), test_a_replaced_song_is_not_analysed(), test_a_song_is_analysed_once_per_file(), test_a_song_without_a_preview_is_skipped_too(), fail(), upload() (+1 more)

### Community 74 - "public.media_items"
Cohesion: 0.14
Nodes (16): public.embeddings, public.media_items, public.add_media(), public.finish_upload(), fail_media_of_dead_job, public.fail_media_of_dead_job(), public.finish_upload(), end_drive_job (+8 more)

### Community 76 - "public"
Cohesion: 0.21
Nodes (9): public.audio_sources, public.library_tracks, public.music_analyses, forget_song_preview, public.choose_section(), public.song_section(), public.song_hits(), public.reel_hits() (+1 more)

### Community 78 - "next"
Cohesion: 0.35
Nodes (7): cookieOptions, supabaseEnv(), config, proxy(), PUBLIC, visit(), @supabase/ssr

### Community 79 - "privacy/page.tsx"
Cohesion: 0.40
Nodes (5): KEPT, metadata, Privacy(), SERVICES, Table()

### Community 81 - "song"
Cohesion: 0.18
Nodes (11): best_windows(), find_sections(), song(), grid(), test_a_beat_that_starts_too_late_gives_no_window(), test_a_section_change_is_found_on_its_downbeat(), test_a_song_of_barely_a_minute_still_gets_a_window(), test_at_most_five_windows_that_differ_and_fit() (+3 more)

### Community 82 - "google-photos.tsx"
Cohesion: 0.17
Nodes (17): addPhotos(), choose(), copy(), Google, google(), GooglePhotos(), copyAll(), worker() (+9 more)

### Community 84 - "runner.py"
Cohesion: 0.05
Nodes (32): ingest(), _skip(), _analyse(), analyse_song(), _prepare(), _saved_window(), Job, JobQueue (+24 more)

### Community 86 - "ERD.md"
Cohesion: 0.50
Nodes (3): ERD: Supabase Postgres schema, Invariants, RLS policies (summary)

### Community 90 - "web/package.json"
Cohesion: 0.05
Nodes (51): config, dependencies, @aws-sdk/client-s3@3.1200.0, @aws-sdk/lib-storage@3.1200.0, @aws-sdk/s3-request-presigner@3.1200.0, @dnd-kit/core@6.3.1, @dnd-kit/sortable@10.0.0, next@16.5.3 (+43 more)

### Community 93 - "test_edit.py"
Cohesion: 0.17
Nodes (12): 1. Principles, 2. Components and deployment, 3.1 Upload → analysis → director's notes, 3.2 First cut, 3.3 Refinement, 3.4 Export, 3. Key flows, 4. Repository layout (monorepo) (+4 more)

### Community 94 - "public.profiles"
Cohesion: 0.15
Nodes (16): public.allowlist, public.audit_log, public.is_admin(), public.is_allowlisted(), public.profiles, drop_password, handle_confirmed_user, public.drop_password() (+8 more)

### Community 95 - "20261231000000_initial_schema.sql"
Cohesion: 0.21
Nodes (18): edit_versions_immutable, public.app_settings, public.chat_messages, public.cost_ledger, public.director_notes, public.edit_versions, public.faces, public.feedback (+10 more)

### Community 98 - "index.ts"
Cohesion: 0.16
Nodes (11): GET(), Act, EditOps, EDL, InsertSlot, MoveSlot, MusicRef, ReelmakerSchemas (+3 more)

### Community 99 - "UX: screens and interactions (mobile-first)"
Cohesion: 0.50
Nodes (4): Interaction rules, Screens, UX: screens and interactions (mobile-first), Visual vocabulary (v1, [ADR-0013](adr/0013-visual-vocabulary.md))

### Community 100 - "photos.ts"
Cohesion: 0.21
Nodes (11): CopyProblem, hasFailed(), isGooglesFile(), isReady(), isVideo(), openPicked(), photosProblem(), PickedItem (+3 more)

### Community 101 - "EDIT ENGINE: AI director, code editor"
Cohesion: 0.33
Nodes (6): 1. Inputs, 2. Solver steps, 3. EDL (output), schema `edl@1`, 5. Refinement LLM contract, 6. Tests, EDIT ENGINE: AI director, code editor

### Community 103 - "pathlib"
Cohesion: 0.09
Nodes (11): _facts(), join(), _loudness(), run(), find_beats(), _model(), make_preview(), waveform() (+3 more)

### Community 104 - "public.jobs"
Cohesion: 0.28
Nodes (7): public.dead_letters, public.jobs, end_reel_job, public.make_reel(), public.make_reel(), public.make_reel(), public.edit_reel()

### Community 105 - "TooLittleMedia"
Cohesion: 0.50
Nodes (4): ADR-0026: Our own section finder replaces All-In-One, Consequences, Context, Decision

### Community 106 - "shot-editor.tsx"
Cohesion: 0.12
Nodes (30): editReel(), picture(), animateLayoutChanges(), fileOf(), Gap(), inSeconds(), insideGrid(), Loop() (+22 more)

### Community 107 - "test_edit.py"
Cohesion: 0.27
Nodes (6): EditOps, edit(), reel(), test_a_change_touches_only_its_neighbours(), test_a_new_id_is_safe_in_a_file_name(), test_any_changes_keep_the_rules()

### Community 108 - "applyOp"
Cohesion: 0.21
Nodes (11): GET(), KEYS, GET(), PROBLEMS, STATUS_LABELS, UUID, fileName(), Variant (+3 more)

### Community 109 - "SP4 findings: smart crop and render (2026-12-31)"
Cohesion: 0.13
Nodes (12): ADR-0012: Input limits and speed targets, Decision, ADR-0028: Larger working copies for landscape clips above 1080p, Consequences, Context, Decision, Consequences, Crop results (+4 more)

### Community 110 - "pytest"
Cohesion: 0.22
Nodes (9): analyse(), load_audio(), test_a_song_is_understood(), test_common_audio_files_can_be_read(), test_files_without_sound_are_refused(), test_songs_of_the_wrong_length_are_refused(), test_sound_without_a_beat_is_refused(), test_a_damaged_song_keeps_the_timing_too() (+1 more)

### Community 111 - "numpy"
Cohesion: 0.26
Nodes (8): find_hits(), _listen(), click(), test_a_break_in_the_beat_is_counted_on(), test_a_hit_moves_onto_a_strong_sound_nearby(), test_bright_parts_are_marked(), test_hits_are_the_beats_and_the_points_between(), test_two_beats_on_the_same_sound_give_one_hit()

### Community 112 - "createClient"
Cohesion: 0.25
Nodes (11): confirmLink(), emailLink(), signInWithGoogle(), signOut(), GET(), SignIn(), authMessage(), AuthProblem (+3 more)

### Community 113 - "app/layout.tsx"
Cohesion: 0.50
Nodes (3): ADR-0010: Gemini for all AI roles, behind an adapter, with an evaluation harness, Consequences, Decision

### Community 114 - "public.enqueue"
Cohesion: 0.24
Nodes (6): public.enqueue(), fail_song_of_dead_job, public.enqueue(), public.finish_song(), public.song_uploads, public.start_song()

### Community 117 - "projects.ts"
Cohesion: 0.19
Nodes (7): nextConfig, vitest@5.1.2, Projects(), reelsLeftText(), statusLabel(), root, vitest

### Community 118 - "schemas/package.json"
Cohesion: 0.20
Nodes (10): devDependencies, json-schema-to-typescript@16.0.0, exports, name, private, scripts, generate, type (+2 more)

### Community 120 - "ADR-0004: Fast first cut + chat refinement + optional director's notes"
Cohesion: 0.50
Nodes (3): ADR-0004: Fast first cut + chat refinement + optional director's notes, Consequences, Decision

### Community 121 - "0013-visual-vocabulary.md"
Cohesion: 0.50
Nodes (3): ADR-0013: Five-part brief and a small v1 visual vocabulary, Consequences, Decision

### Community 122 - "MEDIA PIPELINE"
Cohesion: 0.29
Nodes (7): 1. Sources ([ADR-0005](adr/0005-media-sources.md)), 2. Limits and formats, 3. Ingest job (per item), 4. Analysis, 5. Rendering ([ADR-0013](adr/0013-visual-vocabulary.md)), 6. Performance budget (100 files, ~2 GB), MEDIA PIPELINE

### Community 123 - "ADR-0037: Files that come later are put into the reel, not into a new one"
Cohesion: 0.40
Nodes (4): ADR-0037: Files that come later are put into the reel, not into a new one, Consequences, Context, Decision

### Community 124 - "SongPicker"
Cohesion: 0.14
Nodes (19): chooseSection(), ChosenFile, FileAnswer, PhotoAnswer, REEL_PROBLEMS, SONG_PROBLEMS, songLink(), SongPicker() (+11 more)

### Community 125 - "ADR-0031: Cuts follow the song's hits, not only its beats"
Cohesion: 0.50
Nodes (4): ADR-0031: Cuts follow the song's hits, not only its beats, Consequences, Context, Decision

### Community 126 - "ADR-0036: Change single shots in a finished reel, already in M1"
Cohesion: 0.40
Nodes (4): ADR-0036: Change single shots in a finished reel, already in M1, Consequences, Context, Decision

### Community 131 - "ADR-0025: A quick review of the AI's suggested moments before the first cut"
Cohesion: 0.50
Nodes (4): ADR-0025: A quick review of the AI's suggested moments before the first cut, Consequences, Context, Decision

### Community 132 - "ADR-0007: Three music modes, one pipeline; library default; no manual BPM"
Cohesion: 0.50
Nodes (4): ADR-0007: Three music modes, one pipeline; library default; no manual BPM, Consequences, Context, Decision

### Community 133 - "ADR-0033: Import from a pasted Google Drive link, moved into M1"
Cohesion: 0.50
Nodes (4): ADR-0033: Import from a pasted Google Drive link, moved into M1, Consequences, Context, Decision

### Community 134 - "ADR-0025: A quick review of the AI's suggested moments before the first cut"
Cohesion: 0.50
Nodes (4): ADR-0029: A shorter reel when the media can't fill 60 seconds, Consequences, Context, Decision

### Community 135 - "ADR-0005: Media sources: device, then Google Drive, then Google Photos"
Cohesion: 0.67
Nodes (3): ADR-0005: Media sources: device, then Google Drive, then Google Photos, Consequences, Decision

## Knowledge Gaps
- **4 isolated node(s):** `reelmaker-worker`, `GRAPHIFY_QUERY_LOG_DISABLE`, `uv`, `ADR-0029`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 729 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **36 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `EDIT ENGINE: AI director, code editor` connect `EDIT ENGINE: AI director, code editor` to `shots.ts`, `docs/README.md`?**
  _High betweenness centrality (0.309) - this node is a cross-community bridge._
- **Are the 38 inferred relationships involving `MemoryStorage` (e.g. with `test_a_file_google_keeps_back_is_named()` and `test_a_folder_is_copied()`) actually correct?**
  _`MemoryStorage` has 38 INFERRED edges - model-reasoned connections that need verification._
- **What connects `reelmaker-worker`, `GRAPHIFY_QUERY_LOG_DISABLE`, `uv` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `UX: screens and interactions (mobile-first)` be split into smaller, more focused modules?**
  _Cohesion score 0.09146341463414634 - nodes in this community are weakly interconnected._
- **Why does `4. Edit operations (refinement vocabulary)` connect `shots.ts` to `EDIT ENGINE: AI director, code editor`?**
  _High betweenness centrality (0.273) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `drain()` (e.g. with `JobQueue` and `Storage`) actually correct?**
  _`drain()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `with` be split into smaller, more focused modules?**
  _Cohesion score 0.05203619909502263 - nodes in this community are weakly interconnected._