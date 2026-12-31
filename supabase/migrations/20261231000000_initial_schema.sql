-- Initial schema from docs/ERD.md.
-- Access is deny-by-default: clients get SELECT on their own project's rows
-- and nothing else. Each roadmap slice adds the writes it needs, with tests.

create extension if not exists vector with schema extensions;

-- People and access ---------------------------------------------------------

create table public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  email text not null unique,
  display_name text,
  role text not null default 'member' check (role in ('owner', 'member')),
  quota_reels_month int not null default 3 check (quota_reels_month >= 0),
  quota_refinements_per_reel int not null default 5 check (quota_refinements_per_reel >= 0),
  created_at timestamptz not null default now()
);

create table public.allowlist (
  email text primary key check (email = lower(email)),
  invited_by uuid references public.profiles (id) on delete set null,
  status text not null default 'invited' check (status in ('invited', 'active', 'revoked')),
  created_at timestamptz not null default now()
);

-- Projects and media --------------------------------------------------------

create table public.projects (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references public.profiles (id) on delete cascade,
  title text not null,
  status text not null default 'draft' check (status in (
    'draft', 'ingesting', 'analyzing', 'notes_ready', 'cut_ready',
    'exporting', 'done', 'failed', 'deleted')),
  music_mode text not null default 'library'
    check (music_mode in ('library', 'upload', 'platform_sync')),
  brief jsonb not null default '{}',
  current_version_id uuid,
  last_activity_at timestamptz not null default now(),
  media_expires_at timestamptz,
  reels_expire_at timestamptz,
  consent_others boolean not null default false,
  created_at timestamptz not null default now()
);
create index on public.projects (owner_id);
create index on public.projects (media_expires_at);

create table public.media_items (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects (id) on delete cascade,
  source text not null check (source in ('device', 'drive', 'photos')),
  source_ref text,
  kind text not null check (kind in ('photo', 'video')),
  filename text not null,
  mime text,
  bytes bigint,
  sha256 text,
  width int,
  height int,
  duration_s numeric,
  fps numeric,
  hdr boolean,
  captured_at timestamptz,
  place_name text,
  original_key text,
  proxy_key text,
  thumb_key text,
  status text not null default 'pending'
    check (status in ('pending', 'ingested', 'analyzed', 'failed', 'skipped')),
  error text,
  unique (project_id, sha256)
);

-- Cached by checksum within a project, never across projects.
create table public.media_analyses (
  project_id uuid not null references public.projects (id) on delete cascade,
  sha256 text not null,
  local jsonb,
  ai jsonb,
  model text,
  prompt_version text,
  cost_inr numeric,
  primary key (project_id, sha256),
  foreign key (project_id, sha256)
    references public.media_items (project_id, sha256) on delete cascade
);

-- The dimension is fixed (and an index added) once the SigLIP2 variant is chosen.
create table public.embeddings (
  id uuid primary key default gen_random_uuid(),
  media_id uuid not null references public.media_items (id) on delete cascade,
  t_s numeric,
  embedding extensions.vector not null
);
create index on public.embeddings (media_id);

create table public.people (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects (id) on delete cascade,
  label text not null,
  name text,
  featured boolean not null default false,
  weight numeric,
  cover_face_id uuid
);
create index on public.people (project_id);

create table public.faces (
  id uuid primary key default gen_random_uuid(),
  media_id uuid not null references public.media_items (id) on delete cascade,
  t_s numeric,
  bbox jsonb not null,
  embedding extensions.vector(128) not null,
  person_id uuid references public.people (id) on delete set null
);
create index on public.faces (media_id);
create index on public.faces (person_id);
alter table public.people add foreign key (cover_face_id)
  references public.faces (id) on delete set null;

-- Music ---------------------------------------------------------------------

create table public.library_tracks (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  artist text not null,
  source_url text not null,
  license text not null,
  credit_text text,
  license_snapshot_key text not null,
  audio_key text not null,
  sha256 text not null unique,
  mood_tags text[] not null default '{}',
  active boolean not null default true
);

