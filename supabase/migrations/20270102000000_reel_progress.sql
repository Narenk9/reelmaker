-- What the project page needs while a reel is made, and for files that can't be used.

-- How far the last reel asked for is, in percent. The worker keeps it up to date.
alter table public.projects add column progress int not null default 0
  check (progress between 0 and 100);

create function public.restart_progress() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  new.progress := 0;
  return new;
end $$;
revoke execute on function public.restart_progress() from public, anon, authenticated;
create trigger restart_progress before update of status, wanted_reel on public.projects
  for each row when (new.status = 'exporting'
    and (old.status <> 'exporting' or new.wanted_reel is distinct from old.wanted_reel))
  execute function public.restart_progress();

-- As before, and now also for files that could not be used.
create or replace function public.remove_upload(media uuid) returns void
language plpgsql security definer set search_path = '' as $$
begin
  delete from public.media_items m
    where m.id = media and m.status in ('pending', 'skipped', 'failed')
      and public.is_project_owner(m.project_id);
  if not found then raise exception 'not_found'; end if;
end $$;
