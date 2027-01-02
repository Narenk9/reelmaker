-- The user can leave files out of the reel, and take them back.

alter table public.media_items add column left_out boolean not null default false;

-- Which files the current version could choose from. The worker writes it with the version.
alter table public.projects add column reel_files jsonb;
update public.projects p set reel_files = j.payload -> 'files'
  from public.jobs j
  where p.status = 'done' and j.idempotency_key = concat_ws(':', p.id, 'reel', p.wanted_reel);

create function public.leave_out(media uuid, out_of_reel boolean) returns void
language plpgsql security definer set search_path = '' as $$
begin
  update public.media_items m set left_out = out_of_reel
    where m.id = media and public.is_project_owner(m.project_id);
  if not found then raise exception 'not_found'; end if;
end $$;
revoke execute on function public.leave_out(uuid, boolean) from public, anon;
grant execute on function public.leave_out(uuid, boolean) to authenticated;

-- As before, but without the files that are left out, and with `keep`.
create or replace function public.make_reel(project uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare
  song jsonb;
  files jsonb;
  reel text;
  queued uuid;
  keep jsonb;
begin
  if not public.is_project_owner(project) then raise exception 'not_found'; end if;
  perform 1 from public.projects p where p.id = project for update;
  if exists (select 1 from public.projects p
      where p.id = project and p.import ->> 'state' = 'running') then
    raise exception 'still_importing';
  end if;
  if exists (select 1 from public.media_items m
      where m.project_id = project and m.status = 'uploaded') then
    raise exception 'still_preparing';
  end if;
  select jsonb_build_object('audio_key', a.audio_key, 'sha256', a.sha256,
      'start_s', a.window_start_s, 'end_s', a.window_end_s, 'cuts', a.user_cuts) into song
    from public.audio_sources a where a.project_id = project and a.status = 'analyzed';
  if song is null then raise exception 'no_song'; end if;
  select jsonb_agg(m.id order by m.id) into files
    from public.media_items m where m.project_id = project and m.status = 'ingested' and not m.left_out;
  if files is null then raise exception 'no_media'; end if;
  reel := md5(song::text || files::text);

  -- What the last reel shows, and what is new since. Without this, leaving out one picture
  -- would change many others. Asking for an earlier choice again finds its old job, and so
  -- makes exactly the same reel.
  select jsonb_agg(f) into keep
    from public.projects p
    join public.edit_versions v on v.id = p.current_version_id
    cross join jsonb_array_elements(files) f
    where p.id = project
      and (not p.reel_files @> f
        or jsonb_path_query_array(v.edl, '$.slots[*].media_id') @> f);

  insert into public.jobs as j (project_id, type, payload, max_attempts, idempotency_key)
    values (project, 'reel',
      jsonb_build_object('project_id', project, 'reel', reel, 'song', song, 'files', files,
        'keep', coalesce(keep, '[]')), 5,
      concat_ws(':', project, 'reel', reel))
    on conflict (idempotency_key) do update set status = 'queued', attempts = 0,
      run_after = now(), error = null, finished_at = null
      where j.status in ('succeeded', 'dead')
    returning j.id into queued;
  update public.projects p set status = 'exporting', error = null, wanted_reel = reel,
      last_activity_at = now()
    where p.id = project and (queued is not null or p.wanted_reel is distinct from reel);
end $$;
