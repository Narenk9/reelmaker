# M1 walking skeleton implementation plan

> **For agentic workers:** use `superpowers:executing-plans` with `tdd`, one PR per slice. Steps use checkbox syntax for tracking.

**Goal:** an invited friend makes a basic beat-synced reel end to end on a phone.
**Architecture:** the web app signs users in, presigns uploads and queues work through database functions. The worker drains a Postgres queue, ingests media, cuts on downbeats with a pure function, and renders with ffmpeg. There is no AI in M1.
**Spec:** [ROADMAP](../ROADMAP.md) M1, [ARCHITECTURE](../ARCHITECTURE.md), [ERD](../ERD.md), [MEDIA_PIPELINE](../MEDIA_PIPELINE.md), [PRIVACY_SECURITY](../PRIVACY_SECURITY.md)

## Global constraints
- The service role is used **only in workers**. The web app acts as the signed-in user, under RLS.
- Every client write arrives with its grant, policy and isolation test in the same PR.
- `domain/` and `engine/` stay pure. Every job is idempotent, retried with backoff, and dead-lettered.
- R2 is private: upload and preview URLs last ≤ 15 min, export downloads ≤ 1h.
- Limits: ≤ 200 files and ≤ 4 GB per project. Presets and wording not in the docs need the owner's OK.

## Needs first
SP4 (render settings), SP5 (host) and SP6 (upload). Slices 1, 2, 4 and 7 can start before them.

## Questions for the owner
1. **Too little media:** answered. The reel is shorter, ends on a downbeat and the UI says why ([ADR-0029](../adr/0029-shorter-reel.md)). The shortest allowed length is still open.
2. **First library track:** not needed. M1 uses the user's own song with two exports ([ADR-0030](../adr/0030-own-song-first.md)).
3. **Wording:** the consent text, the minimum age of 18 and the privacy page are approved. Still needed: a contact email, and the song rights checkbox and start time card wording.

## Review focus
- A HEIC photo with rotation metadata appears upright.
- A corrupt file is skipped with its name shown, and the reel still completes.
- Tapping "make my reel" twice produces one job.
- A worker killed mid-render is recovered by the sweeper, without a duplicate export.
- A revoked friend with a live session can no longer upload.

## Slices

### 1. Invite-only sign-in
**Files:** `supabase/migrations/*_auth.sql`, `supabase/tests/auth.test.sql`, `apps/web/src/app/(auth)/`, `apps/web/src/lib/supabase/`
**Produces:** a trigger on `auth.users` that creates `profiles`; `is_allowlisted()` already exists.
- [x] pgTAP: an invited email gets a profile and becomes `active`; an uninvited email gets no access; matching ignores case; a revoked user loses access at once
- [x] Implement Google and magic-link sign-in with the UX.md labels, then the "not invited" screen. Real Google sign-in is tried in slice 11, once there is an app address
- [x] pgTAP passes, `make check` passes

### 2. Projects and consent
**Files:** `supabase/migrations/*_projects.sql`, `supabase/tests/projects.test.sql`, `apps/web/src/app/projects/`
**Produces:** `create_project(title text, consent boolean) returns uuid`
- [x] pgTAP: rejected without consent; rejected for a non-allow-listed user; rejected past `quota_reels_month`; another user can't see it
- [x] Implement the function, the projects list and "New reel". The privacy page ships here, because the consent screen links to it

### 3. Device upload
**Files:** `apps/web/src/lib/storage/sign.ts`, `apps/web/src/app/api/uploads/`, `apps/web/src/components/uploader.tsx`
**Consumes:** `create_project`. **Produces:** `media_items` rows with `original_key = projects/<project_id>/originals/<media_id>`
- [x] pgTAP: another user's project, the 201st file and a total over 4 GB are refused. Vitest: URLs expire in ≤ 15 min; keys can't escape the project prefix
- [x] Implement multipart signing and the finish check, then the Uppy screen with progress per file
- [x] Restart failed files when the page is shown again or the connection returns, and show the "keep this page open" note ([SP6](../spikes/SP6.md))

