begin;
create extension if not exists pgtap with schema extensions;
select plan(13);

insert into allowlist (email) values ('a@example.test'), ('b@example.test');
insert into auth.users (id, email, email_confirmed_at) values
  ('00000000-0000-0000-0000-00000000000a', 'a@example.test', now()),
  ('00000000-0000-0000-0000-00000000000b', 'b@example.test', now());
insert into projects (id, owner_id, title) values
  ('10000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-00000000000a', 'T'),
  ('10000000-0000-0000-0000-000000000002', '00000000-0000-0000-0000-00000000000a', 'Other');
create function pg_temp.add(n int, hour int, project int default 1, state text default 'ingested')
returns void language sql as $$
  insert into media_items (id, project_id, source, kind, filename, status, captured_at)
    values (('20000000-0000-0000-0000-00000000000' || n)::uuid,
      ('10000000-0000-0000-0000-00000000000' || project)::uuid, 'device', 'photo', n || '.jpg',
      state, '2026-12-24T00:00:00Z'::timestamptz + hour * interval '1 hour')
$$;
select pg_temp.add(n, n) from generate_series(1, 4) n;
select pg_temp.add(8, 1, 2);
insert into audio_sources (project_id, kind, audio_key, status, window_start_s)
  values ('10000000-0000-0000-0000-000000000001', 'platform_sync', 'k', 'analyzed', 10);

create function pg_temp.put(n int, before int) returns void language sql as $$
  select place_file(('20000000-0000-0000-0000-00000000000' || n)::uuid,
    ('20000000-0000-0000-0000-00000000000' || before)::uuid)
$$;
create function pg_temp.files() returns text language sql as $$
  select string_agg(right(id::text, 1), '' order by place)
    from file_order('10000000-0000-0000-0000-000000000001')
$$;
create function pg_temp.act_as(letter text) returns void language sql as $$
  select set_config('role', 'authenticated', true), set_config('request.jwt.claims',
    format('{"sub":"00000000-0000-0000-0000-00000000000%s","role":"authenticated"}', letter), true)
$$;

select is(has_function_privilege('anon', 'place_file(uuid,uuid)', 'execute')
  or has_function_privilege('anon', 'file_order(uuid)', 'execute')
  or has_function_privilege('anon', 'sort_by_time(uuid)', 'execute'), false,
  'a visitor cannot use any of it');
select pg_temp.act_as('b');
select throws_ok('select pg_temp.put(1, 2)', 'P0001', 'not_found', 'another user cannot move files');
select throws_ok($$ select sort_by_time('10000000-0000-0000-0000-000000000001') $$,
  'P0001', 'not_found', 'nor sort them');
select is(pg_temp.files(), null, 'nor see their order');

select pg_temp.act_as('a');
select is(pg_temp.files(), '1234', 'at first they are in the order they were taken');
select pg_temp.put(4, 2);
select is(pg_temp.files(), '1423', 'a file goes before another');
select pg_temp.put(1, null);
select is(pg_temp.files(), '4231', 'or to the end');
select pg_temp.put(4, 3);
select is(pg_temp.files(), '2431', 'or later');
select throws_ok('select pg_temp.put(1, 8)', 'P0001', 'not_found', 'but not into another project');

reset role;
select pg_temp.add(5, 3);
select pg_temp.add(6, 0);
insert into media_items (id, project_id, source, kind, filename, status) values
  ('20000000-0000-0000-0000-000000000007', '10000000-0000-0000-0000-000000000001', 'device',
    'photo', '7.jpg', 'ingested');
select pg_temp.act_as('a');
select is(pg_temp.files(), '6243517',
  'later files go after the one taken just before them; without a time they go last');

select make_reel('10000000-0000-0000-0000-000000000001');
reset role;
select is((select string_agg(right(f, 1), '' order by n)
    from jobs, jsonb_array_elements_text(payload -> 'files') with ordinality x(f, n)),
  '6243517', 'the reel gets the files in this order');
select pg_temp.act_as('a');
select pg_temp.put(7, 6);
select make_reel('10000000-0000-0000-0000-000000000001');
reset role;
select is((select count(*) from jobs), 2::bigint, 'another order is another reel');
select pg_temp.act_as('a');
select sort_by_time('10000000-0000-0000-0000-000000000001');
select is(pg_temp.files(), '6123547', 'and back to the order they were taken');

select * from finish();
rollback;
