# PRD: reelmaker v1

## 1. Vision
An AI-powered, human-in-the-loop video editor that turns a raw collection of personal photos and clips into a polished **60-second vertical reel** (Instagram Reels / YouTube Shorts), **edited to one song**, without editing skills. It is not a rigid template or a locked one-click generator: the AI is an intelligent editor, and **the user stays the creative director**. The user refines in **plain sentences** or by **dropping media between moments**.

Origin: coming home from a trip with hundreds of photos and clips of friends, places and moments, and wanting a cinematic one-minute reel that tells the story the way you want.

## 2. Goals (in order)
1. **Portfolio project that is production-ready** ([ADR-0002](adr/0002-audience-and-goal.md)): demonstrates multimodal AI, a deterministic edit engine, typed AI actions, evaluation, reliability and privacy engineering.
2. **Top-notch output** for real personal use by the owner and invited friends.
3. Designed so scaling (public users, payments) can be added later without a rewrite.

## 3. Users
- v1: **owner + invited friends** (≤ ~10), on phones and laptops, in a browser.
- Roles: `owner` (admin) and `member`. Invite-only allow-list.
- Later: public users, pricing tiers. Keep this in mind; do not build it yet.

## 4. Scope (v1)
### In
- Web app (responsive, mobile-first). Sign in with Google plus a magic-link fallback.
- Media sources: **device upload** → **Google Drive Picker** → **Google Photos Picker** (staged).
- One song per reel, with 3 music modes: **platform sync (default)** (your own file, exports with and without audio plus a start-offset card), **own file**, **library**.
- 5-part brief. Analysis. Optional **director's notes** (name people, adjust the story plan).
- **First cut** → refinement through **chat + story strip** (drag-to-insert, long-press actions). Versions, undo, A/B comparison.
- v1 visual vocabulary: beat cuts, sparing transitions, speed ramps and slow motion, smart 9:16 crop, photo motion + parallax, a colour look per reel, titles and captions, music-led audio with clip-audio "keep" ([UX.md](UX.md)).
- Export: 1080×1920 H.264 MP4, cover frame, credit line, share sheet, "ready" email, optional private preview link.
- Privacy and retention controls, quotas, spending cap, admin page.

### Out (v1)
Direct posting to Instagram/YouTube; aspect ratios other than 9:16; lyrics, stickers and emoji; voice-over; AI-generated video "hero shots" (a later paid add-on); Live Photo motion; iCloud import; public sign-up; payments; native apps.

## 5. User stories
1. As a user, I sign in with Google (or a magic link) using an invited email.
2. I create a project and upload ~100 photos and clips from my phone. The upload survives switching apps or a dropped connection.
3. I import a trip folder from Google Drive, or pick photos from Google Photos, without uploading from my phone.
4. I add my song file and say I'll add the song in Instagram (or use the file as it is, or a library song), keep the suggested 60s section or pick another, and fill in the brief or skip it.
5. I watch live progress ("found 4 people, 3 places…"), then see the **director's notes**: I name people, mark who to feature, and adjust the story plan, or skip.
6. I get a **first cut** with the player and story strip.
7. I type "make the beach part longer", "less of me", "keep the laugh in this clip", or "use the photo with the red boat after the sunset", and get a new version in ~20s.
8. I drag a photo from my media tray into a gap in the strip, long-press a segment to remove or swap it, and select a segment and say "make this slower".
9. I compare v3 with v5 (A/B) and undo to any version.
10. I export and get the MP4(s), a cover frame and the credit line, and save or share via the share sheet.
11. I delete a project at any time. My originals are auto-deleted 7 days after my last activity.
12. As the owner, I invite and revoke friends, see usage and spend vs the cap, and see failed jobs.

