# ADR-0038: The user can put the files in their own order
Status: Proposed (2027-01-02), waiting for the owner

## Context
M1 shows everything in the order it was taken. The owner wants to move the files in step 1 as well, not only the shots of a finished reel (ADR-0036).
## Decision
- The user holds a file and drags it to another place, or uses First, Earlier, Later and Last when looking at it.
- **An automatic reel follows this order.** Until the user moves something, it is the order they were taken.
- A file that comes later goes after the one taken just before it, wherever the user has put that one.
- "Sort by time" goes back to the order they were taken.
- It changes the next reel, not one that is already made. That one keeps the changes to its shots.
## Consequences
- Another order is another reel, also with the same files and song. It doesn't count towards the monthly reels.
- Later (M2), the AI's story may suggest an order. Files the user moved should then stay in theirs.
