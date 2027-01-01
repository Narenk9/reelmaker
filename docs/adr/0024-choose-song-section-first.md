# ADR-0024: The user can choose the song section before the reel is made
Status: Accepted (2026-12-31)

Refines [ADR-0007](0007-music-modes.md).

## Context
Many songs start with a slow intro that doesn't suit a reel. The design already picked a 60s music window, but the user could move it only after the first cut. In [SP2](../spikes/SP2.md) the owner agreed with the automatic pick on all 3 test songs, and would also have chosen other sections of the same songs.
## Decision
- After a song is chosen and analysed, the **Song** screen shows its waveform with the best music window highlighted. The user can play it, drag it, or accept it and move on.
- The app offers **up to 5 suggested windows**, best first, plus **Start from the beginning**, which keeps the intro.
- Windows snap to a downbeat, or to a beat when the downbeats are unreliable.
- The default skips a slow intro. Candidates are scored on loudness, a strong opening, and starting at a section change.
- The user's choice is an input to the solver, which never moves it. `set_music_window` still changes it later as an edit op.
- The window is one continuous span. Joining separate parts of a song is out of scope for v1, because platform sync needs a single start time.
## Consequences
- Uploaded songs are analysed right after upload, before media understanding. SP2 measured under 10s a song on 4 CPUs.
- The waveform needs a small peaks file, deleted with the project's audio.
- ~~M1 uses the best automatic window. The picker ships in M2.~~ The picker ships in M1 ([ADR-0031](0031-cut-on-the-hits.md)). Scoring weights are tuned on more songs then.
