# EVALUATION

## 1. Quality metrics (targets; finalise thresholds after M0)
| Metric | Definition | Target |
|---|---|---|
| **Beat alignment** | share of cuts within ±1 frame of a hit ([ADR-0031](adr/0031-cut-on-the-hits.md)), and the end on a downbeat | ≥ 95% |
| **Section alignment** | share of music section changes coinciding with an act boundary or transition | ≥ 90% |
| **Near-duplicates** | adjacent or near slots with SigLIP2 cosine > threshold | 0 |
| **Quality violations** | slots below blur/shake/exposure thresholds (unpinned) | ≤ 1 per reel |
| **Featured-person share** | screen time of featured people ÷ their share of the media | ≥ 1.5× |
| **Refinement correctness** | scripted golden requests → expected ops / expected EDL change | ≥ 90% |
| **Exported within ≤ 3 refinements** | real usage | ≥ 70% |
| **First-cut 👍 rate** | in-app rating | ≥ 70% |
| Speed and cost | p95 per stage; ₹ per reel | per PRD NFRs; ≤ ₹40 |

## 2. Golden set
- 5–10 of the owner's trip folders (private storage, never in git; manifests in `evals/golden/*.yaml`):
```yaml
id: goa-2026
media_dir: <private path or bucket prefix>
song: library:<track_id>
brief: {mood: fun, story: chronological, pacing: auto}
expect:
  featured: [Priya]
  must_include: [IMG_2231.MOV@12-16s, IMG_0450.HEIC]
  opener_candidates: [IMG_1999.MOV]
  forbidden: [IMG_3001.JPG]        # e.g. a blurry/private shot
refinements:
  - text: "make the beach part longer"
    expect_ops: [{op: extend_act, act: beach}]
  - text: "use the photo with the red boat after the sunset"
    expect_ops: [{op: insert_media, media: IMG_0777.HEIC, after_act: sunset}]
```
- The harness runs the full pipeline (real AI or replay), computes the metrics, stores `evals/results/<date>-<model-config>.csv`, and asks for a quick 👍/👎 + note per reel.

## 3. When to run
- **CI:** smoke test on 1 golden folder with `ReplayProvider` (deterministic, ₹0).
- **On prompt or model change:** full golden run with real AI (≈ ₹25 × folders).
- **Before each release:** full run. Results summarised in the PR.

## 4. Portfolio evidence
- A metrics table over releases. Before/after examples of refinement. Cost per reel trend. A 60s demo reel + a screen recording of the edit loop.
