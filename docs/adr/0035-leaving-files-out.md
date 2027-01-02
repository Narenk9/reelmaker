# ADR-0035: Leaving a file out keeps the rest of the reel
Status: Proposed (2027-01-02), waiting for the owner

## Context
After watching a reel, the owner wanted to take single photos and videos out of it. M1 spreads the reel evenly over all files (ADR-0029). With one file fewer, that spread would pick many other pictures too.
## Decision
- A file is **left out** by the user and can be taken back at any time. It stays in the project, and isn't deleted.
- The next reel keeps the files that the last one shows, adds files that are new or taken back since, and fills the gaps from the others.
- Asking again for an earlier choice gives exactly that earlier reel. Each reel is a new, immutable version, as before.
- It doesn't count towards the monthly reels, which count projects.
## Consequences
- A file that fills a gap can move its neighbours to other cuts.
- Left-out files still count towards the project's 200 files and 4 GB.
- The editor's "Remove" for a single slot (M3) stays a separate edit.
