# ADR-0036: Change single shots in a finished reel, already in M1
Status: Proposed (2027-01-02). The owner chose "make the reel first, then fix single shots"; the details below wait for their OK

## Context
Reviewing every moment before the first reel takes too long: 40 moments took the owner 9 minutes, and one of them was skipped. A bad shot is easier to see in a finished reel. The editor for that was planned for M3.
## Decision
- After watching, the user clicks a shot and changes only that one: another moment of its video, longer or shorter, or another file. The review of moments before the reel (ADR-0025) becomes optional.
- Shots can be dragged to another place. **The cuts stay on their beats and only the pictures move**, so each shot gets the length of its new place. Only if one wouldn't fit, or a place in between was made longer than 2 s by the user, each shot takes its length along and the cuts go to the nearest hits.
- Three edit ops do this: `replace_slot(slot, media_id, src_in)`, `resize_slot(slot, end)` and `move_slot(slot, before)`. They name the result, not a step like "one beat longer", so that the browser's preview and the worker can't understand them differently. Both are tested with the same examples.
- Changes are collected in the browser and sent together. They make one new version from the one that was watched.
- A shot still starts and ends on a hit, and lasts at least 1/3 s. A photo lasts at most 2 s. **A video may be longer than 2 s if the user asks for it.**
- A longer shot takes its time from the next ones. A shot that is left without enough time drops out. The reel keeps its length.
- Leaving a file out of a finished reel now replaces only its own shots, with the unused file taken closest to it.
## Consequences
- A new reel from the Check step starts over, without these changes. The step says so.
- Changes that weren't made yet are lost when the page is closed. The page warns about that.
- If every file is already in the reel, nothing can fill a gap. The user is sent to the Check step for a shorter reel.
