# ERD: Supabase Postgres schema

Schema `public`, row-level security (RLS) **enabled on every table**. Workers use the service role. Vectors use `pgvector`. Media bytes live in R2; the DB stores keys and metadata only.

```mermaid
erDiagram
  PROFILES ||--o{ PROJECTS : owns
  ALLOWLIST ||--o| PROFILES : admits
  PROJECTS ||--o{ MEDIA_ITEMS : has
  PROJECTS ||--o{ SEGMENT_CACHE : caches
  MEDIA_ITEMS ||--o| MEDIA_ANALYSES : analyzed
  MEDIA_ITEMS ||--o{ EMBEDDINGS : has
  MEDIA_ITEMS ||--o{ FACES : has
  PROJECTS ||--o{ PEOPLE : has
  PEOPLE ||--o{ FACES : groups
  PROJECTS ||--|| AUDIO_SOURCES : uses
  LIBRARY_TRACKS ||--o{ AUDIO_SOURCES : "chosen as"
  AUDIO_SOURCES }o--|| MUSIC_ANALYSES : "analyzed (by sha256)"
  PROJECTS ||--o{ DIRECTOR_NOTES : has
  PROJECTS ||--o{ STORY_PLANS : has
  PROJECTS ||--o{ EDIT_VERSIONS : has
  EDIT_VERSIONS ||--o| EDIT_VERSIONS : parent
  EDIT_VERSIONS }o--|| STORY_PLANS : uses
  EDIT_VERSIONS ||--o{ RENDERS : rendered
  RENDERS ||--o{ SHARE_LINKS : shared
  PROJECTS ||--o{ CHAT_MESSAGES : has
  PROJECTS ||--o{ JOBS : runs
  JOBS ||--o{ COST_LEDGER : charges
  PROJECTS ||--o{ PROJECT_EVENTS : emits
  PROJECTS ||--o{ FEEDBACK : rated

  PROFILES { uuid id PK "= auth.users.id"
    text email
    text display_name
    timestamptz consented_at "asked once"
    text role "owner|member"
    int quota_reels_month
    int quota_refinements_per_reel
    timestamptz created_at }
  ALLOWLIST { text email PK
    uuid invited_by FK
    text status "invited|active|revoked"
    timestamptz created_at }
  PROJECTS { uuid id PK
    uuid owner_id FK
    text title
    text status "draft|ingesting|analyzing|notes_ready|cut_ready|exporting|done|failed|deleted"
    text error "why the last reel failed"
    text wanted_reel "only its job may change the status"
    jsonb made_from "what the last whole reel was made from: song, files, parts"
    text music_mode "library|upload|platform_sync"
    jsonb brief
    uuid current_version_id FK
    timestamptz last_activity_at
    timestamptz media_expires_at "last_activity + 7d"
    timestamptz reels_expire_at "export + 90d"
    bool consent_others "checkbox"
    timestamptz created_at }
  MEDIA_ITEMS { uuid id PK
    uuid project_id FK
    text source "device|drive|photos"
    text source_ref "drive file id / photos media id"
    text kind "photo|video"
    text filename
    text mime
    bigint bytes
    text sha256
    int width
    int height
    numeric duration_s
    numeric fps
    bool hdr
    timestamptz captured_at
    text place_name
    text original_key
    text proxy_key
    text thumb_key
    text status "pending|uploaded|ingested|analyzed|failed|skipped"
    text error }
  MEDIA_ANALYSES { uuid project_id PK,FK
    text sha256 PK "with project_id, matches media_items"
    jsonb local "blur, shake, exposure, scenes"
    jsonb ai "people, place, activity, emotion, moments[]"
    text model
    text prompt_version
    numeric cost_inr }
  EMBEDDINGS { uuid id PK
    uuid media_id FK
    numeric t_s "null for photos"
    vector embedding "SigLIP2" }
  FACES { uuid id PK
    uuid media_id FK
    numeric t_s
    jsonb bbox
    vector embedding "SFace 128d"
    uuid person_id FK }
  PEOPLE { uuid id PK
    uuid project_id FK
    text label "Person A"
    text name "user-given"
    bool featured
    numeric weight
    uuid cover_face_id }
  LIBRARY_TRACKS { uuid id PK
    text title
    text artist
    text source_url
    text license "pixabay|yt-standard|cc-by|..."
    text credit_text
    text license_snapshot_key
    text audio_key
    text sha256
    text mood_tags
    bool active }
  AUDIO_SOURCES { uuid project_id PK,FK
    text kind "library|upload|platform_sync"
    uuid library_track_id FK
    text audio_key
    text sha256
    timestamptz rights_ack_at
    text platform_song_title
    text status "uploaded|analyzed|failed|skipped"
    text error
    numeric window_start_s
    numeric window_end_s
    text preview_key
    jsonb user_cuts "null: automatic" }
  MUSIC_ANALYSES { text sha256 PK
    numeric bpm
    jsonb beats
    jsonb downbeats
    jsonb sections
    jsonb energy "the hits"
    jsonb candidate_windows
    numeric length_s
    jsonb starts
    jsonb waveform
    text analyzer_versions }
  DIRECTOR_NOTES { uuid id PK
    uuid project_id FK
    int version
    jsonb content
    timestamptz confirmed_at }
  STORY_PLANS { uuid id PK
    uuid project_id FK
    int version
    jsonb content "StoryPlan schema"
    text model
    text prompt_version }
  EDIT_VERSIONS { uuid id PK
    uuid project_id FK
    int version_no
    uuid parent_id FK
    uuid story_plan_id FK
    jsonb ops "EditOp[] applied from parent"
    text request_text
    jsonb pins
    jsonb edl "EDL schema"
    text solver_version
    int seed
    text created_by "user|system"
    timestamptz created_at }
  RENDERS { uuid id PK
    uuid edit_version_id FK
    text kind "preview|final"
    text variant "with_audio|no_audio"
    text status
    text video_key
    text cover_key
    numeric duration_s
    bigint bytes
    timestamptz created_at }
  SHARE_LINKS { uuid id PK
    uuid render_id FK
    text token_hash
    timestamptz expires_at
    bool revoked }
  CHAT_MESSAGES { uuid id PK
    uuid project_id FK
    text role "user|assistant"
    text text
    text selected_slot
    uuid result_version_id FK
    jsonb ops
    timestamptz created_at }
  JOBS { uuid id PK
    uuid project_id FK
    text type
    jsonb payload
    text status "queued|running|succeeded|failed|dead"
    int attempts
    int max_attempts
    timestamptz run_after
    text locked_by
    timestamptz locked_at
    text idempotency_key "unique"
    text error
    timestamptz started_at
    timestamptz finished_at }
  COST_LEDGER { uuid id PK
    uuid project_id FK
    uuid user_id FK
    uuid job_id FK
    text provider
    text model
    int tokens_in
    int tokens_out
    numeric amount_usd
    numeric amount_inr
    timestamptz created_at }
  PROJECT_EVENTS { bigint id PK
    uuid project_id FK
    text type
    jsonb data
    timestamptz created_at }
  FEEDBACK { uuid id PK
    uuid project_id FK
    uuid edit_version_id FK
    int rating "+1|-1"
    text comment }
```

