begin;
create extension if not exists pgtap with schema extensions;
select plan(12);

insert into allowlist (email) values ('a@example.test'), ('b@example.test');
insert into auth.users (id, email, email_confirmed_at) values
  ('00000000-0000-0000-0000-00000000000a', 'a@example.test', now()),
  ('00000000-0000-0000-0000-00000000000b', 'b@example.test', now());
insert into projects (id, owner_id, title)
  values ('10000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-00000000000a', 'T');
insert into media_items (project_id, source, kind, filename, status)
  values ('10000000-0000-0000-0000-000000000001', 'device', 'photo', 'a.jpg', 'ingested');
insert into audio_sources (project_id, kind, audio_key, status, window_start_s)
  values ('10000000-0000-0000-0000-000000000001', 'platform_sync', 'k', 'analyzed', 10);

create function pg_temp.make() returns void language sql as
  $$ select make_reel('10000000-0000-0000-0000-000000000001') $$;
create function pg_temp.act_as(letter text) returns void language sql as $$
  select set_config('role', 'authenticated', true), set_config('request.jwt.claims',
    format('{"sub":"00000000-0000-0000-0000-00000000000%s","role":"authenticated"}', letter), true)
$$;

select is(has_function_privilege('anon', 'make_reel(uuid)', 'execute'), false,
  'a visitor cannot make a reel');
select pg_temp.act_as('b');
select throws_ok('select pg_temp.make()', 'P0001', 'not_found', 'nor can another user');
select pg_temp.act_as('a');
select lives_ok('select pg_temp.make()', 'the owner can');
select lives_ok('select pg_temp.make()', 'also twice');
reset role;
select is((select count(*) from jobs), 1::bigint, 'which makes one job');
select is((select status from projects), 'exporting', 'and the project says so');

-- The first reel is being made when the user changes the cuts, and then changes them back.
update jobs set status = 'running';
update audio_sources set user_cuts = '[12]';
select pg_temp.act_as('a');
select pg_temp.make();
reset role;
select is((select count(*) from jobs), 2::bigint, 'other cuts make a new reel');
update jobs set status = 'dead' where status = 'running';
select is((select status from projects), 'exporting', 'and the first one no longer matters');

update audio_sources set user_cuts = null;
select pg_temp.act_as('a');
select pg_temp.make();
reset role;
select is((select count(*) from jobs where status = 'queued'), 2::bigint,
  'going back to the earlier cuts asks for that reel again');
update jobs set status = 'succeeded' where payload -> 'song' -> 'cuts' = 'null';
select is((select count(*) from jobs where status = 'queued'), 2::bigint,
  'a job that ends without making the wanted reel runs again');

update jobs set status = 'dead';
select results_eq('select status, error from projects', $$values ('failed', 'gave_up')$$,
  'a job that gives up marks the project as failed');
update projects set status = 'done';
update jobs set status = 'succeeded';
select is((select count(*) from jobs where status = 'succeeded'), 2::bigint, 'otherwise it ends');

select * from finish();
rollback;
