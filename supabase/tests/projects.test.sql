begin;
create extension if not exists pgtap with schema extensions;
set search_path = public, extensions;
select no_plan();

insert into allowlist (email) values ('asha@example.test'), ('bo@example.test');
insert into auth.users (id, email, email_confirmed_at) values
  ('00000000-0000-0000-0000-00000000000a', 'asha@example.test', now()),
  ('00000000-0000-0000-0000-00000000000b', 'bo@example.test', now()),
  ('00000000-0000-0000-0000-00000000000c', 'zed@example.test', now());

set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000c","role":"authenticated"}', true);
select throws_ok($$select create_project('Goa', true)$$, 'P0001', 'not_invited',
  'an uninvited user cannot create a project');

select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select throws_ok($$select create_project('Goa', false)$$, 'P0001', 'consent_required',
  'the first project needs consent');
select throws_ok($$select create_project('Goa', null)$$, 'P0001', 'consent_required',
  'a missing answer is not consent');
select throws_ok($$select create_project('   ', true)$$, 'P0001', 'bad_title',
  'a blank title is refused');
select throws_ok($$select create_project(repeat('x', 101), true)$$, 'P0001', 'bad_title',
  'a very long title is refused');
select is((select count(*)::int from projects), 0, 'a refused project leaves nothing behind');
select is(reels_left(), 3, 'refusals do not use up the monthly limit');

select lives_ok($$select create_project('  Goa  ', true)$$, 'an invited user who consents can create a project');
select results_eq('select title, status, music_mode, consent_others from projects',
  $$values ('Goa', 'draft', 'platform_sync', true)$$, 'the project starts as a draft using their own song');
select isnt((select consented_at from profiles), null, 'the consent is remembered');
select is(reels_left(), 2, 'a new project uses one reel');
select is(create_project('Goa', true), (select id from projects), 'a double tap returns the same project');
select is(reels_left(), 2, 'a double tap uses one reel');
select lives_ok($$select create_project('Kochi', false)$$, 'consent is asked only once');
select lives_ok($$select create_project('Ooty', false)$$, 'the third project is allowed');
select throws_ok($$select create_project('Munnar', false)$$, 'P0001', 'quota_reached',
  'the fourth project in a month is refused');
select throws_ok('update profiles set consented_at = now()', '42501', null,
  'consent can only be given by creating a project');
select throws_ok($$insert into projects (owner_id, title) values ('00000000-0000-0000-0000-00000000000a', 'x')$$,
  '42501', null, 'the limit cannot be skipped with a direct insert');

select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select is_empty('select 1 from projects', 'another user cannot see the projects');
select is(reels_left(), 3, 'each user has their own limit');

reset role;
select is((select count(*)::int from audit_log where action = 'consent.given'
  and actor_id = '00000000-0000-0000-0000-00000000000a'), 1, 'the consent is in the audit log');
delete from projects;
set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select is(reels_left(), 0, 'deleting projects does not reset the limit');
reset role;
update audit_log set created_at = created_at - interval '32 days';
set local role authenticated;
select is(reels_left(), 3, 'the limit starts again the next month');
reset role;
update allowlist set status = 'revoked' where email = 'asha@example.test';
set local role authenticated;
select is(reels_left(), null, 'a revoked user cannot read their limit');
reset role;
set local role anon;
select throws_ok($$select create_project('Goa', true)$$, '42501', null, 'signed-out visitors cannot create projects');
reset role;

select * from finish();
rollback;
