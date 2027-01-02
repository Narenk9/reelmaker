-- The user can put the files in their own order, which the reel follows.

-- Null until the user moves a file, and for files that came later.
alter table public.media_items add column place integer;

-- The order of a project's files. One without a place comes after the file that was taken just
-- before it, wherever the user has put that one.
create function public.file_order(project uuid) returns table (id uuid, place bigint)
language sql stable set search_path = '' as $$
  select m.id, row_number() over (
      order by coalesce(m.place, near.place, case when m.captured_at is null then 2147483647 else 0 end),
        m.place is null, m.captured_at, m.filename, m.id)
    from public.media_items m
    left join lateral (
      select b.place from public.media_items b
        where m.place is null and b.project_id = m.project_id and b.place is not null
          and b.captured_at <= m.captured_at
        order by b.captured_at desc, b.place desc limit 1) near on true
    where m.project_id = file_order.project
$$;
revoke execute on function public.file_order(uuid) from public, anon;
grant execute on function public.file_order(uuid) to authenticated;

-- Moves a file to just before another one, or to the end.
create function public.place_file(media uuid, before uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare
  project uuid;
begin
  select m.project_id into project from public.media_items m
    where m.id = media and m.status = 'ingested' and public.is_project_owner(m.project_id);
  if project is null or before = media or before is not null and not exists (
      select 1 from public.media_items m
      where m.id = before and m.project_id = project and m.status = 'ingested') then
    raise exception 'not_found';
  end if;
  perform 1 from public.projects p where p.id = project for update;
  with ready as (
    select o.id, o.place from public.file_order(project) o
      join public.media_items m on m.id = o.id where m.status = 'ingested'
  ), sorted as (
    select r.id, row_number() over (order by
        case when r.id = media
          then coalesce((select b.place from ready b where b.id = before), 2147483647)
          else r.place end,
        r.id <> media) as place
      from ready r
  )
  update public.media_items m set place = s.place from sorted s
    where m.id = s.id and m.place is distinct from s.place;
end $$;
revoke execute on function public.place_file(uuid, uuid) from public, anon;
grant execute on function public.place_file(uuid, uuid) to authenticated;

-- Back to the order in which the files were taken.
create function public.sort_by_time(project uuid) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if not public.is_project_owner(project) then raise exception 'not_found'; end if;
  perform 1 from public.projects p where p.id = project for update;
  update public.media_items m set place = null
    where m.project_id = project and m.place is not null;
end $$;
revoke execute on function public.sort_by_time(uuid) from public, anon;
grant execute on function public.sort_by_time(uuid) to authenticated;

-- As before, but with the files in the user's order.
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
  select jsonb_agg(m.id order by o.place) into files
    from public.media_items m join public.file_order(project) o on o.id = m.id
    where m.status = 'ingested' and not m.left_out;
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
