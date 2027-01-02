begin;
create extension if not exists pgtap with schema extensions;
select plan(8);

insert into allowlist (email) values ('a@example.test'), ('b@example.test');
insert into auth.users (id, email, email_confirmed_at) values
  ('00000000-0000-0000-0000-00000000000a', 'a@example.test', now()),
  ('00000000-0000-0000-0000-00000000000b', 'b@example.test', now());
insert into projects (id, owner_id, title)
  values ('10000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-00000000000a', 'T');
insert into media_items (id, project_id, source, kind, filename, status)
  select ('20000000-0000-0000-0000-00000000000' || n)::uuid,
    '10000000-0000-0000-0000-000000000001', 'device', 'photo', n || '.jpg', 'ingested'
  from generate_series(1, 4) n;
insert into audio_sources (project_id, kind, audio_key, status, window_start_s)
  values ('10000000-0000-0000-0000-000000000001', 'platform_sync', 'k', 'analyzed', 10);

create function pg_temp.leave(n int, gone boolean) returns void language sql as
  $$ select leave_out(('20000000-0000-0000-0000-00000000000' || n)::uuid, gone) $$;
create function pg_temp.make() returns void language sql as
  $$ select make_reel('10000000-0000-0000-0000-000000000001') $$;
create function pg_temp.act_as(letter text) returns void language sql as $$
  select set_config('role', 'authenticated', true), set_config('request.jwt.claims',
    format('{"sub":"00000000-0000-0000-0000-00000000000%s","role":"authenticated"}', letter), true)
$$;
-- The last digit of each file in a list of the newest job.
create function pg_temp.asked(list text) returns text language sql as $$
  select string_agg(right(f, 1), '' order by f)
    from jobs j join projects p on j.idempotency_key like '%' || p.wanted_reel,
      jsonb_array_elements_text(j.payload -> list) f
$$;

select is(has_function_privilege('anon', 'leave_out(uuid,boolean)', 'execute'), false,
  'a visitor cannot leave files out');
select pg_temp.act_as('b');
select throws_ok('select pg_temp.leave(1, true)', 'P0001', 'not_found', 'nor can another user');

select pg_temp.act_as('a');
select pg_temp.leave(4, true);
select pg_temp.make();
reset role;
select is(pg_temp.asked('files'), '123', 'a file that is left out is not used');

-- That reel shows files 1 and 2. Then 1 is left out, and 4 comes back.
insert into edit_versions (id, project_id, version_no, edl, solver_version, seed, created_by)
  values ('30000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000001', 1,
    '{"slots":[{"media_id":"20000000-0000-0000-0000-000000000001"},
      {"media_id":"20000000-0000-0000-0000-000000000002"}]}', 's', 0, 'system');
update projects set current_version_id = '30000000-0000-0000-0000-000000000001',
  reel_files = (select payload -> 'files' from jobs);
-- Another attempt since then failed, which changes nothing about that.
update jobs set status = 'succeeded';
update projects set status = 'failed', wanted_reel = 'other';
select pg_temp.act_as('a');
select pg_temp.leave(1, true);
select pg_temp.leave(4, false);
select pg_temp.make();
reset role;
select is(pg_temp.asked('files'), '234', 'the next reel uses what is chosen now');
select is(pg_temp.asked('keep'), '24', 'and keeps what was shown, and what is new');
select is((select count(*) from jobs), 2::bigint, 'as another reel');

update media_items set left_out = true;
select pg_temp.act_as('a');
select throws_ok('select pg_temp.make()', 'P0001', 'no_media', 'a reel needs at least one file');
select is((select count(*) from media_items where left_out), 4::bigint, 'the files are kept');

select * from finish();
rollback;
