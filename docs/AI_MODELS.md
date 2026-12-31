# AI MODELS

Decision: **Gemini for all roles in v1**, behind a `ModelProvider` adapter, with a **golden-set evaluation harness** deciding any future swap ([ADR-0010](adr/0010-gemini-with-eval-harness.md)). Model IDs live in config. **Verify IDs and prices before building**: the names below were taken from official pricing pages on 2026-12-30.

## 1. Roles
| Role | Model (v1) | Input | Output (typed) | Est. cost per reel |
|---|---|---|---|---|
| **R1 Media understanding** | Gemini **3.5 Flash-Lite** (native video with timestamps) | photos (downscaled, EXIF stripped) + video proxies at low fps (default resolution ≈ 100 tokens/s), in batches | `MediaAnalysis` per item: people (face crops linked to clusters), place hints, activity, emotion, **moments** with `[in,out]`, peak, score, tags, quality notes | ~$0.10 |
| **R1b Director's notes** | 3.5 Flash-Lite | analysis summaries + people clusters | `DirectorNotes` | ~$0.01 |
| **R2 Director (story plan)** | Gemini **3.8 Flash** | analysis JSON + ~30 key thumbnails + music structure + brief + notes | `StoryPlan` | ~$0.17 (2027 prices) |
| **R3 Self-check** | 3.5 Flash-Lite | ~20 frames from the first cut + plan | `Critique` (issues → ops) | ~$0.01 |
| **R4 Refinement** | 3.5 Flash-Lite (+ `find_media` tool) | request + compact summary | `RefineResult` (ops or clarify) | < $0.01 each |
| **Total** | | | | **≈ $0.29 ≈ ₹25** |

**Non-LLM models (CPU, ₹0):**
- SigLIP2 embeddings: dedupe and retrieval.
- YuNet (detection) + SFace (embedding) faces, clustered per project.
- Quality heuristics: Laplacian blur, optical-flow shake, histogram exposure.
- PySceneDetect.
- Beat This! + our own section finder (music).
- Depth Anything V2 *Small* for parallax (check the licence of the chosen variant).

## 2. Adapter
```python
class ModelProvider(Protocol):
    async def generate(self, role: AIRole, prompt: Prompt, media: list[MediaRef],
                       schema: type[BaseModel], tools: list[Tool] | None = None,
                       cache_key: str | None = None) -> AIResult: ...
```
- **Gemini adapter:**
  - structured output with JSON schema
  - Files API for video proxies (delete after use)
  - **context caching** for refinement sessions (cache the project summary)
  - retries with backoff on 429/5xx
  - request timeout
- **`MockProvider`:** deterministic fixtures for tests and CI. **`ReplayProvider`:** recorded real responses keyed by request hash.
- Every call writes `cost_ledger` (tokens, ₹) and checks the **monthly cap** and **kill switch** first.
- **Config:** `config/models.yaml` maps role → model ID, parameters, fallback.

## 3. Prompts
- Stored as versioned files `ai/prompts/<role>/vN.md`. The `prompt_version` is recorded with outputs.
- **Use these terms exactly** (CONTEXT.md). Always provide **person IDs** from clustering ("Person A"), plus user-given names from R2 onwards. Never ask the model to identify real people.
- Ask for **evidence fields** (e.g. why a moment scores high), which improves calibration and debugging.
- R2 receives the **editing principles** as a checklist:
  - strongest opener
  - escalate into the loudest section
  - featured people present in each act
  - variety of shot types
  - resolve at the end
  - ≤ 2s photos
  - avoid near-duplicates

## 4. Privacy rules for AI calls
- **Paid tier only** (free-tier data may be used for training and reviewed by people). The paid tier still logs for abuse monitoring for a limited period *(verify)*.
- Send **proxies and downscaled images only**. **Strip EXIF/GPS.** Send place *names* resolved server-side instead.
- No cross-project context. No storing user media in prompts beyond the request.

## 5. Evaluation harness (`evals/`)
- **Golden set:** 5–10 of the owner's trip folders (stored privately, never in git) + a manifest of expected properties per folder (who should be featured, must-include moments, a good opener candidate).
- **Automatic metrics:** see [EVALUATION.md](EVALUATION.md) (beat alignment, duplicates, quality violations, featured-person share, refinement correctness on scripted requests, cost and latency per role).
- **Human rating:** a quick 👍/👎 + note per run, stored in `evals/results/*.csv`.
- **Runs:** on every prompt or model change (CI smoke test on 1 folder with replay; full run manually).
- **Swap candidates to evaluate later:** Claude Haiku 5.5 (R4), Claude Sonnet 5.6 (R2), Gemini 2.5 Flash-Lite (R1, cheaper), Qwen3-VL/Omni (self-host path).

## 6. Risks
- Gemini 3.8 Flash **doubles in price on 2027-01-01**. Gemini 3.1 Flash-Lite **retires 2027-05-07** (don't use it). Preview models can change, so pin stable IDs.
- Rate limits on a new paid account *(verify)*: batch R1 calls and throttle.
- No reliable public benchmark compares these models on video understanding. **Your golden set is the benchmark.**
