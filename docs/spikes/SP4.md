# SP4 findings: smart crop and render (2026-12-31)

**Outcome: face-following crops work. Both speed targets were missed on this laptop, so SP5 must decide them on real worker hosts. Render from working copies (proxies), never straight from HDR originals.**

## Method
- 37 clips, every one HDR HEVC. One is 4K (upright); the rest are 1080p or 720p. 15 have a variable frame rate.
- One 60s edit of 20 shots of 3s: 13 landscape, 7 upright. No titles, transitions, stabilisation or colour looks yet.
- Crop path: YuNet 5 times a second, stay with the same person, ignore small moves, then smooth.
- Docker limited to 4 CPUs on an i3-1315U. **The laptop was on battery when checked and reported 1.2 GHz**, so treat these times as pessimistic.

## Crop results
| Check | Result | Pass mark |
|---|---|---|
| Landscape shots with a face to follow | 9 of 13 | |
| Tracked face fully inside the crop | 135 of 135 samples | ≥ 95% |
| Direction reversals (a sign of jitter) | 0 | no visible jitter |
| Fastest pan | 16 px per frame, in one shot | |

The face position comes from the same detections that steer the crop, so this measures the smoothing, not detection mistakes. The 4 shots without faces stayed centred. Jitter still needs the owner's eye.

## Speed for the 60s reel
| Render | Shots | Joining | Total | Target |
|---|---|---|---|---|
| 480p from proxies | 34s | 10s | 44s | 30s |
| 480p, join without re-encoding | 33s | 6s | 39s | 30s |
| 1080p from proxies | 161s | 145s | 307s | 180s |
| 1080p, join without re-encoding | 201s | 11s | 212s | 180s |
| 1080p from originals | 1340s | 166s | 1506s | 180s |

- Rendering from originals is about 5 times slower, because each shot repeats the HEVC decoding and HDR conversion.
- Joining without a second encode saves about two minutes at 1080p, but titles and transitions would then have to be drawn inside the shots.
- The cheaper scaler gave no speed gain. The 161s and 201s runs did the same work otherwise, so timings here vary by roughly 25%.
- **Making the proxies is the slow part of ingest.** Speed was about 0.5 times real time for a typical clip with two jobs running, and 0.08 times for the 4K clip (20s took 4 minutes). A trip like this one has about 13 minutes of footage.

## Sharpness
A 9:16 crop from a 1080p proxy keeps about 58% of the fine-detail score of the same crop from the 4K original. Side by side it looks slightly softer, not blurred. This was one indoor clip. For 1080p sources the proxy keeps the full resolution.

## Consequences
- Export reads proxies by default. For landscape 4K clips, make the proxy taller instead of going back to the original. Accepted as [ADR-0028](../adr/0028-larger-landscape-proxies.md), at up to 1920 px tall.
- SP5 should run this script on both hosts, and also time proxy creation for the 4K clip.
- Test splitting one reel's shots across several workers, because shots are independent.
- Every HDR clip needs tone mapping, so HDR is the normal case, not an edge case.
