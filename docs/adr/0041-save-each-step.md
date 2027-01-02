# ADR-0041: A Save button in each step, and the reel says what it doesn't show yet
Status: Proposed (2027-01-02), waiting for the owner

## Context
Choices in the steps were stored as the user made them, without saying so. A finished reel doesn't change by itself (ADR-0036), so after going back and changing something, the later steps looked as if the change was lost. The owner asked for a button that confirms each step.
## Decision
- Steps 1 to 3 have a **Save and go on** button. It waits until everything is stored, and only then goes on. If something couldn't be stored, it stays and says so.
- Choices are still stored as they are made, so that nothing is lost when the page closes. Two things wait for the button or for leaving the step: cuts that were just tapped, and a new part of the song that would remove tapped cuts. The line next to the button says "Saving…", "Not saved yet", "Everything is saved", that files are uploading, or that a change wasn't saved.
- **With a finished reel, the same line, the Check step and "Your reel" name what the reel doesn't show yet**, such as "the new order and the new part of 2 videos". "Update my reel" leads to the Check step.
- The reel is never made again without asking. A new reel drops changes to single shots, and the Check step says so first.
- For this, the project keeps what its last whole reel was made from (`projects.made_from`). Files put in or taken out by hand in "Your reel" don't count as missing.
- Reels from before this have no such record, so nothing is said about them until a new one is made.
## Consequences
- Going back to the earlier choice makes the message go away again.
- Several changes in different steps need only one new reel.
