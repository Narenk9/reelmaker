-- The user changes single shots of a finished reel (ADR-0036).

-- Where cuts may be in a reel, in seconds in its song. Null if the song was replaced since.
create function public.reel_hits(version uuid) returns jsonb
language sql stable security definer set search_path = '' as $$
  select (select coalesce(jsonb_agg(h -> 'time_s' order by n), '[]')
      from jsonb_array_elements(m.energy) with ordinality as hits (h, n)
      where (h ->> 'time_s')::numeric between (v.edl #>> '{music,start_s}')::numeric
        and (v.edl #>> '{music,end_s}')::numeric)
    from public.edit_versions v
    join public.audio_sources a on a.project_id = v.project_id
      and a.audio_key = v.edl #>> '{music,audio_key}' and a.status = 'analyzed'
    join public.music_analyses m on m.sha256 = a.sha256
    where v.id = version and public.is_project_owner(v.project_id)
$$;
revoke execute on function public.reel_hits(uuid) from public, anon;
grant execute on function public.reel_hits(uuid) to authenticated;

-- `version` is the one the user looked at. Each asked-for set of changes is one job, which
-- makes a new version from it.
create function public.edit_reel(project uuid, version uuid, ops jsonb) returns void
language plpgsql security definer set search_path = '' as $$
declare
  song jsonb;
  files jsonb;
  reel text;
  queued uuid;
begin
  if not public.is_project_owner(project) then raise exception 'not_found'; end if;
  perform 1 from public.projects p where p.id = project for update;
  if not exists (select 1 from public.projects p
      where p.id = project and p.current_version_id = version and p.status <> 'exporting') then
    raise exception 'reel_changed';
  end if;
  -- The worker checks each change.
  if jsonb_typeof(ops) <> 'array' or jsonb_array_length(ops) not between 1 and 500 then
    raise exception 'bad_edit';
  end if;
  select jsonb_build_object('audio_key', a.audio_key, 'sha256', a.sha256) into song
    from public.audio_sources a join public.edit_versions v on v.id = version
    where a.project_id = project and a.status = 'analyzed'
      and a.audio_key = v.edl #>> '{music,audio_key}';
  if song is null then raise exception 'song_changed'; end if;
  -- As in make_reel(): what isn't in here counts as new for the next whole reel.
  select coalesce(jsonb_agg(m.id order by m.id), '[]') into files
    from public.media_items m join public.projects p on p.id = m.project_id
    where m.project_id = project and m.status = 'ingested' and not m.left_out
      and p.reel_files @> to_jsonb(m.id);
  reel := md5(version::text || ops::text);

  insert into public.jobs as j (project_id, type, payload, max_attempts, idempotency_key)
    values (project, 'reel',
      jsonb_build_object('project_id', project, 'reel', reel, 'song', song, 'files', files,
        'version', version, 'ops', ops), 5,
      concat_ws(':', project, 'reel', reel))
    on conflict (idempotency_key) do update set status = 'queued', attempts = 0,
      run_after = now(), error = null, finished_at = null
      where j.status in ('succeeded', 'dead')
    returning j.id into queued;
  update public.projects p set status = 'exporting', error = null, wanted_reel = reel,
      last_activity_at = now()
    where p.id = project and (queued is not null or p.wanted_reel is distinct from reel);
end $$;
revoke execute on function public.edit_reel(uuid, uuid, jsonb) from public, anon;
grant execute on function public.edit_reel(uuid, uuid, jsonb) to authenticated;
