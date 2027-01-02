begin;
create extension if not exists pgtap with schema extensions;
set search_path = public, extensions;
select no_plan();

insert into allowlist (email) values ('asha@example.test'), ('bo@example.test');
insert into auth.users (id, email, email_confirmed_at) values
  ('00000000-0000-0000-0000-00000000000a', 'asha@example.test', now()),
  ('00000000-0000-0000-0000-00000000000b', 'bo@example.test', now());
insert into projects (id, owner_id, title) values
  ('10000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-00000000000a', 'Trip');
create function pg_temp.add(ref text, type text default 'image/jpeg') returns jsonb language sql as $$
  select add_photos('10000000-0000-0000-0000-000000000001',
    jsonb_build_array(jsonb_build_object('name', 'a.jpg', 'type', type, 'ref', ref, 'time', '2026-12-24T10:00:00Z'))) -> 0 $$;

set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select throws_ok($$select pg_temp.add('1')$$, 'P0001', 'not_found', 'another user cannot add photos');

select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select ok(pg_temp.add('1') ? 'key', 'the owner can, without knowing the size');
select is((select captured_at from media_items), '2026-12-24T10:00:00Z'::timestamptz, 'it keeps when it was taken');
select is(pg_temp.add('1') ->> 'id', (select id::text from media_items), 'choosing it again continues it');
select ok(pg_temp.add('2') ? 'key', 'another photo may have the same name');
select is(pg_temp.add('3', 'image/gif') ->> 'problem', 'type', 'other types are refused');
select throws_ok($$select pg_temp.add(null)$$, 'P0001', 'no_ref', 'every photo needs its Google id');

select set_config('media.id', (select id::text from media_items where source_ref = '1'), true);
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select throws_ok($$select finish_photo(current_setting('media.id')::uuid, 5)$$, 'P0001', 'not_found',
  'another user cannot finish a photo');
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select throws_ok($$select finish_upload(current_setting('media.id')::uuid)$$, 'P0001', 'not_found',
  'a photo is not finished without its size');
select is(finish_photo(current_setting('media.id')::uuid, 4294967290), true, 'a stored photo is finished');
select results_eq('select status, bytes from media_items where source_ref = ''1''',
  $$values ('uploaded', 4294967290)$$, 'with its size');
select is(pg_temp.add('1') ->> 'done', 'true', 'and isn''t copied twice');
select is(finish_photo((select id from media_items where source_ref = '2'), 100), false, 'one that doesn''t fit is refused');
select is_empty('select 1 from media_items where source_ref = ''2''', 'and taken off the list');
reset role;
select is((select count(*)::int from jobs where type = 'ingest'), 1, 'the finished photo is queued');

select * from finish();
rollback;