create table public.audio_sources (
  project_id uuid primary key references public.projects (id) on delete cascade,
  kind text not null check (kind in ('library', 'upload', 'platform_sync')),
  library_track_id uuid references public.library_tracks (id),
  audio_key text,
  sha256 text,
  rights_ack_at timestamptz,
  platform_song_title text,
  window_start_s numeric,
  window_end_s numeric,
  check ((kind = 'library') = (library_track_id is not null))
);

create table public.music_analyses (
  sha256 text primary key,
  bpm numeric,
  beats jsonb,
  downbeats jsonb,
  sections jsonb,
  energy jsonb,
  candidate_windows jsonb,
  analyzer_versions text
);

-- Direction and versions ----------------------------------------------------

create table public.director_notes (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects (id) on delete cascade,
  version int not null,
  content jsonb not null,
  confirmed_at timestamptz,
  unique (project_id, version)
);

create table public.story_plans (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects (id) on delete cascade,
  version int not null,
  content jsonb not null,
  model text,
  prompt_version text,
  unique (project_id, version)
);

create table public.edit_versions (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects (id) on delete cascade,
  version_no int not null,
  parent_id uuid,
  story_plan_id uuid references public.story_plans (id),
  ops jsonb not null default '[]',
  request_text text,
  pins jsonb not null default '[]',
  edl jsonb not null,
  solver_version text not null,
  seed int not null,
  created_by text not null check (created_by in ('user', 'system')),
  created_at timestamptz not null default now(),
  unique (project_id, version_no),
  unique (project_id, id),
  foreign key (project_id, parent_id) references public.edit_versions (project_id, id)
);
alter table public.projects add foreign key (id, current_version_id)
  references public.edit_versions (project_id, id) deferrable initially deferred;

create function public.reject_edit_version_update() returns trigger
language plpgsql set search_path = '' as $$
begin
  raise exception 'edit_versions rows are immutable';
end $$;
create trigger edit_versions_immutable before update on public.edit_versions
  for each row execute function public.reject_edit_version_update();

create table public.renders (
  id uuid primary key default gen_random_uuid(),
  edit_version_id uuid not null references public.edit_versions (id) on delete cascade,
  kind text not null check (kind in ('preview', 'final')),
  variant text not null check (variant in ('with_audio', 'no_audio')),
  status text not null,
  video_key text,
  cover_key text,
  duration_s numeric,
  bytes bigint,
  created_at timestamptz not null default now()
);
create index on public.renders (edit_version_id);

create table public.share_links (
  id uuid primary key default gen_random_uuid(),
  render_id uuid not null references public.renders (id) on delete cascade,
  token_hash text not null unique,
  expires_at timestamptz not null,
  revoked boolean not null default false
);

create table public.chat_messages (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects (id) on delete cascade,
  role text not null check (role in ('user', 'assistant')),
  text text not null,
  selected_slot text,
  result_version_id uuid references public.edit_versions (id) on delete set null,
  ops jsonb,
  created_at timestamptz not null default now()
);
create index on public.chat_messages (project_id, created_at);

create table public.segment_cache (
  project_id uuid not null references public.projects (id) on delete cascade,
  hash text not null,
  video_key text not null,
  quality text not null,
  created_at timestamptz not null default now(),
  last_used_at timestamptz not null default now(),
  primary key (project_id, hash)
);

-- Operations ----------------------------------------------------------------

create table public.jobs (
  id uuid primary key default gen_random_uuid(),
  project_id uuid references public.projects (id) on delete cascade,
  type text not null,
  payload jsonb not null default '{}',
  status text not null default 'queued'
    check (status in ('queued', 'running', 'succeeded', 'failed', 'dead')),
  attempts int not null default 0,
  max_attempts int not null,
  run_after timestamptz not null default now(),
  locked_by text,
  locked_at timestamptz,
  idempotency_key text not null unique,
  error text,
  started_at timestamptz,
  finished_at timestamptz
);
create index on public.jobs (run_after) where status = 'queued';