### 4. Job queue
**Files:** `reelmaker_worker/jobs/queue.py`, `jobs/sweeper.py`, `tests/integration/test_queue.py`, `supabase/migrations/*_enqueue.sql`
**Produces:** `claim(worker_id: str) -> Job | None`, `succeed(job: Job) -> bool`, `fail(job: Job, error: str) -> bool` (false if the job now belongs to another worker), `sweep(conn, now: datetime) -> SweepResult`; SQL `enqueue(project uuid, job_type text, key text) returns uuid`, which checks ownership, an allowed list of job types, and that `key` names something real in the project
- [x] Integration: two workers never claim the same job; the same key queues once; failures back off and end as `dead` at `max_attempts`; stale locks return to the queue; a client can't enqueue for another user's project
- [x] Implement with `FOR UPDATE SKIP LOCKED`

### 5. Ingest
**Files:** `reelmaker_worker/media/prepare.py`, `jobs/handlers/ingest.py`, `jobs/runner.py`, `storage.py`, `tests/media/`, `supabase/migrations/*_ingest.sql`; ffmpeg is added to `services/worker/Dockerfile`
**Consumes:** the queue, Storage. **Produces:** `ingest(media_id, conn, storage) -> None`, which writes proxy, thumbnail and metadata
- [x] Tests on small generated files: HEIC, rotated MOV, HDR, variable frame rate, and a text file renamed `.jpg`
- [x] Tests: proxy and thumbnail contain **no EXIF or GPS**; a second run changes nothing; a bad file becomes `skipped` with a reason; a file whose job ends as `dead` becomes `failed`, also when its worker was killed; duplicates within a project are dropped
- [x] Queue each file when its upload finishes. Running jobs say they are alive every minute, for up to an hour, because a long 4K clip can take more than 15 minutes
- [x] Implement `Storage` (R2 adapter plus an in-memory one for tests) and the handler

### 6. Your own song
**Files:** `apps/web/src/components/song-upload.tsx`, `reelmaker_worker/domain/music.py`, `reelmaker_worker/music/beats.py`, `reelmaker_worker/music/sections.py`, `jobs/handlers/music.py`
**Consumes:** the upload signing from slice 3. **Produces:** an `audio_sources` row with `kind = platform_sync`, and `MusicAnalysis(bpm, beats, downbeats, sections, windows)`, cached by checksum
- [x] Tests: no upload without the rights checkbox and a song title, and the checkbox is in `audit_log`; another user can't read the song or its analysis; a file that isn't audio, or is shorter than 60s, is refused with a clear message
- [x] Tests on generated audio: downbeats are a subset of beats and strictly increasing; the best window starts on a downbeat and skips a quiet intro
- [x] Implement with Beat This! and our section finder. M1 uses the best window; the picker is M2

### 7. Beat-synced cut
**Files:** `reelmaker_worker/domain/edl.py`, `reelmaker_worker/engine/simple_cut.py`, `tests/engine/test_simple_cut.py`
**Produces:** `EDL`, `Slot`, and `simple_cut(moments, music: MusicAnalysis, window: Window, audio_key: str) -> EDL`. It has no random choices, so it needs no seed
- [x] The music analysis marks hits and how bright the song is there ([ADR-0031](../adr/0031-cut-on-the-hits.md))
- [x] Property tests: every cut is within one frame of a hit, and the end of a downbeat; slots are contiguous from 0, and last 1/3s to 2s; items are in capture order; no photo and no part of a clip is shown twice; too little media gives a shorter reel; no source range exceeds its clip; the same inputs give the same EDL
- [x] Golden test: one fixture produces the committed `tests/golden/simple_cut.json`
- [x] Implement, export the schema and regenerate the TypeScript types

### 7b. Choose the song section
**Files:** `supabase/migrations/20270101600000_song_section.sql`, `music/preview.py`, `apps/web/src/components/song-picker.tsx`, `projects/[id]/song`
**Produces:** `choose_section(project, key, start_s)`, and a preview of the song that every browser can play
- [x] Play the song, slide it under a 60s frame, or pick one of up to 5 suggestions or the beginning ([ADR-0024](../adr/0024-choose-song-section-first.md)). It always starts on a downbeat
- [x] Another user can't see or change it
- [ ] Try it on a real phone (slice 11)

### 7c. Tap your own cuts
**Files:** `supabase/migrations/20270101700000_user_cuts.sql`, `apps/web/src/components/cut-tapper.tsx`, `lib/cuts.ts`, `engine/simple_cut.py`
**Produces:** `choose_cuts(project, key, start_s, cuts)`, and `simple_cut(…, user_cuts)`. Slice 8 passes `audio_sources.user_cuts` to it
- [x] Tap cuts while the song plays: a large tap area on phones, the space bar on computers. Redo 5 seconds, start over, and watch the cuts
- [x] Taps are corrected for the delay they share (reaction, and wireless headphones), and moved onto the hit they were for
- [x] The cutter keeps them, and fills gaps of more than 2s. They are at least 1/3s apart
- [x] Another user can't see or change them. Another song or part starts without cuts
- [ ] Try it on a real phone (slice 11)

