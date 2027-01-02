# UX: screens and interactions (mobile-first)

**From M1 on, a project is one page with five steps that slide sideways: Photos and videos, Song, Cuts, Check, Your reel.** On a wide screen the step numbers are on top, arrows at the sides go back and forth, and the first step has the ways to add files in a row above a wide picture grid (as drawn by the owner). A phone has Back and Next at the bottom. The steps stay loaded, so uploads go on. Every choice is saved when the user moves on, and the reel starts only with the button in *Check*. Files are shown as a grid of square pictures. Each can be looked at, and left out of the reel, also after watching it ([ADR-0035](adr/0035-leaving-files-out.md)). Colours and shared button styles are in `apps/web/src/app/globals.css`.

## Screens
1. **Sign in:** "Continue with Google" (primary) · "Email me a link" (fallback). Not invited → "Ask the owner for an invite".
2. **Projects:** list with status chips, a "New reel" button, and remaining quota ("2 of 3 reels left this month").
3. **Add media:** three tiles: *From this device* · *Google Drive* · *Google Photos* (the last two behind feature flags until M5). Progress per file, resumable. Note: "Keep this page open while your files upload. If you leave, the upload pauses and continues when you come back." ([SP6](spikes/SP6.md)) Consent is asked once, on the first "New reel": permission from the people in the files, and being 18 or older.
4. **Song:** *I'll add a song in Instagram/YouTube* (default, [ADR-0030](adr/0030-own-song-first.md)): upload the file for timing, plus the song title. Tabs: *My own file* · *Library* (mood filters, 15s previews; M4). Short licensing explainer. Once the song is analysed, a **section picker** ([ADR-0024](adr/0024-choose-song-section-first.md)): waveform with the best 60s highlighted, play, drag (snaps to a downbeat), up to 5 suggested sections, and *Start from the beginning*. Skippable: the best section is preselected.
5. **Brief** (one screen, all optional, smart defaults):
   - Mood: Cinematic · Fun & energetic · Nostalgic · Chill · Romantic · free text
   - Story style: Chronological journey · Highlights first · People-focused · Places-focused · free text
   - Feature: (filled in after analysis, in the notes)
   - Pacing: Follow the music (default) · Calmer · Faster
   - Anything else? (free text, e.g. "Priya's birthday trip")
6. **Analysing:** a live feed with real progress ("Found 4 people · 3 places · 212 moments… best so far: sunset at Baga"). Safe to leave; email or notification when ready.
7. **Director's notes** (optional, skippable):
   - **Review moments** first ([ADR-0025](adr/0025-review-suggested-moments.md)): one short clip at a time, best first, with its original sound. Kept by default; tap *Favourite*, *Skip* or *Keep sound*. Starts with 20, then "Show more". Undo, and stop at any point.
   - People row: face thumbnails → tap to name and ⭐ feature.
   - Places list.
   - Proposed story plan as act cards (drag to reorder, rename).
   - "Make my reel" button.
8. **Editor** (main screen):
   - **Player** (9:16) on top. Tapping pauses and selects the slot under the playhead.
   - **Story strip:** horizontal thumbnails grouped by act chips ("Arrival · Beach · Sunset"). **Drag from the media tray** into a gap to insert. **Long-press** a slot: Remove · Replace · Longer · Shorter · Slow-mo · Keep sound · Pin.
   - **Chat box:** "Tell me what to change…". Context chip shows the selected slot ("Slot 7 selected"). Suggestion chips: *Faster* · *More of Priya* · *Warmer look* · *Add title*.
   - **Version bar:** v1 … vN, Undo, **Compare A/B** (side-by-side on desktop, toggle on mobile).
   - **Look and music** quick sheet: look presets, music window start, transitions (minimal/section/energetic).
   - 👍/👎 on each version (feeds evaluation).
9. **Export:** variant info (per music mode), progress, then **Save video** / **Share** (Web Share API), **Download cover**, **Copy credit line**, mode C **start-offset card**, optional **private preview link** (7-day expiry, off by default). Email when ready.
10. **Settings:** privacy page link, delete project, delete account, retention info ("Originals auto-delete on 7 Jan"). Projects show when editing ends, because old versions can't be edited or re-exported after the media is deleted.
11. **Admin (owner):** invites (add email / revoke), usage per user, spend vs cap, failed jobs (retry), feature flags, kill switch.

## Interaction rules
- Every gesture and chat request → typed edit ops → a new version. Never destructive. Undo is always available.
- An ambiguous request → **one** clarifying question with tappable options.
- Previews ≤ 20s. Show a skeleton and "re-cutting the beach part…" status.
- Errors are friendly and specific ("3 files couldn't be read: IMG_2231.MOV (unsupported codec)").
- Accessibility: contrast ≥ 4.5:1, labelled controls, keyboard support for strip actions on desktop, captions on UI videos.

## Visual vocabulary (v1, [ADR-0013](adr/0013-visual-vocabulary.md))
| Area | v1 | Later |
|---|---|---|
| Cuts/transitions | beat cuts; crossfade, dip-to-white/black, zoom punch, whip pan at section changes, sparingly | match cuts, masks, light leaks |
| Speed | slow motion on hero moments (≥ 60 fps sources), speed ramps into drops | frame interpolation |
| Framing | smart 9:16 crop following faces and subject; subtle push-in/pull-out | |
| Photos | pan-and-zoom towards faces or subject; **2.5D parallax** on hero photos | AI image-to-video hero shots (paid add-on) |
| Colour | one look per reel (5–6 presets mapped to mood) + exposure/white-balance matching | per-segment grading |
| Text | optional title card + optional place/date captions (2–3 font styles, OFL) | lyrics, stickers |
| Audio | music-led; clip audio muted by default; "keep the laugh" ducks clip audio under the music | voice-over |
