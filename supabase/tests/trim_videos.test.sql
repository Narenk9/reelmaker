begin;
create extension if not exists pgtap with schema extensions;
select plan(13);

insert into allowlist (email) values ('a@example.test'), ('b@example.test');
insert into auth.users (id, email, email_confirmed_at) values
  ('00000000-0000-0000-0000-00000000000a', 'a@example.test', now()),
  ('00000000-0000-0000-0000-00000000000b', 'b@example.test', now());
insert into projects (id, owner_id, title)
  values ('10000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-00000000000a', 'T');
insert into media_items (id, project_id, source, kind, filename, status, duration_s)
  select ('20000000-0000-0000-0000-00000000000' || n)::uuid,
    '10000000-0000-0000-0000-000000000001', 'device',
    case n when 3 then 'photo' else 'video' end, n::text, 'ingested', case n when 3 then null else 8 end
  from generate_series(1, 3) n;
insert into audio_sources (project_id, kind, audio_key, status, window_start_s)
  values ('10000000-0000-0000-0000-000000000001', 'platform_sync', 'k', 'analyzed', 10);

create function pg_temp.trim_it(n int, a float8, b float8) returns void language sql as
  $$ select trim_video(('20000000-0000-0000-0000-00000000000' || n)::uuid, a, b) $$;
create function pg_temp.act_as(letter text) returns void language sql as $$
  select set_config('role', 'authenticated', true), set_config('request.jwt.claims',
    format('{"sub":"00000000-0000-0000-0000-00000000000%s","role":"authenticated"}', letter), true)
$$;
create function pg_temp.part(n int) returns text language sql as $$
  select concat(trim_from, '-', trim_to) from media_items where filename = n::text
$$;

select is(has_function_privilege('anon', 'trim_video(uuid,float8,float8)', 'execute'), false,
  'a visitor cannot trim videos');
select pg_temp.act_as('b');
select throws_ok('select pg_temp.trim_it(1, 1, 3)', 'P0001', 'not_found', 'nor can another user');

select pg_temp.act_as('a');
select make_reel('10000000-0000-0000-0000-000000000001');
select pg_temp.trim_it(1, 2, 4.5);
select is(pg_temp.part(1), '2-4.5', 'the owner can');
select pg_temp.trim_it(2, 6, 8.02);
select is(pg_temp.part(2), '6-8', 'it ends with the video');
select throws_ok('select pg_temp.trim_it(1, 2, 2.5)', 'P0001', 'bad_part', 'not less than a second');
select throws_ok('select pg_temp.trim_it(1, -1, 3)', 'P0001', 'bad_part', 'nor before the start');
select throws_ok('select pg_temp.trim_it(1, 2, null)', 'P0001', 'bad_part', 'nor without an end');
select throws_ok($$ select pg_temp.trim_it(1, 'NaN', 3) $$, 'P0001', 'bad_part', 'nor nonsense');
select throws_ok('select pg_temp.trim_it(3, 0, 1)', 'P0001', 'not_found', 'a photo has no parts');

select make_reel('10000000-0000-0000-0000-000000000001');
reset role;
select is((select count(*) from jobs), 2::bigint, 'another part is another reel');
select is((select payload -> 'parts' from jobs where payload ->> 'parts' <> '{}'),
  '{"20000000-0000-0000-0000-000000000001": [2, 4.5],
    "20000000-0000-0000-0000-000000000002": [6, 8]}'::jsonb, 'which gets the parts');
select is((select jsonb_array_length(payload -> 'keep') from jobs where payload ->> 'parts' <> '{}'),
  2, 'and keeps these videos');
select pg_temp.act_as('a');
select pg_temp.trim_it(1, null, null);
select is(pg_temp.part(1), '-', 'all of it can be used again');

select * from finish();
rollback;