Additional tables: `song_uploads(audio_key PK, project_id, title, filename, bytes, rights_ack_at)` (songs whose file has not arrived yet; readable by the project owner), `segment_cache(project_id + hash PK, video_key, quality, created_at, last_used_at)`, `audit_log(id, actor_id, action, target, meta, created_at)`, `app_settings(key PK, value jsonb)` (monthly cap, kill switch, feature flags), `dead_letters` (view over `jobs` where status='dead').

## RLS policies (summary)
- **Deny by default.** Clients start with no privileges. A slice that needs a client write adds the grant, the policy and an isolation test together.
- `profiles`: users read their own row and may update only `display_name`. `role` and quotas are never client-writable. The owner role reads all.
- Project-scoped tables (`projects`, `media_items`, `media_analyses`, `embeddings`, `faces`, `people`, `audio_sources`, `director_notes`, `story_plans`, `edit_versions`, `renders`, `chat_messages`, `project_events`, `feedback`): **read** only if `projects.owner_id = auth.uid()` (via a join or a security-definer helper `is_project_owner(project_id)`).
- `library_tracks`: readable by any authenticated, allow-listed user. Writes by owner only.
- `jobs`, `cost_ledger`, `audit_log`, `segment_cache`, `app_settings`: no client access (service role only). The owner reads them through admin views.
- `music_analyses`: service role only. The owner of a project with that song sees its length, waveform and possible starts through `song_section()`, and the hits in the chosen part through `song_hits()`. Shared across projects by checksum: it contains no personal data, only timing derived from the audio.
- `share_links`: created by the project owner. Resolved server-side by token hash (no RLS exposure).

## Invariants
- `renders` has one row per version, kind and variant.
- `edit_versions` rows are immutable (a trigger rejects updates) and written only by workers. `story_plan_id` is null for M1's cut, which has no story plan. Undo sets `projects.current_version_id` to an earlier version.
- Every EDL references only media items of the same project (checked by the solver).
- `faces`, `people` and cached media analyses never cross projects.
- `cost_ledger` rows outlive their project, so the monthly cap stays accurate.
- Retention: deleting a project's media also deletes `embeddings`, `faces`, `media_analyses`, the proxies and the segment cache for that project.
- `music_analyses` for **uploaded** audio are deleted with the project unless the checksum matches a library track.
