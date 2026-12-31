# ADR-0008: Hybrid: AI directs meaning, code edits timing
Status: Accepted (2026-12-30)

## Decision
Gemini produces a typed **StoryPlan** (meaning, story, look). A **deterministic constraint solver** produces the **EDL** (beat-exact timing). Refinement = typed **edit operations** re-solving only affected acts. ffmpeg renders from the EDL with a segment cache.
## Consequences
Exact beat sync, reliable refinements, testable with golden EDLs, cheap refinements. Rejected: LLM-generated timelines, pure rules, multi-agent setups.
