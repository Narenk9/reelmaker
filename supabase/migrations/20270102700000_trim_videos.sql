-- The user can choose which part of a video the reel may use. Seconds, or null for all of it.
alter table public.media_items
  add column trim_from double precision,
  add column trim_to double precision,
  add constraint trim_is_a_part check (
    (trim_from is null) = (trim_to is null) and trim_from >= 0 and trim_from < trim_to);

-- At least a second, so that the part fits most places in a reel.
create function public.trim_video(media uuid, from_s double precision, to_s double precision)
returns void language plpgsql security definer set search_path = '' as $$
declare
  video public.media_items;
begin
  select * into video from public.media_items m
    where m.id = media and m.status = 'ingested' and m.kind = 'video'
      and public.is_project_owner(m.project_id);
  if not found then raise exception 'not_found'; end if;
  if from_s is not null or to_s is not null then
    if to_s > video.duration_s then to_s := video.duration_s; end if;
    if (from_s >= 0 and from_s < to_s and to_s - from_s >= 0.99) is not true then
      raise exception 'bad_part';
    end if;
  end if;
  update public.media_items m set trim_from = from_s, trim_to = to_s where m.id = media;
end $$;
revoke execute on function public.trim_video(uuid, double precision, double precision)
  from public, anon;
grant execute on function public.trim_video(uuid, double precision, double precision)
  to authenticated;

-- As before, but with the parts that the user chose. Those videos are in the reel for certain,
-- unless there are more of them than places.
create or replace function public.make_reel(project uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare
  song jsonb;
  files jsonb;
  reel text;
  queued uuid;
  keep jsonb;
  parts jsonb;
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
  select jsonb_agg(m.id order by o.place) into files
    from public.media_items m join public.file_order(project) o on o.id = m.id
    where m.status = 'ingested' and not m.left_out;
  if files is null then raise exception 'no_media'; end if;
  select jsonb_object_agg(m.id, jsonb_build_array(m.trim_from, m.trim_to)) into parts
    from public.media_items m
    where m.project_id = project and files @> to_jsonb(m.id) and m.trim_from is not null;
  reel := md5(concat(song, files, parts));

  -- Videos that the user trimmed, what the last reel shows, and what is new since. Without this, leaving out one picture
  -- would change many others. Asking for an earlier choice again finds its old job, and so
  -- makes exactly the same reel.
  select jsonb_agg(f) into keep
    from public.projects p
    left join public.edit_versions v on v.id = p.current_version_id
    cross join jsonb_array_elements(files) f
    where p.id = project
      and (parts ? (f #>> '{}') or v.id is not null and (not p.reel_files @> f
        or jsonb_path_query_array(v.edl, '$.slots[*].media_id') @> f));

  insert into public.jobs as j (project_id, type, payload, max_attempts, idempotency_key)
    values (project, 'reel',
      jsonb_build_object('project_id', project, 'reel', reel, 'song', song, 'files', files,
        'keep', coalesce(keep, '[]'), 'parts', coalesce(parts, '{}')), 5,
      concat_ws(':', project, 'reel', reel))
    on conflict (idempotency_key) do update set status = 'queued', attempts = 0,
      run_after = now(), error = null, finished_at = null
      where j.status in ('succeeded', 'dead')
    returning j.id into queued;
  update public.projects p set status = 'exporting', error = null, wanted_reel = reel,
      last_activity_at = now()
    where p.id = project and (queued is not null or p.wanted_reel is distinct from reel);
end $$;
