# ADR-0032: The page asks for progress every 3 seconds
Status: Proposed (2027-01-02), waiting for the owner

Would replace "Progress events go to a `project_events` table → Supabase Realtime → UI" in ARCHITECTURE.md for M1. Realtime stays part of the stack in [ADR-0009](0009-stack.md).

## Context
Realtime needs the browser to talk to Supabase directly with the user's sign-in token. So far only our server does, and the token is in a cookie that scripts can't read. Preparing files and making a reel take seconds to minutes, so news that is 3 seconds old is good enough.
## Decision
- While files, a song or a reel are being worked on, the open page asks our server for the current state every 3 seconds. It stops when nothing is running, the page is hidden, or there is no connection.
- The worker keeps the percentage in `projects.progress`. `project_events` stays unused for now.
## Consequences
- The sign-in token stays out of reach of scripts, and the existing access rules cover progress too.
- Reloading the page shows the right state, because nothing depends on having seen earlier events.
- Each open page makes about 20 requests a minute while something is running. Look at this again when many people use it at once, or for the chat in later milestones.
