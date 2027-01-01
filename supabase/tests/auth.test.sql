begin;
create extension if not exists pgtap with schema extensions;
set search_path = public, extensions;
select no_plan();

insert into allowlist (email, status) values
  ('asha@example.test', 'invited'), ('bo@example.test', 'revoked');

-- The sign-up hook.
select is(hook_require_invite('{"user":{"email":"Asha@Example.test"}}'), '{}'::jsonb,
  'an invited email may sign up, whatever its letter case');
select is(hook_require_invite('{"user":{"email":"zed@example.test"}}') #>> '{error,message}',
  'not_invited', 'an uninvited email is refused');
select is(hook_require_invite('{"user":{"email":"bo@example.test"}}') #>> '{error,message}',
  'not_invited', 'a revoked email is refused');
select is(hook_require_invite('{"user":{}}') #>> '{error,message}',
  'not_invited', 'a sign-up without an email is refused');
select ok(has_function_privilege('supabase_auth_admin', 'hook_require_invite(jsonb)', 'execute'),
  'Supabase Auth can call the hook');
select ok(not has_function_privilege('anon', 'hook_require_invite(jsonb)', 'execute')
  and not has_function_privilege('authenticated', 'hook_require_invite(jsonb)', 'execute'),
  'clients cannot use the hook to look up invites');

-- Until the address is confirmed, nothing is granted.
insert into auth.users (id, email, encrypted_password) values
  ('00000000-0000-0000-0000-00000000000a', 'Asha@Example.test', 'chosen-by-someone-else');
select is((select count(*)::int from profiles), 0, 'an unconfirmed email gets no profile');
select is((select encrypted_password from auth.users), null,
  'a password set before the owner of the email arrives is dropped');

update auth.users set email_confirmed_at = now();
select is((select email from profiles), 'asha@example.test', 'a confirmed email gets a profile');
select is((select role from profiles), 'member', 'a new user is a member');
select is((select status from allowlist where email = 'asha@example.test'), 'active',
  'the invite becomes active');

-- Google sign-in creates users that are already confirmed.
insert into auth.users (id, email, email_confirmed_at) values
  ('00000000-0000-0000-0000-00000000000b', 'bo@example.test', now()),
  ('00000000-0000-0000-0000-00000000000c', 'zed@example.test', now());
select is((select status from allowlist where email = 'bo@example.test'), 'revoked',
  'signing in does not undo a revoked invite');

set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select ok(is_allowlisted(), 'an invited user has access');
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select ok(not is_allowlisted(), 'a revoked user has no access');
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000c","role":"authenticated"}', true);
select ok(not is_allowlisted(), 'an uninvited user has no access, even with an account');

reset role;
select throws_ok($$update auth.users set email = 'new@example.test' where email = 'Asha@Example.test'$$,
  'P0001', null, 'an account keeps the email it was invited with');
insert into projects (id, owner_id, title) values
  ('10000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-00000000000a', 'Trip');
insert into media_items (project_id, source, kind, filename) values
  ('10000000-0000-0000-0000-000000000001', 'device', 'photo', 'a.jpg');
update profiles set role = 'owner' where email = 'asha@example.test';
set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select is((select count(*)::int from media_items), 1, 'an invited user reads their media');
select is((select count(*)::int from profiles), 3, 'the owner reads every profile');
reset role;
update allowlist set status = 'revoked' where email = 'asha@example.test';
update allowlist set status = 'invited' where email = 'bo@example.test';
set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select ok(not is_allowlisted(), 'revoking an invite removes access at once');
select is_empty('select 1 from projects', 'a revoked user cannot read their projects');
select is_empty('select 1 from media_items', 'a revoked user cannot read their media');
select is((select count(*)::int from profiles), 1, 'a revoked owner cannot read other profiles');
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select ok(is_allowlisted(), 'inviting someone again restores access');
reset role;

select * from finish();
rollback;
