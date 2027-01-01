-- Device uploads. The browser sends files straight to private storage, and the
-- web app signs each request for a row made here.

alter table public.media_items drop constraint media_items_status_check;
alter table public.media_items add constraint media_items_status_check
  check (status in ('pending', 'uploaded', 'ingested', 'analyzed', 'failed', 'skipped'));

-- files: [{name, type, bytes}]. Returns one entry per file, in the same order:
-- {id, key} to upload, or {problem}. File types are only claims until ingest checks them.
create function public.add_media(project uuid, files jsonb) returns jsonb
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
  if not public.is_project_owner(project) then raise exception 'not_found'; end if;
  -- The lock keeps two requests at once from both passing the limits.
  update public.projects set last_activity_at = now() where id = project;
  select count(*), coalesce(sum(bytes), 0) into used_files, used_bytes
    from public.media_items where project_id = project;

  for file in select * from jsonb_array_elements(files) loop
    size := coalesce((file ->> 'bytes')::bigint, 0);
    file_kind := case
      when file ->> 'type' in ('image/jpeg', 'image/heic', 'image/heif', 'image/png', 'image/webp') then 'photo'
      when file ->> 'type' in ('video/mp4', 'video/quicktime') then 'video' end;
    select * into item from public.media_items m
      where m.project_id = project and m.filename = file ->> 'name' and m.bytes = size limit 1;

    if item.status = 'pending' and not results @> jsonb_build_array(jsonb_build_object('id', item.id)) then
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
      insert into public.media_items (id, project_id, source, kind, filename, mime, bytes, original_key)
        values (item.id, project, 'device', file_kind, file ->> 'name', file ->> 'type', size, item.original_key);
      used_files := used_files + 1;
      used_bytes := used_bytes + size;
      results := results || jsonb_build_object('id', item.id, 'key', item.original_key);
    end if;
  end loop;
  return results;
end $$;

-- The web app calls this once it has seen the whole file in storage. Someone
-- calling it directly gains nothing, because ingest checks the file again.
create function public.finish_upload(media uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare
  project uuid;
begin
  update public.media_items m set status = 'uploaded'
    where m.id = media and m.status = 'pending' and public.is_project_owner(m.project_id)
    returning m.project_id into project;
  if project is null then raise exception 'not_found'; end if;
  update public.projects set last_activity_at = now() where id = project;
end $$;

-- Gives an unfinished file's place back. Anything it left in storage goes with
-- the project, which is deleted by its whole prefix.
create function public.remove_upload(media uuid) returns void
language plpgsql security definer set search_path = '' as $$
begin
  delete from public.media_items m
    where m.id = media and m.status = 'pending' and public.is_project_owner(m.project_id);
  if not found then raise exception 'not_found'; end if;
end $$;

revoke execute on function public.add_media(uuid, jsonb), public.finish_upload(uuid),
  public.remove_upload(uuid) from public, anon;
grant execute on function public.add_media(uuid, jsonb), public.finish_upload(uuid),
  public.remove_upload(uuid) to authenticated;
