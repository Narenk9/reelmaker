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

set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select throws_ok($$select import_drive('10000000-0000-0000-0000-000000000001', 'folder-123456')$$,
  'P0001', 'not_found', 'another user cannot import into the project');
select is_empty('select import from projects', 'another user cannot see the import');

select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select throws_ok($$select import_drive('10000000-0000-0000-0000-000000000001', 'x'' in parents or ''y')$$,
  'P0001', 'bad_link', 'only a folder id is accepted');
select throws_ok($$select import_drive('10000000-0000-0000-0000-000000000001', 'folder-123456', 'a,b/c')$$,
  'P0001', 'bad_link', 'only a plain resource key is accepted');
select lives_ok($$select import_drive('10000000-0000-0000-0000-000000000001', 'folder-123456')$$, 'the owner can import');
select throws_ok($$select import_drive('10000000-0000-0000-0000-000000000001', 'folder-123456')$$,
  'P0001', 'already_importing', 'one import at a time');
select throws_ok($$select make_reel('10000000-0000-0000-0000-000000000001')$$,
  'P0001', 'still_importing', 'no reel while files are still coming');
select throws_ok($$select end_import('10000000-0000-0000-0000-000000000001', 'x', '{}')$$,
  '42501', null, 'users cannot end an import');
select throws_ok($$select register_media('10000000-0000-0000-0000-000000000001', '[]', 'drive')$$,
  '42501', null, 'users cannot register files without the owner check');
select throws_ok($$select finish_import('10000000-0000-0000-0000-000000000001')$$,
  '42501', null, 'users cannot finish files for the worker');

reset role;
set local role authenticated;
select add_media('10000000-0000-0000-0000-000000000001', '[{"name": "b.jpg", "type": "image/jpeg", "bytes": 7}]');
reset role;
select is(register_media('10000000-0000-0000-0000-000000000001',
  '[{"name": "a.jpg", "type": "image/jpeg", "bytes": 9, "ref": "1"},
    {"name": "a.jpg", "type": "image/jpeg", "bytes": 9, "ref": "2"},
    {"name": "b.jpg", "type": "image/jpeg", "bytes": 7, "ref": "3"}]', 'drive') #>> '{2,problem}',
  'already_added', 'a file that the phone is uploading is left to the phone');
select is((select count(*)::int from media_items where source = 'drive'), 2,
  'two Drive files may have the same name and size');
update jobs set status = 'dead' where type = 'drive';
select is((select payload from jobs where type = 'drive'),
  '{"project_id": "10000000-0000-0000-0000-000000000001"}', 'the link is not kept');
select results_eq('select filename from media_items', $$values ('b.jpg')$$,
  'files that never came make room again, and the phone''s file stays');
select is((select import ->> 'state' from projects), 'failed', 'the import has ended');
select is((select import ->> 'problem' from projects), 'gave_up', 'the user hears that it failed');
set local role authenticated;
select lives_ok($$select import_drive('10000000-0000-0000-0000-000000000001', 'folder-123456')$$, 'and can try again');

reset role;
select * from finish();
rollback;
