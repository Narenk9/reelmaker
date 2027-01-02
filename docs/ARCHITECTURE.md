# ARCHITECTURE

## 1. Principles
1. **The AI directs, code edits** ([ADR-0008](adr/0008-ai-director-code-editor.md)). The LLM decides *meaning* (what matters, story, look). Deterministic code decides *timing* (beats, durations, cuts) and rendering.
2. **Everything that changes a reel is a typed edit operation.** Chat and gestures share one path. Versions are immutable.
3. **Analyse once, edit many times.** Analyses are cached by checksum. Refinements never re-analyse.
4. **One pipeline, configurable variants** (music modes, media sources) instead of parallel features.
5. **Vendor-neutral seams:** `MediaSource`, `ModelProvider`, `Storage`, `Renderer` interfaces.
6. **Production habits from day one:** idempotent jobs, observability, row-level security, cost ledger, tests on golden data.

## 2. Components and deployment

```mermaid
flowchart LR
  subgraph Client["Browser (mobile/desktop)"]
    UI[Next.js app<br/>brief · notes · player + story strip + chat · export]
    UP[Uppy multipart upload]
    GP[Google Picker / Photos Picker]
  end
  subgraph Vercel
    API[Next.js route handlers / server actions<br/>auth checks, presign, enqueue, share links]
  end
  subgraph Supabase["Supabase (Free → Pro)"]
    AUTH[Auth: Google + magic link]
    PG[(Postgres + RLS + pgvector<br/>domain tables, jobs queue, cost ledger)]
    RT[Realtime: progress events]
  end
  subgraph R2["Cloudflare R2 (private)"]
    OBJ[(originals · proxies · thumbs · segment cache · renders)]
  end
  subgraph Workers["Python workers (one container image)"]
    WS["worker-api (request-driven service)<br/>plan, solve, refine, preview"]
    WJ["worker-batch (jobs)<br/>ingest, analyze, music, final render, cleanup"]
  end
  subgraph AI
    GEM[Gemini API, paid tier<br/>3.5 Flash-Lite · 3.8 Flash]
  end
  SCHED[Scheduler: sweeper, retention, keep-alive]

  UI --> API
  UP -->|presigned parts| OBJ
  GP -->|picked file ids + short-lived token| API
  API --> PG
  API -->|trigger| WS & WJ
  WS & WJ --> PG
  WS & WJ --> OBJ
  WS & WJ --> GEM
  PG --> RT --> UI
  SCHED --> WJ
  UI --> AUTH
```

### Worker hosting: Modal ([ADR-0027](adr/0027-workers-on-modal.md))
- `worker-api` (interactive) and `worker-batch` (heavy work) run on **Modal** from the same container image, and scale to zero.
- [SP5](spikes/SP5.md) measured both hosts: equal speed, but Modal costs less and includes $30 of compute and 1 TiB of outgoing data a month.
- Hosting code stays in a thin layer, so the image can move to Cloud Run if needed.

### Job dispatch
- The `jobs` table in Postgres is the queue (`SELECT … FOR UPDATE SKIP LOCKED`). Each job has an `idempotency_key`, `attempts`, `run_after` (backoff) and `status`. Ingest gets 5 attempts, waiting at least 30 s, 1, 2 and 4 min. Delivery is at least once.
- An API route inserts a job, then **triggers** a worker (Modal spawn) if none is draining. Workers drain the queue and exit.
- A **sweeper** (scheduled every 5 min) re-queues stale locks (a running job refreshes its lock every minute, and is stale after 5), ends exhausted jobs as `dead` (view `dead_letters`), starts a worker if a waiting job is due, and triggers retention and cleanup.
- Progress events go to a `project_events` table → **Supabase Realtime** → UI. M1 asks every 3 seconds instead, as proposed in [ADR-0032](adr/0032-progress-by-asking.md).

## 3. Key flows

### 3.1 Upload → analysis → director's notes
```mermaid
sequenceDiagram
  participant U as Browser
  participant A as Next.js API
  participant R as R2
  participant Q as Postgres (jobs)
  participant W as worker-batch
  participant G as Gemini
  U->>A: create project, presign multipart
  U->>R: upload parts (resumable)
  U->>A: complete → media_items rows
  A->>Q: enqueue ingest(item) per item + analyze_music
  W->>R: read original → write proxy + thumbs (strip EXIF)
  W->>W: local analysis: blur/shake/exposure, scenes, faces (YuNet+SFace), SigLIP2 embeddings
  W->>W: cluster faces (Person A, B…), reverse-geocode places, music analysis (Beat This!, section finder)
  W->>G: batched media understanding (proxies, low fps, cluster labels, place names) → typed MediaAnalysis JSON
  W->>G: director's notes (Flash-Lite)
  W-->>U: Realtime events: progress → notes ready
```

