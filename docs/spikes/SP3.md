# SP3 findings: faces (2026-12-31)

**Outcome: YuNet + SFace groups this trip well at a cosine threshold of 0.40.** SFace's training-data terms remain unclear.

## Method
331 faces of at least 40 px came from 6 photos and 37 clips (310 frames, at most about 12 per clip). Grouping is average-linkage. There were no hand labels. Instead, two faces in the same frame must be different people, which gives 268 known "different" pairs. This finds wrong merges but not wrong splits.

## Results
| Threshold | Groups | Groups of 5+ faces | Known-different pairs merged (of 268) |
|---|---|---|---|
| 0.20 | 26 | 7 | 5 |
| 0.30 | 45 | 9 | 1 |
| 0.35 | 58 | 7 | 1 |
| **0.40** | 72 | 7 | **0** |
| 0.50 | 89 | 7 | 0 |
| 0.60 | 116 | 9 | 0 |

- At 0.40 the seven largest groups each looked like one person when checked by eye, across sunglasses, hats and night light. The owner then reviewed the groups and found no mixing.
- One or two people looked split into a main group and a smaller one, mostly from dark or blurred frames.
- Most of the 72 groups are strangers or blurred faces with 1 to 3 pictures. The product should show only groups of about 5 or more.
- Cost: about 0.3s of 4-CPU time per sampled frame, including video decoding.
- One caution: one person has over half of the faces, so this set tests smaller groups less.

## Licence
- YuNet's files are MIT. SFace's folder in OpenCV Zoo is Apache-2.0.
- The SFace paper trains on CASIA-WebFace, VGGFace2 and MS-Celeb-1M, which are research datasets. Which one the published file used, and whether commercial use is fine, is [an open question](https://github.com/opencv/opencv_zoo/issues/336) with no maintainer answer found.
- Reasonable for private testing. Settle it before any public or commercial launch.

## Consequences
- Set the clustering threshold to 0.40 and keep it configurable.
- Keep a "merge these people" action, because splits do happen.