### 8. Render and export
**Files:** `supabase/migrations/20270101800000_make_reel.sql`, `reelmaker_worker/media/render.py`, `jobs/handlers/reel.py`, `tests/media/test_render.py`, `tests/integration/test_reel.py`, `supabase/tests/reel.test.sql`
**Consumes:** `simple_cut` and `audio_sources.user_cuts`. **Produces:** `make_reel(project)`, a new `edit_versions` row, and two `renders` rows with their `video_key`. `projects.status` goes from `exporting` to `done`, or to `failed` with `projects.error` (`too_little_media`, `render_failed`, `gave_up`)
- [x] Tests with `ffprobe`: 1080×1920, H.264, AAC, faststart, duration within one frame of the EDL, loudness −14 LUFS ±1 in the video with audio; the other has no audio track, and both have identical pictures; an unchanged segment comes from the cache
- [x] Tests: asking twice makes one reel; a worker that stops halfway leaves no second copy; another user can't make it; going back to earlier choices brings that reel back
- [x] Implement with a centre crop. Smart crop is M2

### 9. Progress and download
**Files:** `apps/web/src/app/projects/[id]/`, `apps/web/src/app/api/reels/`, `apps/web/src/lib/files.ts`, `reels.ts`
- [x] Tests: skipped and failed files are listed by name with a reason, and only their owner can remove them; a new reel starts again from 0%
- [x] "Make my reel" says how many files are still uploading or could not be used. `make_reel` leaves those out, and refuses only while files are being prepared
- [x] Try the whole journey at phone size: reloading restores progress, the reel plays, both videos save
- [x] Owner decides on [ADR-0032](../adr/0032-progress-by-asking.md): progress by asking every 3 seconds, instead of Realtime events
- [x] Implement progress, the player, "Save video" for both exports, and the card with the song title and start time

### 9b. Import from a Google Drive link
**Files:** `supabase/migrations/20270102100000_drive_import.sql`, `reelmaker_worker/sources/drive.py`, `jobs/handlers/drive.py`, `apps/web/src/components/drive-import.tsx`
**Produces:** `import_drive(project, folder, resource_key)`, `projects.import`, and `media_items` with `source = 'drive'`
- [x] Tests: another user can't import or see it; folders inside and long listings are read; a second try goes on where the first stopped; every file left out is named; the link isn't kept; no reel is made while files are still coming
- [x] Implement with an API key, in the worker only
- [ ] Try it with a real shared folder

### 9c. Choose from Google Photos
**Files:** `supabase/migrations/20270102200000_google_photos.sql`, `apps/web/src/lib/photos.ts`, `app/api/photos/copy/`, `components/google-photos.tsx`
- [x] Tests: another user can't add or finish a photo; only Google's own servers are asked; a file that doesn't fit is refused; choosing again continues
- [x] Implement as in [ADR-0034](../adr/0034-google-photos-page-open.md)
- [x] Try it with a real Google account: 130 files, 3.2 GB (2027-01-02)

### Slice 9d: Leave files out of the reel
**Files:** `supabase/migrations/20270102300000_left_out.sql`, `engine/simple_cut.py`, `jobs/handlers/reel.py`, `app/api/media/`
- [x] Tests: another user can't leave a file out; the next reel keeps the other pictures; the same choice gives the same reel
- [x] Implement as in [ADR-0035](../adr/0035-leaving-files-out.md)

### Slice 9e: New look, sliding steps and picture grid
**Files:** `apps/web/src/components/steps.tsx`, `media-grid.tsx`, `reel-maker.tsx`, and the look in `app/globals.css`
- [x] Implement as in the sketch for the owner, on laptop and phone sizes
- [ ] The owner approves the look and the wording