-- Spend survives project and account deletion so the monthly cap stays right.
create table public.cost_ledger (
  id uuid primary key default gen_random_uuid(),
  project_id uuid references public.projects (id) on delete set null,
  user_id uuid references public.profiles (id) on delete set null,
  job_id uuid references public.jobs (id) on delete set null,
  provider text not null,
  model text not null,
  tokens_in int not null default 0,
  tokens_out int not null default 0,
  amount_usd numeric not null,
  amount_inr numeric not null,
  created_at timestamptz not null default now()
);
create index on public.cost_ledger (created_at);

create table public.project_events (
  id bigint generated always as identity primary key,
  project_id uuid not null references public.projects (id) on delete cascade,
  type text not null,
  data jsonb not null default '{}',
  created_at timestamptz not null default now()
);
create index on public.project_events (project_id, id);

create table public.feedback (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects (id) on delete cascade,
  edit_version_id uuid references public.edit_versions (id) on delete cascade,
  rating int not null check (rating in (1, -1)),
  comment text
);
create index on public.feedback (project_id);

create table public.audit_log (
  id bigint generated always as identity primary key,
  actor_id uuid,
  action text not null,
  target text,
  meta jsonb not null default '{}',
  created_at timestamptz not null default now()
);

create table public.app_settings (
  key text primary key,
  value jsonb not null
);

create view public.dead_letters with (security_invoker = true) as
  select * from public.jobs where status = 'dead';

-- Row-level security --------------------------------------------------------

create function public.is_project_owner(project uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (
    select 1 from public.projects p
    where p.id = project and p.owner_id = (select auth.uid()))
$$;

create function public.is_admin() returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (
    select 1 from public.profiles p
    where p.id = (select auth.uid()) and p.role = 'owner')
$$;

create function public.is_allowlisted() returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (
    select 1 from public.profiles p
    join public.allowlist a on a.email = lower(p.email)
    where p.id = (select auth.uid()) and a.status = 'active')
$$;

do $$
declare t text;
begin
  for t in select tablename from pg_tables where schemaname = 'public' loop
    execute format('alter table public.%I enable row level security', t);
  end loop;

  foreach t in array array[
    'media_items', 'media_analyses', 'people', 'audio_sources', 'director_notes',
    'story_plans', 'edit_versions', 'chat_messages', 'project_events', 'feedback'] loop
    execute format(
      'create policy project_owner_reads on public.%I for select to authenticated
       using (public.is_project_owner(project_id))', t);
  end loop;
end $$;

create policy owner_reads on public.projects for select to authenticated
  using (owner_id = (select auth.uid()));
create policy project_owner_reads on public.embeddings for select to authenticated
  using (exists (select 1 from public.media_items m
    where m.id = media_id and public.is_project_owner(m.project_id)));
create policy project_owner_reads on public.faces for select to authenticated
  using (exists (select 1 from public.media_items m
    where m.id = media_id and public.is_project_owner(m.project_id)));
create policy project_owner_reads on public.renders for select to authenticated
  using (exists (select 1 from public.edit_versions v
    where v.id = edit_version_id and public.is_project_owner(v.project_id)));
create policy self_or_admin_reads on public.profiles for select to authenticated
  using (id = (select auth.uid()) or public.is_admin());
create policy self_updates on public.profiles for update to authenticated
  using (id = (select auth.uid())) with check (id = (select auth.uid()));
create policy allowlisted_reads on public.library_tracks for select to authenticated
  using (active and public.is_allowlisted());

-- Grants: start from nothing, then add exactly what clients may do.
revoke all on all tables in schema public from anon, authenticated;
revoke execute on all functions in schema public from public, anon;
grant execute on function public.is_project_owner(uuid), public.is_admin(),
  public.is_allowlisted() to authenticated;
grant select on public.profiles, public.projects, public.media_items,
  public.media_analyses, public.embeddings, public.faces, public.people,
  public.audio_sources, public.director_notes, public.story_plans,
  public.edit_versions, public.renders, public.chat_messages,
  public.project_events, public.feedback, public.library_tracks to authenticated;
-- Only the display name: role and quotas must never be self-editable.
grant update (display_name) on public.profiles to authenticated;
grant all on all tables in schema public to service_role;
grant usage on all sequences in schema public to service_role;
grant execute on all functions in schema public to service_role;
