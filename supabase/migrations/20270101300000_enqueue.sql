-- Queues background work. Workers claim it with the service role
-- (services/worker/reelmaker_worker/jobs). Nobody else can read or write `jobs`.

-- `key` names what the job works on, so each thing is queued once per job type.
-- Each type checks its key, because a made-up one would let a user fill the queue.
-- Asking again returns the same job, and gives one that failed for good a fresh start.
create function public.enqueue(project uuid, job_type text, key text) returns uuid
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

revoke execute on function public.enqueue(uuid, text, text) from public, anon;
grant execute on function public.enqueue(uuid, text, text) to authenticated;