### Slice 9f: Change single shots
**Files:** `domain/edit_ops.py`, `engine/edit.py`, `supabase/migrations/20270102400000_edit_reel.sql`, `apps/web/src/lib/shots.ts`, `components/shot-editor.tsx`
- [x] Tests: each op changes only its neighbours; any ops keep the rules of a reel; the preview and the worker agree; another user can't change a reel; only the changed shot is rendered again
- [x] Implement as in [ADR-0036](../adr/0036-change-single-shots.md)
- [x] Drag and drop to another place, with buttons as the other way to do it
- [x] Put files that came later between two shots, without losing changes (ADR-0037)
- [ ] The owner tries it on the real trip

### Slice 9g: Own order of the files
**Files:** `supabase/migrations/20270102600000_file_order.sql`, `jobs/handlers/reel.py`, `apps/web/src/lib/files.ts`, `components/media-grid.tsx`
- [x] Tests: another user can't move or see them; files that come later find their place; the reel follows the order
- [x] Implement as in [ADR-0038](../adr/0038-own-order-of-files.md)
- [ ] The owner tries it on the real trip

### Slice 9h: Trim videos in step 1
**Files:** `supabase/migrations/20270102700000_trim_videos.sql`, `jobs/handlers/reel.py`, `apps/web/src/components/trimmer.tsx`, `lib/files.ts`
- [x] Tests: another user can't trim; the reel only shows the part; swapping starts from it
- [x] Implement as in [ADR-0039](../adr/0039-trim-videos-first.md)
- [ ] The owner tries it on the real trip

### 9l. Faces stay in the frame
**Files:** `reelmaker_worker/engine/framing.py`, `analysis/faces.py`, `jobs/handlers/look.py`, `media/render.py`, `apps/web/src/lib/files.ts`
- [x] Tests: a face at the side is whole; of two who don't fit the larger one is; the frame follows someone who walks through, never leaves the picture, and stands still otherwise; each file is looked at once
- [x] Implement as in [ADR-0040](../adr/0040-keep-faces-in-the-frame.md)
- [ ] The owner tries it on the real trip

### 9m. Save each step
**Files:** `supabase/migrations/20270102800000_made_from.sql`, `jobs/handlers/reel.py`, `apps/web/src/components/steps.tsx`, `reel-maker.tsx`, `lib/reels.ts`
- [x] Tests: each kind of change is named; files put in or taken out by hand aren't; changing one shot keeps what the reel was made from
- [x] Implement as in [ADR-0041](../adr/0041-save-each-step.md)
- [ ] The owner tries it on the real trip

### 10. Retention and deletion
**Files:** `reelmaker_worker/jobs/handlers/retention.py`, `tests/integration/test_retention.py`, `apps/web/src/app/settings/`, `apps/web/src/app/privacy/`
**Produces:** `retention_sweep(now: datetime) -> list[DeletedProject]`
- [ ] Tests: nothing is deleted at 6 days 23 hours; at 7 days originals, proxies, thumbnails and uploaded audio are gone from storage **and** the database while exports remain; exports go at 90 days; deleting an account leaves only the audit tombstone and unattributed spend; every deletion is audited
- [ ] A project deleted while its files are being prepared leaves nothing behind in storage
- [ ] Delete everything under `projects/<id>/`, including songs that were replaced or never finished, and the analyses of all of them
- [ ] Implement the sweep, delete project and delete account. Check that the privacy page (slice 2) matches what the app does, and add the backup period

### 11. Staging and observability
**Files:** `.github/workflows/deploy-staging.yml`, `reelmaker_worker/logging.py`, Sentry setup in both apps
- [ ] Tests: each log line has `project_id` and `job_id`, with `user_id` hashed; Sentry events carry no filenames or email addresses
- [ ] Allow uploads to the R2 bucket only from the app's own address (CORS: `PUT`, `POST`, `GET`, `DELETE`, exposing `ETag`). The development bucket allows any address
- [ ] Start a worker (`jobs/runner.py: drain`) when an upload finishes
- [ ] Every 5 minutes, run the sweeper and start a worker if any queued job is due. Otherwise a retry has nobody to run it
- [ ] Deploy to the host chosen in SP5. The owner creates the accounts and secrets

### 12. End-to-end test
**Files:** `apps/web/e2e/first-reel.spec.ts`, a new CI job `e2e`
- [ ] Playwright on a mobile viewport: sign in, consent, upload fixtures, make a reel, download it, delete the project
- [ ] The owner adds `e2e` to the required checks

## Exit
- [ ] A friend makes a reel on their own phone, on staging
- [ ] `/code-review` and `/security-review` findings are closed, then tag `v0.1-M1`
