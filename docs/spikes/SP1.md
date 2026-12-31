# SP1 findings: Gemini understanding (2026-12-31)

**Outcome: Gemini is good at finding usable moments and poor at guessing which ones the owner loves.** It listed 13 to 16 of the owner's 17 best moments in the runs with the final prompt. Its scores only partly put them first, so the app needs a quick review step. The owner later kept 39 of 3.8 Flash's top 40 suggestions, so most suggestions are good even when they weren't on the original list.

## Method
- 38 clips (about 14 minutes) and 20 photos from one trip. The owner wrote 17 best moments before any AI ran.
- Clips were shrunk to 480p at 10 fps, photos to 1024 px. All 58 copies were checked for leftover metadata; none had any.
- The key was confirmed as paid tier with a text-only call before any media was sent. All calls used `store: false`.
- A moment counts as found when it overlaps the owner's by at least half of the shorter one.

## Results
| Run | Model | Setup | Found of 17 | In top half by score | Start within 1s | Cost |
|---|---|---|---|---|---|---|
| 1 | 3.5 Flash-Lite | first prompt | 12 | 7 | 90% | ₹5.2 |
| 2 | 3.5 Flash-Lite | asks for a moment per scene | 14 | 8 | 92% | ₹5.4 |
| 3 | 3.5 Flash-Lite | + owner's taste | 14 | 11 | 83% | ₹5.6 |
| 5 | 3.5 Flash-Lite | same as 3 | 13 | 9 | 82% | ₹5.3 |
| 6 | 3.5 Flash-Lite | same as 3 | 13 | 10 | 73% | ₹5.1 |
| 7 | 3.5 Flash-Lite | same, batches of 5 | 14 | 8 | 83% | ₹5.4 |
| 9 | 3.5 Flash-Lite | same as 3, ids locked | 13 | 8 | 91% | ₹5.4 |
| 4 | 3.8 Flash | no taste | 16 | 10 | 71% | ₹15.5 |
| 8 | 3.8 Flash | + owner's taste | 16 | **13** | 64% | ₹14.4 |

| Pass mark (proposed) | Result |
|---|---|
| ≥ 70% of best moments in the top half | **Missed** by Flash-Lite (41% to 65%). Met once by 3.8 Flash with taste (76%) |
| Times within 1s for ≥ 80% | Met in 6 of 7 Flash-Lite runs; missed by 3.8 Flash |
| ≥ 95% valid on the first try | **Missed** until ids were locked in the schema; then 6 of 6 calls, too few to prove 95% |
| ≤ ₹40 per 100-item reel | See cost |

**Read these with care.** One trip and 17 moments is a small sample. Runs with the same setup differed by up to 3 moments. The taste sentence was written after the owner described their favourites, so it helps more here than a stranger's brief would. Being in the top half is a weak test, since chance alone gives about half.

### Story plans (3.8 Flash)
Two plans, each choosing about 21 of 78 to 92 candidates. Both had valid ids, no repeats, shares adding to 100 and a sensible order from the festival to the lakes. Each used only 4 of the owner's 17 moments, about what chance would give. The plan is coherent, but it isn't the owner's choice.

## Cost
- Total spent: **₹84**, at a deliberately high ₹95 per dollar.
- Per 100 items: about ₹9 for Flash-Lite, or ₹26 for 3.8 Flash.
- A story plan cost ₹7 to ₹9, mostly for frames at roughly 1,100 tokens each. 3.8 Flash doubles in price on 2027-01-01, so that becomes ₹15 to ₹19 unless frames are sent at low resolution or only for a shortlist.
- Flash-Lite plus one plan stays under ₹40 per reel. 3.8 Flash for both would not, from tomorrow.

## Consequences
- **Keep 3.5 Flash-Lite for R1**, with the scene-by-scene prompt and the brief's taste included.
- **Make reviewing moments quick and prominent:** short clips, best first, keep or skip, with skipping the whole step still allowed. The owner tried a local prototype with 40 moments: 39 kept, 1 skipped, 9.1 minutes, and asked for it in the product ([ADR-0025](../adr/0025-review-suggested-moments.md)).
- Kept moments become must-include preferences for the solver, not hints to the model.
- Set `store: false` on every Gemini call. The Interactions API stores requests by default.
- Lock ids with an enum in the schema. The small model garbled free-text ids.