### 3.2 First cut
`StoryPlan` (Gemini 3.8 Flash, typed) → **solver** → `EDL v1` → **preview render** (480p, segment cache) → Realtime "ready" → player + story strip.

### 3.3 Refinement
```mermaid
sequenceDiagram
  participant U as Browser
  participant A as API
  participant S as worker-api
  participant G as Gemini Flash-Lite
  U->>A: "make the beach part longer" (+ selected slot)
  A->>S: refine(project, version, text, selection)
  S->>G: request + compact plan/EDL summary + tools (find_media via SigLIP2)
  G-->>S: [EditOp...] (validated) or ClarifyQuestion
  S->>S: apply ops → re-solve affected acts (pins respected) → EDL v(n+1)
  S->>S: render changed segments only → preview
  S-->>U: new version ready (≤ 20s target)
```
Gestures (drag, long-press) call the same `apply ops` path without the LLM.

### 3.4 Export
`render_final(version, variants)` → segments at 1080p from proxies → concat + transitions + audio mix + text + loudness → R2 → signed URL + cover frame + credit line → email if the user left the page.

## 4. Repository layout (monorepo)
```
reelmaker/
  apps/web/                 # Next.js (App Router, TS, Tailwind, shadcn/ui, Uppy, dnd-kit, Supabase JS)
  services/worker/          # Python (uv): ingest, analysis, ai, music, engine, render, jobs
    reelmaker_worker/
      domain/               # pure typed models: StoryPlan, EDL, EditOps (no IO)
      engine/               # pure: solver, constraints, op application, diffing (no IO)
      media/                # ffmpeg builders, proxies, tonemap, stabilize, crop paths, parallax
      analysis/             # quality heuristics, scenes, faces, embeddings, geocode
      music/                # beat_this, section finder, energy, window selection
      ai/                   # ModelProvider port, gemini adapter, prompts/, schemas
      sources/              # MediaSource: device(r2), drive, photos
      jobs/                 # queue, dispatcher, handlers, sweeper, retention
      api/                  # worker-api HTTP (FastAPI) for interactive calls
  packages/schemas/         # JSON Schemas generated from Pydantic + generated TS types
  supabase/                 # migrations, RLS policies, seed (library tracks)
  evals/                    # golden set manifests, harness, results
  docs/                     # this design pack
  graphify-out/             # GRAPH_REPORT.md + graph.json (committed)
  compose.yaml              # local web + worker containers
  Makefile                  # make check, schemas, graph, up
  CLAUDE.md  AGENTS.md  .mcp.json
```
**Schema source of truth:** Pydantic models in `services/worker/reelmaker_worker/domain` → exported JSON Schema → generated TS types in `packages/schemas`. CI fails if the generated files are out of date.

## 5. Ports
```python
class MediaSource(Protocol):          # device | drive | photos
    async def fetch(self, ref: SourceRef, dest: StorageKey) -> MediaMeta: ...

class ModelProvider(Protocol):        # gemini (v1); others via eval later
    async def generate(self, role: AIRole, prompt: Prompt, media: list[MediaRef],
                       schema: type[BaseModel], tools: list[Tool] | None = None,
                       cache_key: str | None = None) -> AIResult: ...
    # AIResult carries parsed output, tokens in/out, cost, model id, latency

class Storage(Protocol):              # r2
    def presign_put(...)/presign_get(...); async def put/get/delete(...)

class Renderer(Protocol):             # ffmpeg
    async def render_segment(spec: SegmentSpec) -> StorageKey: ...
    async def assemble(edl: EDL, variant: ExportVariant, quality: Quality) -> StorageKey: ...
```

**What each interface promises** (confirmed in M0; the code arrives with its first adapter):
- **MediaSource:** `fetch` hides session polling, expiring URLs and retries. Drive and Photos copy bytes. The device adapter only verifies an upload the browser already finished. `SourceRef` may carry a short-lived Google token, so it must never be written to `jobs.payload`. How the token reaches the worker is decided at the start of M5.
- **ModelProvider:** the cap check, kill switch and `cost_ledger` write happen behind this interface, so no caller can skip them. Adapters: Gemini, Mock, Replay.
- **Storage:** used by workers, and needs a delete-by-project operation for retention. Browser uploads are presigned by the web app, which has its own small signer.
- **Renderer:** the segment cache lookup sits behind `render_segment`.
