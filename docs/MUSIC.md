# MUSIC

## 1. Facts that shaped the design (researched 2026-12-30; Instagram points partly from blogs, verify)
- **Instagram's** in-app music **can't be downloaded**. It is licensed for **in-app, personal, non-commercial use on Instagram**. Reels with a commercial song baked into the file can be **muted or blocked**.
- **YouTube Audio Library** tracks are downloadable from Studio. They don't trigger Content ID claims. CC BY tracks need credit in the description. Use **outside YouTube** is unclear for the standard licence *(verify)*. Music added in an external editor is subject to Content ID.
- **Pixabay Music:** free for commercial use, attribution optional. Occasional false Content ID claims can be disputed with Pixabay's licence certificate.
- **Uppbeat (free):** credit line + a licence code per video. Terms changed in Sept 2026, so re-check.
- The app **needs a real audio file** for beat and section analysis.

**The app never claims platform songs are licence-free.** It shows a short explanation.

## 2. Three modes, one pipeline ([ADR-0007](adr/0007-music-modes.md))
```
AudioSource { kind: library | upload | platform_sync, file, license, credit_text }
   → MusicAnalysis (cached by sha256) → window → EDL → ExportVariants
```
| Mode | Who provides the file | Export | Extra |
|---|---|---|---|
| **A Library** (optional, M4) | curated catalogue | `reel.mp4` **with audio** | credit line copied to clipboard (if required) |
| **B Own file** | user upload + rights checkbox | `reel.mp4` with audio | copyright warning |
| **C Platform sync (default)** [ADR-0030](adr/0030-own-song-first.md) | user upload **for analysis** + rights checkbox + song title | **`reel_with_audio.mp4` + `reel_no_audio.mp4`** | card: "In Instagram/YouTube add '<song>', set start to **m:ss**" (= window start) |

The **with-audio file in mode C** is useful for previews and sharing on WhatsApp. The same warning applies as in mode B. Recommend posting the no-audio version and adding the song in the app.

## 3. Library catalogue
- Optional, M4. Tracks are added only if the owner likes them.
- **20–30 hand-curated tracks** across moods (cinematic, upbeat, nostalgic, chill, romantic). No external API integration.
- Each track stores: title, artist, source URL, licence type, **credit text**, a **saved copy of the licence page** (PDF or screenshot in R2), audio file, sha256, mood tags. **Analysed offline** at curation time.
- Yearly licence re-check. A track can be deactivated instantly (`active=false`).
- Ingestion script: `scripts/add_library_track.py <file> --source-url … --license …` (~50 lines).

## 4. Analysis
- **Beat This!** (MIT, ISMIR 2024): beats + downbeats.
- **Section finder** (our own, [ADR-0026](adr/0026-own-section-finder.md)): marks where the song changes, on a downbeat, from timbre and loudness. It gives no names such as "chorus". Library tracks are pre-computed.
- **Hit finder** (our own, [ADR-0031](adr/0031-cut-on-the-hits.md)): marks where cuts feel right, with their strength and the brightness that sets the pace.
- **Window selection** (see EDIT_ENGINE §2.1): up to 5 candidates, scored on loudness, a strong opening and starting at a section change. The user can choose before the first cut ([ADR-0024](adr/0024-choose-song-section-first.md)). Cached by sha256.
- **No manual BPM entry** in v1 ([ADR-0007](adr/0007-music-modes.md)): beat accuracy is the quality promise.

## 5. Handling uploaded audio (B and C)
- The rights checkbox is recorded (`rights_ack_at`) in `audit_log`.
- Stored privately and **deleted with the project's media** (7-day rule). Never reused across users or projects. Its analysis is deleted too (unless the checksum matches a library track).
