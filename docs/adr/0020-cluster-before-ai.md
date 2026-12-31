# ADR-0020: Cluster faces and resolve places before the AI call
Status: Accepted (2026-12-31)

## Context
ARCHITECTURE ran clustering and geocoding after media understanding, but the prompt needs their output. PRIVACY said the AI sees user-given names, which don't exist until the director's notes.
## Decision
Face clustering and reverse geocoding run **before** media understanding. That call gets "Person A" labels and place names. User-given names are used only from the story plan onwards.
## Consequences
Naming a person never triggers re-analysis. Clustering must wait for every item's local analysis, which counts against the 4-minute notes target.
