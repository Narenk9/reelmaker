# EDIT ENGINE: AI director, code editor

The quality of the reel comes from here. **Gemini decides meaning, the solver decides timing.** The solver is **pure, deterministic** (same inputs + seed → same EDL) and heavily unit-tested with golden EDLs.

## 1. Inputs
- `MusicAnalysis`: beats, downbeats, sections, energy curve, candidate windows.
- `MediaAnalysis[]`: per item: quality flags, scenes, people (person IDs after clustering), place, activity, emotion, **moments** (`[in, out]`, score, tags, peak time).
- `StoryPlan` (from the AI director):
```python
class Act(BaseModel):
    id: str                       # "arrival"
    title: str                    # "Arrival"
    share: float                  # target fraction of the reel (sums to 1)
    moment_ids: list[str]         # ranked candidates for this act
    mood_shift: str | None        # "build", "peak", "resolve"

class StoryPlan(BaseModel):
    acts: list[Act]               # in order
    opener_moment_id: str         # strongest opening shot
    closer_moment_id: str         # resolving final shot
    featured_people: dict[str, float]   # person_id -> weight
    look: LookId                  # one of the presets
    transition_policy: Literal["minimal","section_changes","energetic"]
    pacing: Literal["auto","calmer","faster"]
    title: TitleSpec | None
    captions: Literal["none","places","dates"]
    keep_clip_audio: list[str]    # moment ids whose original audio rises under the music
```
- **Pins** from the user (locked slots or timings).
- **Moment preferences** from the director's notes: must-include (favourite) and excluded moment IDs, plus moments whose sound is kept. If favourites don't fit in 60s, the solver reports it and the UI asks; it never drops one silently.

## 2. Solver steps
1. **Music window:** use the window the user chose on the Song screen; never move it. If they chose none, use the best candidate ([ADR-0024](adr/0024-choose-song-section-first.md)). A candidate should start near a section boundary, skip a slow intro, include the chorus or drop, and end on a phrase end. If it can't end naturally, fade out over 1–2s. After the first cut, the user can move it with the `set_music_window` op.
2. **Act layout:** map acts onto the window in order. Snap act boundaries to **section boundaries**, or to downbeats when sections don't align. Respect act shares within ±15%.
3. **Slot grid:** cut points are the song's **hits**: beats, and points halfway between them, moved onto strong onsets ([ADR-0031](adr/0031-cut-on-the-hits.md)). The pace follows the song's brightness and the pacing setting:
   - dull parts → about 2 beats; bright parts → about 1 beat
   - strong hits are preferred, then downbeats, then beats
   - constraints: min 1/3s (at most 180 cuts a minute, for people with photosensitive epilepsy), max 2s. The opener can be up to 3s from M2
   - a long clip may fill several slots, each with a different part
4. **Assignment:** fill slots with moments to maximise a score, subject to constraints:
   - score = moment score + act priority + featured-person coverage + quality − **similarity penalty** (SigLIP2 cosine between adjacent and nearby slots) − repetition penalty
   - hard constraints:
     - opener and closer fixed
     - pins kept
     - must-include moments used, excluded moments never used
     - act membership
     - video moment length ≥ slot length (otherwise slow down ≤ 0.8× if fps allows, or skip)
     - no near-duplicates (cosine > threshold)
     - blurry or shaky moments excluded unless pinned
   - method: dynamic programming per act over the ranked candidates (small N), deterministic tie-breaks using the seed
5. **Trim:** pick a sub-range within each moment centred on its **peak**, aligning the action peak to the beat where possible.
6. **Transitions:** hard cuts by default. At section changes, choose from the allowed set for the mood (crossfade, dip, zoom punch, whip pan) according to `transition_policy`. **Speed ramp** into a drop when the source is ≥ 50 fps. **Slow motion** on hero moments when ≥ 60 fps.
7. **Framing:** a crop path per slot from the face and subject track (smoothed, with a deadband). Photos get a pan-and-zoom path towards the faces or subject. Hero photos get the **parallax** flag.
8. **Look:** the reel LUT plus per-slot exposure and white-balance normalisation parameters.
9. **Text:** title card (first 1.5–2.5s, over the opener) and captions per act or place if enabled. Safe areas for the Reels/Shorts UI overlays.
10. **Audio:** music from the window; clip audio muted except `keep_clip_audio` (ducked under the music, crossfades at slot edges); loudness target −14 LUFS.

