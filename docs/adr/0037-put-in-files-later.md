# ADR-0037: Files that come later are put into the reel, not into a new one

Status: Proposed
Date: 2027-01-02

## Context
People remember photos only after they have made a reel and changed it. Adding files never changed the reel, but the only ways to use them were to replace a shot, or to make a new reel without the changes. The owner doesn't want people to lose their changes.

## Decision
- "Your reel" shows the files that aren't in it, new ones first. One can be dragged between two shots, or put first or last with a button.
- The edit op `insert_slot(slot, media_id, src_in, before)` does this. As when moving a shot (ADR-0036), **the cuts stay on their beats**, and each shot after the new one goes to the next place.
- A reel shorter than 60 s gets one more place at its end: up to the latest downbeat within 2 s, or else the latest hit, if a later file can still bring it to a downbeat. So it can end off a downbeat for a while (unlike ADR-0029).
- A reel that can't get longer **drops its last shot**, and the page says so. Its file goes back to those that aren't in the reel.
- Files count as new if they were added after the reel was made. Then "Check" leads to "Your reel" first. A new reel can still be made there.

## Consequences
- Putting in a file early in the reel gives all later shots another length.
- To keep the last shot of a full reel, the user puts it back, and then the one before it drops out.
