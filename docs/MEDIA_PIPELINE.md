# MEDIA PIPELINE

## 1. Sources ([ADR-0005](adr/0005-media-sources.md))
| Source | Flow | Notes |
|---|---|---|
| **Device** (M1) | Uppy + S3 multipart presigned URLs (R2 is S3-compatible) → `media_items` on completion | Resumable, retries per part, parallel parts. Browser makes thumbnails for instant UI. HEIC is converted server-side. Never transcode video in the browser |
| **Google Drive link** (M1) | The user pastes a link to a folder shared with "Anyone with the link" → worker lists it and the folders inside (up to 1,000 files and 50 folders) with an API key → R2 | [ADR-0033](adr/0033-drive-link-first.md). Nobody signs in. The link is dropped when the import ends |
| **Google Drive chooser** (M5) | Google Identity Services token client (scope **`drive.file`**) → **Google Picker** (files or a folder) → file IDs + short-lived access token sent to the API → worker downloads → R2 | `drive.file` gives access only to what the user picks. It is non-restricted, so no security assessment is needed *(verify)*. The token is used once and never stored |
| **Google Photos** (M1) | **Photos Picker API**: the page creates a session → user picks in Google Photos → the page asks our web server to copy each file → R2 | [ADR-0034](adr/0034-google-photos-page-open.md). The token stays in the page. Videos are converted copies, photos have no location. Album links can't be read |

The OAuth app stays in **testing mode with ≤ 100 test users** (invited friends), so no verification is needed. Users see an "unverified app" notice. Verification is only needed before going public.

## 2. Limits and formats
- ≤ **200 files**, ≤ **4 GB** per project. Per-user quotas apply.
- Photos: JPEG, HEIC/HEIF, PNG, WebP. Video: MP4/MOV, H.264/HEVC, **HDR (HLG/PQ)**, variable frame rate, any rotation. Live/Motion Photos are treated as photos.
- File type is validated by its real format (ffprobe / image decoder), not by extension. Decoding happens only in workers.
- Videos longer than 3 min: **analysis covers the first 3 min** plus scene sampling across the rest. The full clip stays usable for manual inserts.

## 3. Ingest job (per item)
1. Download or copy into R2 `originals/` (if not already there). Compute sha256, dedupe within the project.
2. `ffprobe` / image decode → metadata (dimensions, rotation, fps, HDR, duration, capture time, GPS).
3. **GPS → place name** server-side (cluster coordinates first, then reverse-geocode a few centroids: Nominatim at ≤ 1 req/s with attribution, or Google Geocoding free usage *(verify)*). Store only the place name on the item.
4. **Proxy:**
   - **video** → 1080p, or up to 1920 px tall for landscape clips above 1080p ([ADR-0028](adr/0028-larger-landscape-proxies.md)), constant 30 fps (or 60 if the source is ≥ 50 fps for slow-motion use), SDR (HDR tonemapped with `zscale` + `tonemap=hable`), H.264 high quality, rotation baked in, **metadata stripped**
   - **photo** → JPEG 2048px long edge, oriented, **EXIF stripped**
5. Thumbnails (and a small 512px image for AI).
6. Delete nothing yet. Originals are kept until retention, but exports read the proxies.

**In M1** (`media/prepare.py`): steps 1, 2, 4 and 5, without GPS. A file that can't be used becomes `skipped` with a code in `media_items.error`: `not_media`, `unsupported`, `broken`, `too_slow` (over 45 minutes) or `duplicate`. If our side keeps failing it becomes `failed` with `gave_up`. Place names (step 3) come later and need the original file.

## 4. Analysis
**Local (CPU, per item):**
- Quality: Laplacian-variance blur, optical-flow shake (per scene), exposure clipping, dark-frame detection.
- Scenes: PySceneDetect content detector. Sample 1–3 frames per scene.
- Faces: YuNet detect → SFace embed → stored in `faces`. Clustering per project after all items are processed (agglomerative, cosine threshold tuned in M0) → `people`.
- Embeddings: SigLIP2 on photos and scene frames → `embeddings` (pgvector). Used for dedupe and `find_media`.
- **Pre-filter:** drop clearly bad media (very blurry, black, duplicates) before AI calls, to save cost.

**AI (Gemini 3.5 Flash-Lite, batched):** typed `MediaAnalysis` with moments and timestamps (see [AI_MODELS.md](AI_MODELS.md)).

**Project-level:** people clustering, place clustering, `DirectorNotes`.

## 5. Rendering ([ADR-0013](adr/0013-visual-vocabulary.md))
**Segment render** (per slot, cached by `hash(slot spec + source sha + quality + renderer version)`):
- trim (`-ss`/`-to` on the proxy) → speed or ramp (`setpts`, `atempo` for kept audio)
- stabilisation for shaky clips: `vidstab` two-pass, with transforms computed once per scene and cached
- crop path → 1080×1920 (`crop` with expressions, or `sendcmd` keyframes), with smooth interpolation
- photo motion: pan-and-zoom (`zoompan` with path) or **parallax** (Depth Anything V2 Small depth map → OpenCV remap per frame in Python → mezzanine clip)
- normalisation (exposure and white balance per slot) → **look LUT** (`lut3d` .cube)
- output: mezzanine segment (H.264 high bitrate, constant fps)

**Assemble:**
- concat segments + transitions (`xfade` at section changes)
- text via **ASS subtitles** (libass, OFL fonts) for titles and captions with safe areas
- audio: music window + kept clip audio, ducked (`sidechaincompress`), fades, `loudnorm` to −14 LUFS
- output: **1080×1920, 30 fps (60 if most sources are 60), H.264 High, ~12–16 Mbps, AAC 320k, `+faststart`**

**In M1:** each shot has one crop, or one that moves in a straight line, around the faces ([ADR-0040](adr/0040-keep-faces-in-the-frame.md)); the middle if there are none; photos stand still, no transitions or text, always 30 fps. Segments are joined without encoding them again, which saved about two minutes in [SP4](spikes/SP4.md); transitions and text will have to be drawn inside segments or need a second encode. Loudness is measured once, then set with one volume change and a peak limiter.

**Preview:** the same pipeline at 480×854, fast preset. Segments cached separately per quality.

**Cover frame:** the director picks the best frame (highest moment score with faces) → JPG.

**Export variants:** `with_audio` and/or `no_audio` per music mode ([MUSIC.md](MUSIC.md)).

## 6. Performance budget (100 files, ~2 GB)
| Stage | Target | How |
|---|---|---|
| Ingest + local analysis | ~2 min | parallel batch workers (e.g. 4–8 concurrent), proxies first |
| AI understanding | ~1–2 min | batched calls, concurrency limit, pre-filter |
| Notes ready | **≤ 4 min** total | |
| First cut (plan + solve + preview) | **≤ 60s** | Flash plan ~10–20s, solve < 1s, preview from segments rendered in parallel |
| Refinement | **≤ 20s** | warm interactive worker, op parse 2–5s, changed segments only |
| Final export | **≤ 3 min** | parallel segment render at 1080p + assemble |