## 3. EDL (output), schema `edl@1`
M1 implements the part its cut needs (`domain/edl.py`): `schema`, `duration`, `music`, and slots with `id`, `start`, `end`, `media_id`, `src_in`, `src_out` and `crop` (its centre at the start and end of the slot, [ADR-0040](adr/0040-keep-faces-in-the-frame.md)). The rest comes with the slices that decide it. Times sit on a 30 fps grid.
```python
class Slot(BaseModel):
    id: str                       # stable across versions when content is unchanged
    act_id: str
    start: float; end: float      # timeline seconds (snapped to hits)
    media_id: str
    src_in: float; src_out: float # 0/0 for photos
    speed: float                  # 1.0, or ramp spec
    crop_path: list[CropKey]      # (t, x, y, w, h)
    photo_motion: Literal["none","kenburns","parallax"]
    transition_in: TransitionSpec | None
    clip_audio_gain_db: float     # -inf for muted
    pinned: bool

class EDL(BaseModel):
    schema: Literal["edl@1"]
    duration: float               # ≤ 60.0, ends on a downbeat
    music: MusicRef               # audio source + window
    look: LookSpec
    slots: list[Slot]
    title: TitleSpec | None
    captions: list[CaptionSpec]
```

## 4. Edit operations (refinement vocabulary)
All chat requests and gestures become a list of `EditOp`s, validated against the current version.

| Op | Effect |
|---|---|
| `extend_act(act, seconds)` / `shorten_act(act, seconds)` | change the act's share and re-solve the neighbouring acts |
| `reorder_acts(order)` | new act order |
| `insert_media(media_id, after_slot \| before_slot \| act \| after_act)` | add a moment (drag-to-insert) |
| `remove_slot(slot)` | drop the slot; the act re-fills or shrinks |
| `replace_slot(slot, media_id, src_in)` | show another file, or another moment of the same video. In M1 ([ADR-0036](adr/0036-change-single-shots.md)). Chat can find the file with a `query`, resolved by SigLIP2 search |
| `resize_slot(slot, end)` | move the cut after the slot to another hit; the next slots make room. In M1 |
| `move_slot(slot, before)` | show the slot earlier or later. The cuts stay, and the pictures in between move on by one. In M1 |
| `insert_slot(slot, media_id, src_in, before, out)` | put in another file. The reel grows up to 60 s, and those after it move on by one place. In a full reel the slot `out` makes room, and only those in between move. In M1 |
| `swap_slots(a, b)` | exchange two slots |
| `feature_person(person, weight)` / `reduce_person(person)` | adjust screen time ("less of me") |
| `set_look(look)` | change the colour preset |
| `set_pacing(calmer \| faster \| auto)` | slot-length policy |
| `set_transition_policy(policy)` | transitions more or less |
| `slow_down(slot)` / `speed_ramp(slot)` | if the source allows |
| `keep_clip_audio(slot, on)` | original audio under the music |
| `set_title(text \| none)` / `set_captions(mode)` | text |
| `set_music_window(start_s)` | move the song window |
| `pin_slot(slot)` / `unpin_slot(slot)` | lock or unlock |
| `change_brief(field, value)` | e.g. mood → triggers a re-plan (Flash) |

**Locality rule:** ops re-solve only the affected act(s). Other slots keep their IDs and content (minimal diff). The segment cache then re-renders only the changed slots.

**Gestures map 1:1 to ops:** drag media into a gap → `insert_media`; long-press → remove/replace/longer/shorter/pin; selecting a slot gives chat its context ("make *this* slower" → `slow_down(slot)`).

## 5. Refinement LLM contract
- Input: the request text, the selected slot (if any), a compact summary (acts, slots with short captions, people names, places), and the op schema.
- Tool: `find_media(query) -> [media_id, score]` (SigLIP2 text→image search over the project's embeddings).
- Output: `RefineResult = {ops: EditOp[]} | {clarify: str}`. Validated with Pydantic. Unknown IDs are rejected. One automatic retry, then a friendly error.
- Ops changing the *story* (`change_brief`, a big reorder) trigger a **re-plan** with the director model, keeping pins.

## 6. Tests
- **Golden EDLs:** fixture analyses + music analysis + plan → expected EDL (snapshot), with an assertion that every cut is on a beat (±1 frame).
- **Property tests (hypothesis):** durations sum to the reel length, which is 60s, or less when media runs out (ADR-0029); no slot outside the window; pins preserved after any op; photos ≤ 2s; no duplicate media in adjacent slots; determinism given a seed.
- **Op tests:** each op applied to a fixture version → only the expected slots change.
