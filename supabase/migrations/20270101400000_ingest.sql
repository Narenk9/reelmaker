-- An upload that finishes is queued for ingest at once, in the same transaction.
create or replace function public.finish_upload(media uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare
  project uuid;
begin
  update public.media_items m set status = 'uploaded'
    where m.id = media and m.status = 'pending' and public.is_project_owner(m.project_id)
    returning m.project_id into project;
  if project is null then raise exception 'not_found'; end if;
  perform public.enqueue(project, 'ingest', media::text);
  update public.projects set last_activity_at = now() where id = project;
end $$;

-- A job can end as dead in the worker or in the sweeper, also when the worker was
-- killed, so the file is marked here, where no case can be missed.
create function public.fail_media_of_dead_job() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  update public.media_items m set status = 'failed', error = 'gave_up', sha256 = null
    where m.id::text = new.payload ->> 'media_id' and m.status = 'uploaded';
  return null;
end $$;
revoke execute on function public.fail_media_of_dead_job() from public, anon, authenticated;
create trigger fail_media_of_dead_job after update of status on public.jobs
  for each row when (new.status = 'dead' and new.type = 'ingest')
  execute function public.fail_media_of_dead_job();
