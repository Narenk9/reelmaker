# ROADMAP (~8–10 h/week → ~4–5 months to a production launch for friends)

Each milestone is a thin end-to-end slice you can demo, built test-first.

## M0: Foundations + spikes (~2 weeks)
**Setup:** personal accounts (Google Cloud project for OAuth/Gemini, Supabase, Cloudflare R2, Vercel, Sentry, Resend, GitHub; Modal optional). Monorepo skeleton, CI, Supabase CLI local, schema generation pipeline, **Graphify** (`graphify install`, `graphify hook install`, `.mcp.json`), CLAUDE.md/AGENTS.md.

**Spikes** (throwaway, `spikes/`, your own trip media, ≤ ₹200):
- [x] **SP1 Gemini understanding:** 20 photos + 10 clips → `MediaAnalysis` quality (moments, timestamps, emotions). Verify model IDs, prices, video token rates.
- [x] **SP2 Music:** Beat This! + sections on 5 songs (3 were supplied). Beat and section accuracy by ear. CPU time.
- [x] **SP3 Faces:** YuNet + SFace clustering on group photos. Pick a threshold. Licence check.
- [x] **SP4 Smart crop + render:** landscape clip → 9:16 crop path. Render speed for 60s at 480p/1080p.
- [x] **SP5 Worker hosting:** Cloud Run (service + jobs) vs Modal: cold start, render time, egress cost → **decide** (ADR amendment).
- [x] **SP6 Upload:** Uppy multipart to R2 from iOS Safari/Android Chrome with app switching. (Android done; iPhone still to test before friends are invited.)

## M1: Walking skeleton (~2–3 weeks)
- Invite-only sign-in (Google + magic link), allow-list, profiles/roles, RLS.
- Device upload → ingest (proxies, thumbs, EXIF strip) → **dumb beat-synced cut** (chronological, cut on downbeats, no AI) to the user's own song → **two 1080p exports, with and without audio**, and a start time card ([ADR-0030](adr/0030-own-song-first.md)) → download.
- Privacy basics: consent checkbox, 7-day media deletion, delete project and account, a short privacy page. M6 hardens and audits them.
- Jobs queue + dispatcher + sweeper. Realtime progress. Sentry. Structured logs.
- **Exit:** a friend can make a (basic) reel end to end on a phone. E2E test green.

## M2: The AI director (~3–4 weeks)
- Local analysis (quality, scenes, faces, SigLIP2) + Gemini understanding (`ModelProvider`, cost ledger, cap, kill switch).
- People clustering + **director's notes** screen, starting with **Review moments** ([ADR-0025](adr/0025-review-suggested-moments.md)). Brief screen.
- `StoryPlan` (3.8 Flash) → **solver v1** (window, acts, slot grid, assignment, trim, hard cuts) → **story strip + player**.
- Golden EDL + property tests. Evaluation harness v0 with 3 golden folders.
- **Exit:** first impressive demo: AI-directed first cut from a real trip.

## M3: Refinement (~3 weeks)
- Chat → `RefineResult` ops (Flash-Lite + `find_media`) → op application with locality → new versions.
- Gestures: drag-to-insert, long-press actions, slot selection context, pins.
- Version bar, undo, A/B compare. Segment cache + 480p previews ≤ 20s.
- **Exit:** scripted refinement correctness ≥ 90% on the golden set.

## M4: Polish + music modes (~3 weeks)
- Looks (LUT presets + normalisation), transitions at section changes, speed ramps and slow motion, stabilisation, parallax photos, titles and captions (ASS), HDR tonemapping, clip-audio keep + ducking, loudness.
- The remaining music modes (own file; an optional library with licence snapshots and a credit line), cover frame.
- **Exit:** reels you'd actually post. Quality metrics at target.

## M5: Import sources (~2 weeks)
- Google Drive Picker (`drive.file`) import, for folders that aren't shared. The Drive link and the Google Photos Picker moved to M1 ([ADR-0033](adr/0033-drive-link-first.md)). Behind flags. Testing mode with ≤ 100 users.
- **Exit:** a full trip imported from Drive and from Photos without a phone upload.

## M6: Production hardening + launch (~2–3 weeks)
- Full production-readiness checklist: dashboards, SLOs, alerts, runbooks, staging, backups + restore drill, retention jobs, privacy page, consent, delete flows, rate limits, quotas.
- Playwright E2E on mobile. Full golden evaluation. `/code-review` + `/security-review`.
- **Supabase Pro** upgrade. Invite friends.
- **Exit:** the definition of done (PRD §8).

## Later (not v1)
AI image-to-video hero shots (paid add-on) · voice-over · lyrics/stickers · more aspect ratios · direct posting APIs · iCloud/Dropbox sources · public sign-up + pricing · self-hosted Qwen-VL for R1 · native share-target PWA.