## 6. Functional requirements
- **FR-1 Auth:** Supabase Auth (Google OAuth + magic link). An allow-listed email is required to create projects. Roles, per-user quotas.
- **FR-2 Media sources:** a pluggable `MediaSource` interface: device (resumable multipart to R2), Drive (Picker + `drive.file`), Photos (Photos Picker API). Server-side copy for Drive and Photos.
- **FR-3 Limits:** ≤ 200 files and ≤ 4 GB per project. Photos: JPEG, HEIC/HEIF, PNG, WebP. Video: MP4/MOV, H.264/HEVC, HDR, variable frame rate, any orientation. Clip analysis covers the first 3 minutes plus scene sampling.
- **FR-4 Analysis:** local (quality, scenes, faces, embeddings) + AI (Gemini media understanding). Cached per media checksum within a project.
- **FR-5 Director's notes:** a quick review of suggested moments ([ADR-0025](adr/0025-review-suggested-moments.md)), people clusters to name and feature, places, a proposed story plan. Optional.
- **FR-6 Edit engine:** typed `StoryPlan` (AI) → deterministic constraint solver → versioned **EDL**. Exact beat alignment ([EDIT_ENGINE.md](EDIT_ENGINE.md)).
- **FR-7 Refinement:** chat and gestures → typed **edit operations** → re-solve the affected part only → new version. Ambiguity → one clarifying question.
- **FR-8 Previews:** 480p preview with a segment cache. Final 1080p only on export.
- **FR-9 Music:** `AudioSource` (library | upload | platform_sync), one analysis path, a section picker before the first cut, export variants ([MUSIC.md](MUSIC.md)).
- **FR-10 Export:** specs and delivery per [UX.md](UX.md) and [MEDIA_PIPELINE.md](MEDIA_PIPELINE.md).
- **FR-11 Privacy:** retention jobs, delete project or account, location data stripped before AI calls, per-project face data, consent checkbox, privacy page ([PRIVACY_SECURITY.md](PRIVACY_SECURITY.md)).
- **FR-12 Cost:** every AI call logged to `cost_ledger`. A monthly cap disables new AI jobs. A kill switch.
- **FR-13 Admin:** invites, usage, spend, failed jobs (dead letters), feature flags.

## 7. Non-functional requirements
| NFR | Target |
|---|---|
| Speed (100 files, ~2 GB, after upload) | notes ≤ 4 min · first cut ≤ 60s after notes · refinement preview ≤ 20s · final export ≤ 3 min |
| Reliability | ≥ 98% of projects reach a first cut. Jobs safe to retry, with backoff and dead letters |
| Cost | ≤ ₹3,000/month total, enforced. ~₹25 AI per reel |
| Quality | See [EVALUATION.md](EVALUATION.md) targets |
| Privacy/Security | Row-level security on all tables, private buckets + signed URLs, paid AI tier only, location data stripped |
| Compatibility | Recent iOS Safari, Android Chrome, desktop Chrome/Safari/Firefox. Basic accessibility |
| Maintainability | Typed schemas shared between TS and Python. Graphify graph + ADRs for agents |

## 8. Definition of done (v1)
1. A friend on a phone signs in by invite, uploads (or imports from Drive/Photos) ~100 files, and gets a **60s reel first cut in ≤ ~7 min of processing (p95), not counting time spent in the director's notes**.
2. **Plain-language and drag-and-drop refinements** work, with versions, undo and A/B.
3. **All three music modes** work, with the correct export variants.
4. Retention jobs delete on schedule; delete project/account works; location data is stripped before AI calls.
5. The production-readiness checklist ([PRODUCTION_READINESS.md](PRODUCTION_READINESS.md)) is satisfied.
6. Monthly cost ≤ ₹3,000, enforced by the cap.

## 9. Open questions (resolve in M0 spikes)
- OQ-1: Gemini model IDs, prices and video token rates (3.5 Flash-Lite, 3.8 Flash). Quality on your own trip media.
- OQ-2 (answered in [SP5](spikes/SP5.md)): Cloud Run vs Modal: cold start (affects the ≤ 20s refinement target), render time, egress cost.
- OQ-3 (answered in [SP2](spikes/SP2.md)): Beat This! and section accuracy and CPU time on typical songs.
- OQ-4: YuNet+SFace clustering quality on group photos. Licence check of SFace training data.
- OQ-5: Smart-crop quality (face/saliency tracking) on landscape clips.
- OQ-6: Google Drive Picker + Photos Picker API flows in "testing" mode with ≤ 100 users. Token lifetimes.
- OQ-7: Exact quality thresholds for the metrics.
- OQ-8: What to do when the song is shorter than 60s. (Too little media is answered: a shorter reel, [ADR-0029](adr/0029-shorter-reel.md).)
- OQ-9: May a photo opener run up to 3s, or does the 2s photo limit win?
- OQ-10: Is the R3 self-check part of v1? It is costed in BUDGET but has no place in the first-cut flow or its 60s target.

OQ-6 is checked at the start of M5, because no M0 spike covers it. OQ-8 to OQ-10 must be answered before M2's solver slice.
