# ADR-0029: A shorter reel when the media can't fill 60 seconds
Status: Accepted (2027-01-01)

## Context
A reel is 60s long. With few photos or short clips there isn't enough media, because photos last 2s at most and no media is repeated next to itself. This answers the media half of OQ-8.
## Decision
- When the usable media can't fill 60s, the app makes a **shorter reel that ends on a downbeat**. It doesn't stretch photos, loop clips or repeat media to reach 60s.
- The app says why, and how to get a longer one.
- The music ends with the picture, at that downbeat.
## Consequences
- The EDL's duration is a result, not a constant: at most 60s, and always ending on a downbeat.
- Still open: the shortest reel worth making, and songs shorter than 60s. Library tracks are all longer, so the second matters only when users add their own songs.
