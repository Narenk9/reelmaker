# ADR-0007: Three music modes, one pipeline; library default; no manual BPM
Status: Accepted (2026-12-30). The default mode changed in [ADR-0030](0030-own-song-first.md)

## Context
Instagram in-app music can't be downloaded and is licensed in-app only. The engine needs a real audio file.
## Decision
`AudioSource {library | upload | platform_sync}` → a single analysis path → export variants. **Library (20–30 hand-curated royalty-free tracks with licence snapshots) is the default.** Own file = with audio + warning. Platform sync = **both with-audio and no-audio exports** + a start-offset card. No manual BPM entry in v1.
## Consequences
Minimal technical debt (one abstraction + one extra export variant). Licensing explained honestly in the UI.
