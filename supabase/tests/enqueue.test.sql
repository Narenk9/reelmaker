begin;
create extension if not exists pgtap with schema extensions;
set search_path = public, extensions;
select no_plan();

insert into allowlist (email) values ('asha@example.test'), ('bo@example.test');
insert into auth.users (id, email, email_confirmed_at) values
  ('00000000-0000-0000-0000-00000000000a', 'asha@example.test', now()),
  ('00000000-0000-0000-0000-00000000000b', 'bo@example.test', now());
insert into projects (id, owner_id, title) values
  ('10000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-00000000000a', 'Trip'),
  ('10000000-0000-0000-0000-000000000002', '00000000-0000-0000-0000-00000000000a', 'Other trip'),
  ('10000000-0000-0000-0000-000000000003', '00000000-0000-0000-0000-00000000000b', 'Bo''s trip');
insert into media_items (id, project_id, kind, source, original_key, filename, bytes, status) values
  ('20000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000001', 'photo', 'device', 'k1', 'a.jpg', 1000, 'uploaded'),
  ('20000000-0000-0000-0000-000000000002', '10000000-0000-0000-0000-000000000001', 'photo', 'device', 'k2', 'b.jpg', 1000, 'pending');

select is(has_function_privilege('anon', 'enqueue(uuid, text, text)', 'execute'), false,
  'signed-out visitors cannot queue work');

set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select throws_ok($$select enqueue('10000000-0000-0000-0000-000000000001', 'ingest', '20000000-0000-0000-0000-000000000001')$$,
  'P0001', 'not_found', 'another user cannot queue work for the project');
select throws_ok($$select enqueue('10000000-0000-0000-0000-000000000003', 'ingest', '20000000-0000-0000-0000-000000000001')$$,
  'P0001', 'not_found', 'another user cannot queue the file through their own project');

select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select throws_ok($$select enqueue('10000000-0000-0000-0000-000000000001', 'retention', '20000000-0000-0000-0000-000000000001')$$,
  'P0001', 'not_found', 'only listed job types can be queued');
select throws_ok($$select enqueue('10000000-0000-0000-0000-000000000001', 'ingest', 'anything')$$,
  'P0001', 'not_found', 'made-up keys are refused, so nobody can fill the queue');
select throws_ok($$select enqueue('10000000-0000-0000-0000-000000000001', 'ingest', '20000000-0000-0000-0000-000000000002')$$,
  'P0001', 'not_found', 'a file that has not arrived is refused');
select throws_ok($$select enqueue('10000000-0000-0000-0000-000000000002', 'ingest', '20000000-0000-0000-0000-000000000001')$$,
  'P0001', 'not_found', 'a file of another project is refused');

select set_config('job.id', enqueue('10000000-0000-0000-0000-000000000001', 'ingest', '20000000-0000-0000-0000-000000000001')::text, true);
select is(enqueue('10000000-0000-0000-0000-000000000001', 'ingest', '20000000-0000-0000-0000-000000000001')::text,
  current_setting('job.id'), 'asking twice returns the same job');
select throws_ok('select * from jobs', '42501', null, 'the queue itself stays closed to users');

reset role;
select results_eq('select id::text, project_id::text, type, payload, status, attempts from jobs',
  $$values (current_setting('job.id'), '10000000-0000-0000-0000-000000000001', 'ingest',
    '{"media_id": "20000000-0000-0000-0000-000000000001"}'::jsonb, 'queued', 0)$$,
  'one job is queued, and it names the file');

update media_items set status = 'ingested' where filename = 'a.jpg';
update jobs set status = 'succeeded';
set local role authenticated;
select is(enqueue('10000000-0000-0000-0000-000000000001', 'ingest', '20000000-0000-0000-0000-000000000001')::text,
  current_setting('job.id'), 'asking again after the work is done is not an error');
reset role;
select is((select status from jobs), 'succeeded', 'finished work is not repeated');
update jobs set status = 'dead', attempts = 5, error = 'storage is down', finished_at = now();
set local role authenticated;
select is(enqueue('10000000-0000-0000-0000-000000000001', 'ingest', '20000000-0000-0000-0000-000000000001')::text,
  current_setting('job.id'), 'work that failed for good can be asked for again');
reset role;
select results_eq('select status, attempts, error, finished_at from jobs',
  $$values ('queued', 0, null::text, null::timestamptz)$$, 'and starts afresh');

update allowlist set status = 'revoked' where email = 'asha@example.test';
set local role authenticated;
select throws_ok($$select enqueue('10000000-0000-0000-0000-000000000001', 'ingest', '20000000-0000-0000-0000-000000000001')$$,
  'P0001', 'not_found', 'a removed user cannot queue work');

select * from finish();
rollback;
