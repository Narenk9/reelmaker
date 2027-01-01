# ADR-0031: Cuts follow the song's hits, not only its beats
Status: Accepted (2027-01-01)

Refines [ADR-0008](0008-ai-director-code-editor.md) and [ADR-0026](0026-own-section-finder.md). Replaces the slot lengths and "cuts on beats" in EDIT_ENGINE §2.3.

## Context
The first M1 cutter treated all beats as equal. The owner watched it on three songs and found it slow and off the beat in places. In two of the songs only about a third of the strong hits fall on a beat. The rest, such as vocals and off-beat drums, lie in between.

The owner then tapped 70 cuts in one minute of the slowest-feeling song. They came a steady 0.2s after the hits. Their pace went from every two beats to every beat, and faster before a change. It followed the brightness of the sound (cymbals, claps), not its loudness.
## Decision
- The music analysis marks **hits**: every beat and the point halfway to the next one, moved up to 0.05s onto a strong onset if there is one. Each has a strength and a brightness.
- The cutter chooses cuts among the hits. It prefers strong ones, and downbeats over beats over points in between.
- The **pace** follows brightness: from about every two beats in the dullest parts of the window to nearly every beat in the brightest.
- If the media can't fill the window at that pace, the cutter also tries a shorter pace for trips of short clips, and a slower one for very few moments.
- In songs with uneven bars the reel may end on any beat (ADR-0026), but inside it detected downbeats still count for a little. Without them, the tapped song matched less well.
- A slot lasts **1/3s to 2s**, so there are at most **180 cuts a minute**. Faster changes than 3 a second can harm people with photosensitive epilepsy.
- A long clip may fill several slots, each with a **different part** of it, at least half a second apart. No part is shown twice ([ADR-0029](0029-shorter-reel.md) still holds).
- The user can also **tap their own cuts**, which the cutter then keeps, adding its own only in gaps of more than 2s. Taps are corrected for the delay they share and moved onto hits. This and the section picker ([ADR-0024](0024-choose-song-section-first.md)) move from M2 to M1.
## Consequences
- On the tapped song, a prototype matched 59% of cuts within 0.1s, against 16% for a cut every two beats. It was tuned on that song, so the number is optimistic. The owner approved the results on all three songs by eye.
- The app doesn't recognise vocals. It only hears onsets.
- Beat alignment in EVALUATION is now measured against hits.
