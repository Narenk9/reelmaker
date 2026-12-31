# ADR-0026: Our own section finder replaces All-In-One
Status: Accepted (2026-12-31)

Refines [ADR-0007](0007-music-modes.md).

## Context
The design used All-In-One to find song sections (intro, verse, chorus). It depends on madmom, whose models are licensed for non-commercial use only (CC BY-NC-SA 4.0). In [SP2](../spikes/SP2.md) a small section finder of our own gave good music windows on all 3 test songs.
## Decision
- Beats and downbeats come from **Beat This!**, run without its optional madmom step.
- Section changes come from **our own section finder**. It compares timbre and loudness bar by bar and marks changes on downbeats.
- All-In-One and madmom are not used anywhere, including offline work on library tracks.
- Sections have positions and an energy level, but no names such as "chorus".
- When a song's downbeats are unreliable, the engine falls back to beats.
## Consequences
- The music analysis has no non-commercial parts, and takes under 10s a song on 4 CPUs.
- Tested on 3 songs only. Check it on more songs, including the first library tracks, before M2 tunes the window scores.
- If section names are needed later, that is a new decision.
