-- The user's own song: one per project, uploaded for timing (ADR-0030).

alter table public.audio_sources
  add column status text not null default 'uploaded'
    check (status in ('uploaded', 'analyzed', 'failed', 'skipped')),
  add column error text;
create unique index on public.audio_sources (audio_key);

-- Songs on their way. The project keeps its current song until a new one has arrived.
create table public.song_uploads (
  audio_key text primary key,
  project_id uuid not null references public.projects on delete cascade,
  title text not null,
  filename text not null,
  bytes bigint not null,
  rights_ack_at timestamptz not null default now()
);
create index on public.song_uploads (project_id);
alter table public.song_uploads enable row level security;
create policy project_owner_reads on public.song_uploads for select to authenticated
  using (public.is_project_owner(project_id));
revoke all on public.song_uploads from anon, authenticated;
grant select on public.song_uploads to authenticated;
grant all on public.song_uploads to service_role;

-- Returns the storage key to upload to.
create function public.start_song(
  project uuid, title text, rights boolean, filename text, bytes bigint) returns text
language plpgsql security definer set search_path = '' as $$
declare
  clean_title text := btrim(title);
  song_key text;
begin
  if not public.is_project_owner(project) then raise exception 'not_found'; end if;
  if rights is not true then raise exception 'rights_required'; end if;
  if coalesce(length(clean_title), 0) not between 1 and 100 then raise exception 'bad_title'; end if;
  if coalesce(bytes, 0) < 1 then raise exception 'empty'; end if;
  if bytes > 50 * 1024 * 1024 then raise exception 'too_big'; end if;

  -- Trying the same unfinished file again continues it.
  update public.song_uploads u set title = clean_title
    where u.project_id = project and u.filename = start_song.filename and u.bytes = start_song.bytes
    returning u.audio_key into song_key;
  if song_key is not null then return song_key; end if;

  insert into public.audit_log (actor_id, action, target, meta)
    values (auth.uid(), 'song.rights_confirmed', project::text, '{"text": "2027-01-01"}');
  insert into public.song_uploads (audio_key, project_id, title, filename, bytes)
    values (format('projects/%s/audio/%s', project, gen_random_uuid()), project, clean_title,
      start_song.filename, start_song.bytes)
    returning audio_key into song_key;
  return song_key;
end $$;

-- Makes an uploaded song the project's song, and queues its analysis. Safe to repeat.
create function public.finish_song(project uuid, key text) returns void
language plpgsql security definer set search_path = '' as $$
declare
  song public.song_uploads;
begin
  if not public.is_project_owner(project) then raise exception 'not_found'; end if;
  delete from public.song_uploads u where u.project_id = project and u.audio_key = key
    returning * into song;
  if song.audio_key is null then
    if exists (select 1 from public.audio_sources a
        where a.project_id = project and a.audio_key = key) then return; end if;
    raise exception 'not_found';
  end if;

  insert into public.audio_sources as a
      (project_id, kind, platform_song_title, rights_ack_at, audio_key)
    values (project, 'platform_sync', song.title, song.rights_ack_at, key)
    on conflict (project_id) do update set kind = excluded.kind, library_track_id = null,
      platform_song_title = excluded.platform_song_title, rights_ack_at = excluded.rights_ack_at,
      audio_key = excluded.audio_key, sha256 = null, window_start_s = null, window_end_s = null,
      status = 'uploaded', error = null;
  perform public.enqueue(project, 'music', key);
  update public.projects set last_activity_at = now() where id = project;
end $$;

revoke execute on function public.start_song(uuid, text, boolean, text, bigint),
  public.finish_song(uuid, text) from public, anon;
grant execute on function public.start_song(uuid, text, boolean, text, bigint),
  public.finish_song(uuid, text) to authenticated;

-- As before, plus the 'music' job.
create or replace function public.enqueue(project uuid, job_type text, key text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare
  job_key text := concat_ws(':', project, job_type, key);
  job_payload jsonb;
  job uuid;
begin
  if not public.is_project_owner(project) then raise exception 'not_found'; end if;

  if not exists (select 1 from public.jobs j where j.idempotency_key = job_key) then
    if job_type = 'ingest' then
      select jsonb_build_object('media_id', m.id) into job_payload from public.media_items m
        where m.project_id = project and m.id::text = key and m.status = 'uploaded';
    elsif job_type = 'music' then
      select jsonb_build_object('audio_key', a.audio_key) into job_payload
        from public.audio_sources a
        where a.project_id = project and a.audio_key = key and a.status = 'uploaded';
    end if;
    if job_payload is null then raise exception 'not_found'; end if;

    insert into public.jobs (project_id, type, payload, max_attempts, idempotency_key)
      values (project, job_type, job_payload, 5, job_key)
      on conflict (idempotency_key) do nothing;
  end if;

  update public.jobs j set status = 'queued', attempts = 0, run_after = now(), error = null,
      finished_at = null
    where j.idempotency_key = job_key and j.status = 'dead';
  select j.id into job from public.jobs j where j.idempotency_key = job_key;
  return job;
end $$;

create function public.fail_song_of_dead_job() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  update public.audio_sources a set status = 'failed', error = 'gave_up'
    where a.audio_key = new.payload ->> 'audio_key' and a.status = 'uploaded';
  return null;
end $$;
revoke execute on function public.fail_song_of_dead_job() from public, anon, authenticated;
create trigger fail_song_of_dead_job after update of status on public.jobs
  for each row when (new.status = 'dead' and new.type = 'music')
  execute function public.fail_song_of_dead_job();
