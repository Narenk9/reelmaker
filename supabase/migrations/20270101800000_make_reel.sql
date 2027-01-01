-- "Make my reel": one job cuts the reel and makes both videos.

alter table public.projects
  add column error text,       -- Why the last reel could not be made
  add column wanted_reel text; -- The last one asked for. Only its job may change the status.
alter table public.renders add unique (edit_version_id, kind, variant);

-- The job is named after what goes into the reel, and carries it along. So asking twice gives one
-- job, asking after a change gives another, and an earlier choice brings its reel back.
create function public.make_reel(project uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare
  song jsonb;
  files jsonb;
  reel text;
  queued uuid;
begin
  if not public.is_project_owner(project) then raise exception 'not_found'; end if;
  perform 1 from public.projects p where p.id = project for update;
  if exists (select 1 from public.media_items m
      where m.project_id = project and m.status = 'uploaded') then
    raise exception 'still_preparing';
  end if;
  select jsonb_build_object('audio_key', a.audio_key, 'sha256', a.sha256,
      'start_s', a.window_start_s, 'end_s', a.window_end_s, 'cuts', a.user_cuts) into song
    from public.audio_sources a where a.project_id = project and a.status = 'analyzed';
  if song is null then raise exception 'no_song'; end if;
  select jsonb_agg(m.id order by m.id) into files
    from public.media_items m where m.project_id = project and m.status = 'ingested';
  if files is null then raise exception 'no_media'; end if;
  reel := md5(song::text || files::text);

  insert into public.jobs as j (project_id, type, payload, max_attempts, idempotency_key)
    values (project, 'reel',
      jsonb_build_object('project_id', project, 'reel', reel, 'song', song, 'files', files), 5,
      concat_ws(':', project, 'reel', reel))
    on conflict (idempotency_key) do update set status = 'queued', attempts = 0,
      run_after = now(), error = null, finished_at = null
      where j.status in ('succeeded', 'dead')
    returning j.id into queued;
  update public.projects p set status = 'exporting', error = null, wanted_reel = reel,
      last_activity_at = now()
    where p.id = project and (queued is not null or p.wanted_reel is distinct from reel);
end $$;
revoke execute on function public.make_reel(uuid) from public, anon;
grant execute on function public.make_reel(uuid) to authenticated;

create function public.end_reel_job() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if new.status = 'dead' then
    update public.projects p set status = 'failed', error = 'gave_up'
      where p.id = new.project_id and p.wanted_reel = new.payload ->> 'reel'
        and p.status = 'exporting';
  elsif exists (select 1 from public.projects p where p.id = new.project_id
      and p.wanted_reel = new.payload ->> 'reel' and p.status = 'exporting') then
    -- It was given up for another reel, and then asked for again just as it ended.
    new.status := 'queued';
    new.attempts := 0;
    new.run_after := now();
    new.finished_at := null;
  end if;
  return new;
end $$;
revoke execute on function public.end_reel_job() from public, anon, authenticated;
create trigger end_reel_job before update of status on public.jobs
  for each row when (new.type = 'reel' and new.status in ('dead', 'succeeded'))
  execute function public.end_reel_job();
