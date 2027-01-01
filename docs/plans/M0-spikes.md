# M0 spikes plan

> **Nothing here runs until the owner approves it.** Spikes are throwaway code in `spikes/spN-*/` on `spike/<slug>` branches that never merge. Each one ends with a findings PR that adds `docs/spikes/SPN.md` and amends the ADR it affects.

**Goal:** answer the questions that could change the design before M1 and M2 build on it.
**Spec:** [ROADMAP](../ROADMAP.md) M0, [PRD §9](../PRD.md), [AI_MODELS](../AI_MODELS.md), [ARCHITECTURE §2](../ARCHITECTURE.md)

## Global constraints
- Total spend ≤ ₹200, logged per run in `docs/spikes/spend.csv`. Stop and ask at ₹150.
- Paid calls happen only in SP1 and SP5. SP1 uses the Gemini **paid** tier, because free-tier content may be used to improve Google's products.
- The owner's media stays outside the repo. Findings contain numbers and descriptions, never images of people.
- Strip EXIF and GPS before any AI call.

## Verified prices (official pages, 2026-12-31)
| Item | Price | Source |
|---|---|---|
| `gemini-3.5-flash-lite` | $0.30 in / $2.50 out per 1M tokens | [Gemini pricing](https://aistudio.google.com/docs/pricing) |
| `gemini-3.8-flash` | $0.75 / $3.75 until 2026-12-31, then **$1.50 / $7.50** | [Gemini pricing](https://aistudio.google.com/docs/pricing) |
| Modal | $30 free credit a month; CPU $0.0000131 per physical core-second; 1 TiB egress a month included | [Modal pricing](https://modal.com/pricing), [egress](https://frontend.modal.com/docs/guide/network-egress-billing) |
| Cloud Run, request-based | 180,000 vCPU-seconds and 2M requests a month free, then $0.000024 per vCPU-second | [Cloud Run pricing](https://cloud.google.com/run/pricing) |

Not verified yet: the rupee rate, GCP egress to R2 from an Indian region, video tokens per second (SP1 measures it), and the OAuth verification rules for the Photos Picker (checked at the start of M5).

## Budget
| Spike | Limit | Expected | Why |
|---|---|---|---|
| SP1 | ₹120 | ~₹30 | About ₹2 per Flash-Lite pass over 30 items, several passes, plus two story plans |
| SP5 | ₹50 | ₹0 | Should fit both free tiers |
| SP2, SP3, SP4, SP6 | ₹0 | ₹0 | CPU work on this laptop in Docker; SP6 fits R2's free tier |
| Reserve | ₹30 | | |

## Spikes
Pass marks tagged **(proposed)** are my suggestions and need the owner's OK.

### SP1: Gemini understanding
- **Needs:** paid Gemini key; 20 photos and 10 clips; the owner's own list of the best moments, written *before* seeing any output.
- **Questions:** Are the moments, timestamps and emotions good enough to direct a reel? What does a real call cost in tokens and rupees? Does structured output stay valid?
- **Method:** draft the `MediaAnalysis` schema, run one batch with `gemini-3.5-flash-lite`, repeat three times to see how stable it is, then try two batch sizes. Finish with two story plans from `gemini-3.8-flash`.
- **Success (proposed):** at least 70% of the owner's best moments appear in the top half by score; timestamps are within 1s for at least 80% of clips; at least 95% of responses are valid on the first try; projected cost ≤ ₹40 per 100-item reel.
- **Drives:** ADR-0010 model choice, the R1 batch size, OQ-1, the BUDGET per-reel figure. If quality fails, try 3.8 Flash for R1 and re-cost it.

### SP2: Music
- **Needs:** 5 songs across moods, from Pixabay.
- **Questions:** Are Beat This! beats right by ear? Do All-In-One sections match what a listener hears? How long do they take on CPU? **What licences cover All-In-One, madmom and their model weights?**
- **Method:** check licences first. Render a click on every beat and a tone on every downbeat, then listen.
- **Success (proposed):** beats sound right on 5 of 5 songs and downbeats on at least 4; section changes within one bar on at least 4; under 2 minutes per song on 4 vCPU.
- **Drives:** OQ-3, ADR-0007's analysis path. If the licence or speed fails, use Beat This! plus a simple energy-based section finder.

### SP3: Faces
- **Needs:** group photos within the SP1 set, with permission from the people in them.
- **Questions:** Does YuNet + SFace group people correctly? Which cosine threshold works? Do SFace's data terms allow our use?
- **Method:** hand-label the people, sweep the threshold from 0.2 to 0.6, plot wrong merges against wrong splits.
- **Success (proposed):** no two different people merged among the main 4–5 people; at most 2 clusters per person.
- **Drives:** OQ-4, the clustering threshold. If it fails, add a "merge these people" action to the director's notes.

### SP4: Smart crop and render
- **Needs:** 3 landscape clips, 1 HDR clip, 1 variable-frame-rate clip.
- **Questions:** Does the crop path follow the subject smoothly? How long does a 60s reel take at 480p and 1080p? **Is a crop from a 1080p proxy visibly softer than one from the original?**
- **Method:** crop paths from face detections with smoothing and a deadband; render the same 60s edit from proxies and from originals; compare side by side on a phone.
- **Success (proposed):** the subject stays in frame at least 95% of the time with no visible jitter; 480p in ≤ 30s and 1080p in ≤ 3 min on 4 vCPU.
- **Drives:** OQ-5, ADR-0012 speed targets, proxy size, whether export reads originals.

### SP5: Worker hosting
- **Needs:** SP4's render script in the worker image; Google Cloud and Modal accounts with spend limits set by the owner.
- **Questions:** What are the cold start, render time and egress cost on Cloud Run and on Modal?
- **Method:** the same image on both. Take 10 cold starts and 10 warm runs of a 3-segment preview, then 3 full exports. Read the bill rather than estimating it.
- **Success (proposed):** cold start plus a 3-segment preview ≤ 15s at p95, which leaves 5s for the AI call inside the 20s refinement target.
- **Drives:** OQ-2, the ADR-0009 amendment that picks the host. If both pass, choose the cheaper at 30 reels a month.

### SP6: Mobile upload
- **Needs:** an R2 bucket, an iPhone and an Android phone (borrowed is fine), a temporary HTTPS page.
- **Questions:** Does an Uppy multipart upload survive app switching, screen lock and a dropped connection?
- **Method:** upload 20 files including one over 500 MB. Repeat with a 60s app switch, a screen lock and 30s of airplane mode.
- **Success (proposed):** every file arrives with a matching checksum on both phones, and no completed part is sent again.
- **Drives:** the M1 upload design and the wording of "you can leave this page". If iOS stops background uploads, the UI must say to keep the page open.

## Order
SP2, SP3 and SP4 cost nothing and can start first. SP1 needs the Gemini key. SP5 needs SP4's script. SP6 needs R2.

## Done when
- [x] SP1 to SP6 each have a findings page and a stated decision
- [x] ADR-0009 names the worker host
- [x] Total spend is recorded and ≤ ₹200 (₹84; Google Cloud's SP5 charge is still to be confirmed)
