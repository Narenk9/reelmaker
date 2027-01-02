# ADR-0039: The user can trim a video before the reel is made
Status: Proposed (2027-01-02), waiting for the owner

## Context
An automatic reel shows up to 2 s of a clip, or several parts of a long one, from the middle (ADR-0029). The owner often knows which moment of a video they want, and wants to choose it in step 1.
## Decision
- Looking at a video in step 1, the user drags its start and end, or moves the whole part. The video plays this part again and again.
- **The reel only uses this part**, and prefers trimmed videos to other files. One can still be missing if every place between two cuts is longer than its part, such as with slow tapped cuts. It is then in the row "Not in the reel yet".
- A part is at least 1 s long. A shorter one would fit few places between two cuts.
- It is a setting of the file. The stored video isn't changed, and all of it can be used again at any time.
- It counts for the next reel. In a finished reel, a shot that is swapped or put in starts from this part, and the user can still slide it anywhere (ADR-0036).
## Consequences
- A part longer than 2 s can show up as several shots, or only partly.
- Later (M2), the AI's suggested moments stay inside the part.
