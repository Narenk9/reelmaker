begin;
create extension if not exists pgtap with schema extensions;
set search_path = public, extensions;
select no_plan();

insert into allowlist (email) values ('asha@example.test'), ('bo@example.test');
insert into auth.users (id, email, email_confirmed_at) values
  ('00000000-0000-0000-0000-00000000000a', 'asha@example.test', now()),
  ('00000000-0000-0000-0000-00000000000b', 'bo@example.test', now());
insert into projects (id, owner_id, title, last_activity_at) values
  ('10000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-00000000000a', 'Trip', now() - interval '3 days'),
  ('10000000-0000-0000-0000-000000000002', '00000000-0000-0000-0000-00000000000a', 'Big trip', now());

-- One file, in the shape the browser sends.
create function pg_temp.file(name text, type text default 'image/jpeg', bytes bigint default 1000)
returns jsonb language sql as $$
  select jsonb_build_array(jsonb_build_object('name', name, 'type', type, 'bytes', bytes)) $$;

set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select throws_ok($$select add_media('10000000-0000-0000-0000-000000000001', pg_temp.file('a.jpg'))$$,
  'P0001', 'not_found', 'another user cannot add files to the project');

select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select is(add_media('10000000-0000-0000-0000-000000000001', pg_temp.file('a.jpg')) #>> '{0,problem}',
  null, 'the project owner can add a file');
select results_eq('select kind, status, filename, original_key from media_items',
  $$select 'photo', 'pending', 'a.jpg', 'projects/10000000-0000-0000-0000-000000000001/originals/' || id from media_items$$,
  'the storage key is made by the server, inside the project');
select is((select last_activity_at from projects where title = 'Trip'), now(), 'adding files counts as activity');

select is(add_media('10000000-0000-0000-0000-000000000001', pg_temp.file('a.jpg')) -> 0,
  (select jsonb_build_object('id', id, 'key', original_key) from media_items),
  'choosing an unfinished file again continues it');
select is(add_media('10000000-0000-0000-0000-000000000001', pg_temp.file('../../x', 'video/quicktime')) #>> '{0,problem}',
  null, 'an odd file name is accepted');
select ok((select bool_and(original_key ~ '^projects/10000000-0000-0000-0000-000000000001/originals/[0-9a-f-]{36}$')
  from media_items), 'a file name cannot change where a file is stored');
select is((select kind from media_items where filename = '../../x'), 'video', 'a MOV file is a video');
select is(add_media('10000000-0000-0000-0000-000000000001', pg_temp.file('a.pdf', 'application/pdf')) #>> '{0,problem}',
  'type', 'other file types are refused');
select is(add_media('10000000-0000-0000-0000-000000000001', pg_temp.file('empty.jpg', 'image/jpeg', 0)) #>> '{0,problem}',
  'empty', 'an empty file is refused');
select is((select count(*)::int from media_items), 2, 'refused files leave nothing behind');

select is(add_media('10000000-0000-0000-0000-000000000001', pg_temp.file('twin.jpg') || pg_temp.file('twin.jpg')) #>> '{1,problem}',
  'already_added', 'the same name and size twice in one go is reported, not dropped');
select lives_ok($$select remove_upload(id) from media_items where filename = 'twin.jpg'$$, 'an unfinished file can be removed');
select is((select count(*)::int from media_items), 2, 'a removed file no longer counts towards the limits');

-- Limits: 200 files, 4 GB.
select is((select count(*)::int from jsonb_array_elements(add_media('10000000-0000-0000-0000-000000000002',
    (select jsonb_agg(jsonb_build_object('name', n || '.jpg', 'type', 'image/jpeg', 'bytes', 1)) from generate_series(1, 201) n))) r
  where r ->> 'problem' = 'too_many'), 1, 'the 201st file is refused and the first 200 are kept');
select is(add_media('10000000-0000-0000-0000-000000000001', pg_temp.file('big.mp4', 'video/mp4', 4294967296)) #>> '{0,problem}',
  'too_big', 'a file that takes the total over 4 GB is refused');
select is(add_media('10000000-0000-0000-0000-000000000001', pg_temp.file('fits.mp4', 'video/mp4', 4294967296 - 2000)) #>> '{0,problem}',
  null, 'exactly 4 GB is allowed');

-- Finishing.
select lives_ok($$select finish_upload(id) from media_items where filename = 'a.jpg'$$, 'an upload can be finished');
select is((select status from media_items where filename = 'a.jpg'), 'uploaded', 'a finished upload is marked');
select is(add_media('10000000-0000-0000-0000-000000000001', pg_temp.file('a.jpg')) #>> '{0,problem}',
  'already_added', 'a finished file is not uploaded twice');
select throws_ok($$select finish_upload(id) from media_items where filename = 'a.jpg'$$, 'P0001', 'not_found',
  'an upload is finished only once');
select throws_ok($$select remove_upload(id) from media_items where filename = 'a.jpg'$$, 'P0001', 'not_found',
  'a finished file is not removed this way');
reset role;
update media_items set status = 'skipped', error = 'broken' where filename = 'a.jpg';
set local role authenticated;
select set_config('media.id', (select id::text from media_items where filename = 'a.jpg'), true);
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select throws_ok($$select remove_upload(current_setting('media.id')::uuid)$$, 'P0001', 'not_found',
  'another user cannot remove a file that could not be used');
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select lives_ok($$select remove_upload(current_setting('media.id')::uuid)$$, 'its owner can');
select throws_ok($$update media_items set original_key = 'x'$$, '42501', null, 'clients cannot change media rows');

select set_config('media.id', (select id::text from media_items where filename = '../../x'), true);
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select is_empty('select 1 from media_items', 'another user cannot see the files');
select throws_ok($$select finish_upload(current_setting('media.id')::uuid)$$, 'P0001', 'not_found',
  'another user cannot finish an upload');
select throws_ok($$select remove_upload(current_setting('media.id')::uuid)$$, 'P0001', 'not_found',
  'another user cannot remove a file');

reset role;
update allowlist set status = 'revoked' where email = 'asha@example.test';
set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select throws_ok($$select add_media('10000000-0000-0000-0000-000000000001', pg_temp.file('b.jpg'))$$,
  'P0001', 'not_found', 'a revoked user cannot add files');
reset role;

select * from finish();
rollback;
