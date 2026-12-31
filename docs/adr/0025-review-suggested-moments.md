# ADR-0025: A quick review of the AI's suggested moments before the first cut
Status: Accepted (2026-12-31)

Refines [ADR-0004](0004-interaction-model.md).

## Context
The owner found it tedious to search their own clips for the best moments. In [SP1](../spikes/SP1.md) Gemini found most of them, but its scores and story plans didn't predict the owner's favourites. The owner then tried a page that plays suggested moments one at a time to keep or skip. They kept **39 of 40**, took **9.1 minutes**, liked hearing the original sound, and asked for it in the product.

Two lessons follow. The suggestions are good enough to keep by default. Keep or skip alone doesn't narrow them down: the kept moments run to over 4 minutes, and a reel is 60 seconds.
## Decision
- **Review moments** is the first part of the director's notes: one short clip at a time, best first, playing with its original sound.
- Every suggestion is **kept by default**. The user acts only on exceptions:
  - **Favourite** → must-include
  - **Skip** → excluded
  - **Keep sound** → its original audio plays under the music
- It opens with the best 20. "Show more" loads the rest. The user can stop or skip the step at any point, and every choice can be undone.
- When there are more favourites than fit in 60 seconds, the UI says so and asks which to drop. It never drops one silently.
- Moments that are only kept stay candidates. The director and solver choose among them.
## Consequences
- `DirectorNotes` stores favourites, exclusions and keep-sound choices by moment ID. `keep_clip_audio` in the solver input is filled from them.
- Ingest makes a short preview per suggested moment. It is deleted with the media.
- Ships in M2 with the director's notes screen. The visual design is still to be done.
- The count of 20 is a starting point. At the owner's pace it takes about 4.5 minutes. Measure it with friends in M2.
