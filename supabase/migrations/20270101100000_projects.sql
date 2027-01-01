-- Creating a project: consent, the monthly limit, and the new default music mode.

alter table public.profiles add column consented_at timestamptz;
-- The user's own song comes first (ADR-0030).
alter table public.projects alter column music_mode set default 'platform_sync';
create index on public.audit_log (actor_id, action, created_at);

-- Counted from the audit log, so deleting a project doesn't give a reel back.
-- Months follow Indian time, where the users are.
create function public.reels_left() returns int
language sql stable security definer set search_path = '' as $$
  select greatest(0, p.quota_reels_month - (
    select count(*)::int from public.audit_log a
    where a.actor_id = p.id and a.action = 'project.created'
      and a.created_at >= date_trunc('month', now(), 'Asia/Kolkata')))
  from public.profiles p where p.id = (select auth.uid()) and public.is_allowlisted()
$$;

create function public.create_project(title text, consent boolean) returns uuid
language plpgsql security definer set search_path = '' as $$
declare
  me public.profiles;
  clean_title text := btrim(title);
  new_id uuid;
begin
  if not public.is_allowlisted() then raise exception 'not_invited'; end if;
  if coalesce(length(clean_title), 0) not between 1 and 100 then
    raise exception 'bad_title';
  end if;

  -- The lock stops two requests at once from both taking the last reel.
  select * into me from public.profiles where id = auth.uid() for update;
  if me.consented_at is null then
    if consent is not true then raise exception 'consent_required'; end if;
    update public.profiles set consented_at = now() where id = me.id;
    insert into public.audit_log (actor_id, action, meta)
      values (me.id, 'consent.given', '{"text": "2027-01-01"}');
  end if;
  -- A double tap sends the same form twice. It must not use up a second reel.
  select p.id into new_id from public.projects p
    where p.owner_id = me.id and p.title = clean_title
      and p.created_at > now() - interval '10 seconds'
    limit 1;
  if new_id is not null then return new_id; end if;

  if public.reels_left() < 1 then raise exception 'quota_reached'; end if;

  insert into public.projects (owner_id, title, consent_others)
    values (me.id, clean_title, true) returning id into new_id;
  insert into public.audit_log (actor_id, action, target)
    values (me.id, 'project.created', new_id::text);
  return new_id;
end $$;

revoke execute on function public.reels_left(), public.create_project(text, boolean) from public, anon;
grant execute on function public.reels_left(), public.create_project(text, boolean) to authenticated;
