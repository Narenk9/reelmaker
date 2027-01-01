-- Invite-only sign-in. Two layers: uninvited people can't create an account,
-- and everything except your own profile row needs is_allowlisted().

-- Supabase Auth calls this before it creates a user (see config.toml).
create function public.hook_require_invite(event jsonb) returns jsonb
language sql stable security definer set search_path = '' as $$
  select case when exists (
      select 1 from public.allowlist a
      where a.email = lower(event #>> '{user,email}') and a.status <> 'revoked')
    then '{}'::jsonb
    else '{"error": {"http_code": 403, "message": "not_invited"}}'::jsonb end
$$;
revoke execute on function public.hook_require_invite(jsonb) from public, anon, authenticated;
grant usage on schema public to supabase_auth_admin;
grant execute on function public.hook_require_invite(jsonb) to supabase_auth_admin;

-- The app has no passwords, but the Auth API still accepts them. Without this,
-- someone could register a friend's invited email with a password of their own
-- and get in once the friend confirms the address.
create function public.drop_password() returns trigger
language plpgsql set search_path = '' as $$
begin
  new.encrypted_password := null;
  return new;
end $$;
create trigger drop_password before insert or update of encrypted_password on auth.users
  for each row execute function public.drop_password();

-- A profile exists only once the email address is confirmed.
create function public.handle_confirmed_user() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (id, email) values (new.id, lower(new.email))
    on conflict (id) do nothing;
  update public.allowlist set status = 'active'
    where email = lower(new.email) and status = 'invited';
  return null;
end $$;
create trigger handle_confirmed_user after insert or update of email_confirmed_at on auth.users
  for each row when (new.email_confirmed_at is not null)
  execute function public.handle_confirmed_user();

-- The invite belongs to an email address, so the address can't change afterwards.
create function public.reject_email_change() returns trigger
language plpgsql set search_path = '' as $$
begin
  raise exception 'an account keeps the email it was invited with';
end $$;
create trigger reject_email_change before update of email on auth.users
  for each row when (lower(new.email) is distinct from lower(old.email))
  execute function public.reject_email_change();
revoke execute on function public.drop_password(), public.handle_confirmed_user(),
  public.reject_email_change()
  from public, anon, authenticated;

-- A re-invited user already has an account, so 'invited' counts as access too.
create or replace function public.is_allowlisted() returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (
    select 1 from public.profiles p
    join public.allowlist a on a.email = p.email
    where p.id = (select auth.uid()) and a.status <> 'revoked')
$$;

-- Every read below depends on these, so a revoked invite closes them all.
create or replace function public.is_project_owner(project uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select public.is_allowlisted() and exists (
    select 1 from public.projects p
    where p.id = project and p.owner_id = (select auth.uid()))
$$;
create or replace function public.is_admin() returns boolean
language sql stable security definer set search_path = '' as $$
  select public.is_allowlisted() and exists (
    select 1 from public.profiles p
    where p.id = (select auth.uid()) and p.role = 'owner')
$$;
alter policy owner_reads on public.projects
  using (owner_id = (select auth.uid()) and (select public.is_allowlisted()));
