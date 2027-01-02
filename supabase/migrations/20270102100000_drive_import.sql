-- Import from a Google Drive folder shared with "Anyone with the link" (ADR-0033).

-- What the page shows about the last import: {state: running | done | failed, problem, refused}.
alter table public.projects add column import jsonb;

-- add_media(), for any source. Only for other functions and the worker: it doesn't check the owner.
create function public.register_media(project uuid, files jsonb, origin text) returns jsonb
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
    size := coalesce((file ->> 'bytes')::bigint, 0);
    file_kind := case
      when file ->> 'type' in ('image/jpeg', 'image/heic', 'image/heif', 'image/png', 'image/webp') then 'photo'
      when file ->> 'type' in ('video/mp4', 'video/quicktime') then 'video' end;
    select * into item from public.media_items m
      where m.project_id = project and m.filename = file ->> 'name' and m.bytes = size limit 1;

    if item.status = 'pending' and not results @> jsonb_build_array(jsonb_build_object('id', item.id)) then
      update public.media_items set source = origin where id = item.id;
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
        values (item.id, project, origin, file_kind, file ->> 'name', file ->> 'type', size, item.original_key);
      used_files := used_files + 1;
      used_bytes := used_bytes + size;
      results := results || jsonb_build_object('id', item.id, 'key', item.original_key);
    end if;
  end loop;
  return results;
end $$;

create or replace function public.add_media(project uuid, files jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  if not public.is_project_owner(project) then raise exception 'not_found'; end if;
  return public.register_media(project, files, 'device');
end $$;

-- Queues the import. One at a time per project, because the page shows only one.
create function public.import_drive(project uuid, folder text, resource_key text default null)
returns void
language plpgsql security definer set search_path = '' as $$
begin
  if not public.is_project_owner(project) then raise exception 'not_found'; end if;
  if folder !~ '^[A-Za-z0-9_-]{10,100}$' or resource_key !~ '^[A-Za-z0-9_-]{1,100}$' then
    raise exception 'bad_link';
  end if;
  update public.projects p set import = '{"state": "running"}', last_activity_at = now()
    where p.id = project and p.import ->> 'state' is distinct from 'running';
  if not found then raise exception 'already_importing'; end if;
  insert into public.jobs (project_id, type, payload, max_attempts, idempotency_key)
    values (project, 'drive',
      jsonb_build_object('project_id', project, 'folder', folder, 'resource_key', resource_key),
      5, concat_ws(':', project, 'drive', gen_random_uuid()));
end $$;

-- The worker calls this when a file is stored. As finish_upload(), without a signed-in user.
create function public.finish_import(media uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare
  project uuid;
begin
  update public.media_items m set status = 'uploaded'
    where m.id = media and m.status = 'pending' returning m.project_id into project;
  if project is null then return; end if; -- Done by an earlier try, or removed.
  insert into public.jobs (project_id, type, payload, max_attempts, idempotency_key)
    values (project, 'ingest', jsonb_build_object('media_id', media), 5,
      concat_ws(':', project, 'ingest', media))
    on conflict (idempotency_key) do nothing;
end $$;

-- The link opens the folder for anyone, so it isn't kept. Files that never came make room again.
create function public.end_drive_job() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  new.payload := jsonb_build_object('project_id', new.project_id);
  if new.status = 'dead' then
    delete from public.media_items m
      where m.project_id = new.project_id and m.source = 'drive' and m.status = 'pending';
    update public.projects p set import = '{"state": "failed", "problem": "gave_up"}'
      where p.id = new.project_id;
  end if;
  return new;
end $$;
create trigger end_drive_job before update of status on public.jobs
  for each row when (new.type = 'drive' and new.status in ('dead', 'succeeded'))
  execute function public.end_drive_job();

revoke execute on function public.register_media(uuid, jsonb, text), public.finish_import(uuid),
  public.end_drive_job(), public.import_drive(uuid, text, text) from public, anon, authenticated;
grant execute on function public.import_drive(uuid, text, text) to authenticated;
grant execute on function public.register_media(uuid, jsonb, text), public.finish_import(uuid)
  to service_role;
