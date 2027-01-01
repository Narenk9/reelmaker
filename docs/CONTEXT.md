# CONTEXT: glossary

Use these terms exactly in code, docs, prompts and UI copy. If a term changes, update this file and add an ADR.

| Term | Definition |
|---|---|
| **Project** | One reel production: media, song, brief, analyses, versions, exports. |
| **Media item** | One uploaded or imported photo or video. Has a `source` (`device`, `drive`, `photos`) and a `kind` (`photo`, `video`). |
| **Original** | The full-quality file as received. Deleted per retention policy. |
| **Proxy** | A working copy made at ingest: for video, 1080p (taller for landscape clips above 1080p), constant fps, SDR, H.264; for photos, JPEG. Used for analysis, previews and render input. |
| **Thumbnail** | A small image for UI and AI context. |
| **Scene** | A continuous segment within a video, found by scene detection. |
| **Media analysis** | Per media item: *local* (blur, shake, exposure, scenes, faces, embeddings) + *AI* (people, place, activity, emotion, moment score, best segments with timestamps). Cached by checksum within the project. |
| **Moment** | A candidate piece for the reel: a whole photo, or a video sub-segment `[in, out]` with a score and tags. |
| **Moment preference** | A user's choice for a moment, made in the director's notes: *favourite* (must-include), *skip* (exclude) or *keep sound*. Moments without one stay candidates. The solver must respect it. |
| **Moment score** | 0–1 estimate of how memorable or engaging a moment is (AI + heuristics). |
| **Face cluster / Person** | A group of face detections believed to be the same person within a project. It is labelled "Person A" until the user names it ("Priya"), and it can be marked **featured**. Never shared across projects. |
| **Place** | A human-readable location ("Baga Beach, Goa") from GPS (server-side reverse geocoding) or AI inference. |
| **Embedding** | A SigLIP2 vector for a photo or sampled video frame. Used for dedupe and retrieval ("the photo with the red boat"). |
| **Invite** | An allow-listed email address that may sign in and create projects. |
| **Brief** | The user's creative direction: mood, story style, featured people, pacing, free text. |
| **Director's notes** | The optional review step after analysis: people to name/feature, places, best moments, proposed story plan. |
| **Audio source** | The song for the reel: `library` / `upload` / `platform_sync`. Always a real file used for analysis. |
| **Music analysis** | BPM, beats, downbeats, sections (where the song changes, without names), hits, up to 5 candidate 60s windows, best first. Cached by audio checksum. |
| **Hit** | A point where a cut would feel right: a beat, or halfway to the next one, moved onto a strong sound if there is one. |
| **Music window** | The chosen 60s span of the song that the reel uses (e.g. 0:42–1:42). Always one continuous span. Preselected automatically; the user can change it before or after the first cut. |
| **Story plan** | The AI director's typed plan: acts, act order and share, moment priorities per act, featured people, look, transition policy, title/captions. |
| **Act** | A named story section ("Arrival", "Beach", "Sunset finale"), aligned to music sections by the engine. |
| **Edit engine / solver** | Deterministic code that turns story plan + analyses + music analysis (+ pins) into an EDL. |
| **EDL (edit decision list)** | The exact timeline: slots with source ranges, timings, crop paths, speed, transitions, look, text, audio settings. Versioned, schema `edl@N`. |
| **Slot** | One position in the EDL timeline (shown as a segment in the story strip). |
| **Pin** | A user lock on a slot (content and/or timing) that the solver must keep. |
| **Edit operation (op)** | A typed change requested by chat or gesture (e.g. `extend_act`, `insert_media`, `feature_person`). Ops are the only way to change a version. |
| **Edit version** | An immutable snapshot: parent version + ops applied + resulting story plan + EDL. Undo = move to an earlier version. |
| **Look** | A colour preset (LUT + parameters) applied to the whole reel, plus per-clip normalisation. |
| **Preview** | A fast 480p render of a version, from cached segments. |
| **Export / final render** | 1080×1920 render of a version, with variants `with_audio` / `no_audio`. |
| **Segment cache** | Rendered intermediate segments keyed by project and a hash of their parameters. Lets refinements re-render only what changed. |
| **Story strip** | The UI row of slot thumbnails grouped by act. Supports drag-to-insert and long-press actions. |
| **Job** | A unit of background work in the Postgres queue (ingest, analyze, solve, render, cleanup…). Idempotent. |
| **Golden set** | 5–10 owner-provided trip folders with expected properties, used by the evaluation harness. |
| **Cap** | Monthly spending limit (₹) for AI and other paid calls. |
| **Kill switch** | Global flag that blocks all paid calls. |
