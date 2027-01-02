-- Photos and videos chosen in Google Photos (ADR-0034).

-- As before, and now also for files of unknown size: Google Photos doesn't say how big they are.
create or replace function public.register_media(project uuid, files jsonb, origin text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  max_files constant int := 200;
  max_bytes constant bigint := 4294967296; -- 4 GB
  file jsonb;
  item public.media_items;
  file_kind text;
  size bigint;
  used_files int;
  used_bytes bigint;
  results jsonb := '[]';
begin
  -- The lock keeps two requests at once from both passing the limits.
  update public.projects set last_activity_at = now() where id = project;
  if not found then raise exception 'not_found'; end if;
  select count(*), coalesce(sum(bytes), 0) into used_files, used_bytes
    from public.media_items where project_id = project;

  for file in select * from jsonb_array_elements(files) loop
    size := (file ->> 'bytes')::bigint;
    if origin <> 'photos' then size := coalesce(size, 0); end if;
    file_kind := case
      when file ->> 'type' in ('image/jpeg', 'image/heic', 'image/heif', 'image/png', 'image/webp') then 'photo'
      when file ->> 'type' in ('video/mp4', 'video/quicktime') then 'video' end;
    select * into item from public.media_items m
      where m.project_id = project and (m.source_ref = file ->> 'ref'
        or (m.filename = file ->> 'name' and m.bytes = size
          and (m.source_ref is null or file ->> 'ref' is null)))
      order by m.source_ref = file ->> 'ref' desc nulls last limit 1;

    if item.source_ref = file ->> 'ref' and item.status <> 'pending' then
      results := results || jsonb_build_object('id', item.id, 'done', true); -- By an earlier try.
    elsif item.status = 'pending' and item.source_ref is not distinct from file ->> 'ref' and not results @> jsonb_build_array(jsonb_build_object('id', item.id)) then
      results := results || jsonb_build_object('id', item.id, 'key', item.original_key);
    elsif item.id is not null then
      results := results || '{"problem": "already_added"}'::jsonb;
    elsif file_kind is null then
      results := results || '{"problem": "type"}'::jsonb;
    elsif size < 1 then
      results := results || '{"problem": "empty"}'::jsonb;
    elsif used_files >= max_files then
      results := results || '{"problem": "too_many"}'::jsonb;
    elsif used_bytes + size > max_bytes then
      results := results || '{"problem": "too_big"}'::jsonb;
    else
      item.id := gen_random_uuid();
      item.original_key := format('projects/%s/originals/%s', project, item.id);
      insert into public.media_items (id, project_id, source, source_ref, kind, filename, mime, bytes, original_key)
        values (item.id, project, origin, file ->> 'ref', file_kind, file ->> 'name', file ->> 'type', size, item.original_key);
      used_files := used_files + 1;
      used_bytes := used_bytes + coalesce(size, 0);
      results := results || jsonb_build_object('id', item.id, 'key', item.original_key);
    end if;
  end loop;
  return results;
end $$;

-- files: [{name, type, ref, time}], with Google's id as `ref`. Answers as register_media().
create function public.add_photos(project uuid, files jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  answers jsonb;
begin
  if not public.is_project_owner(project) then raise exception 'not_found'; end if;
  if exists (select 1 from jsonb_array_elements(files) f where f ->> 'ref' is null) then
    raise exception 'no_ref';
  end if;
  answers := public.register_media(project,
    (select jsonb_agg(f - 'bytes') from jsonb_array_elements(files) f), 'photos');
  -- Kept if the file itself doesn't say when it was taken.
  update public.media_items m set captured_at = (f ->> 'time')::timestamptz
    from jsonb_array_elements(files) f
    where m.project_id = project and m.source = 'photos' and m.status = 'pending'
      and m.source_ref = f ->> 'ref';
  return answers;
end $$;

-- As before, but a file from Google Photos needs its size first, from finish_photo().
create or replace function public.finish_upload(media uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare
  project uuid;
begin
  update public.media_items m set status = 'uploaded'
    where m.id = media and m.status = 'pending' and m.bytes is not null
      and public.is_project_owner(m.project_id)
    returning m.project_id into project;
  if project is null then raise exception 'not_found'; end if;
  perform public.enqueue(project, 'ingest', media::text);
  update public.projects set last_activity_at = now() where id = project;
end $$;

-- The web app calls this once it has stored the whole file, with its size. Returns false, and takes
-- the file off the list, if it doesn't fit. Ingest measures the file
-- again and checks the total, so calling this directly with another size gains nothing.
create function public.finish_photo(media uuid, size bigint) returns boolean
language plpgsql security definer set search_path = '' as $$
declare
  max_bytes constant bigint := 4294967296; -- 4 GB
  project uuid;
  used bigint;
begin
  select m.project_id into project from public.media_items m
    where m.id = media and m.source = 'photos' and m.status = 'pending'
      and public.is_project_owner(m.project_id);
  if project is null or size is null or size < 1 then raise exception 'not_found'; end if;
  perform 1 from public.projects p where p.id = project for update;
  select coalesce(sum(m.bytes), 0) into used from public.media_items m where m.project_id = project;
  if used + size > max_bytes then
    delete from public.media_items m where m.id = media and m.status = 'pending';
    return false;
  end if;
  update public.media_items m set bytes = size where m.id = media;
  perform public.finish_upload(media);
  return true;
end $$;

revoke execute on function public.add_photos(uuid, jsonb), public.finish_photo(uuid, bigint)
  from public, anon;
grant execute on function public.add_photos(uuid, jsonb), public.finish_photo(uuid, bigint)
  to authenticated;
