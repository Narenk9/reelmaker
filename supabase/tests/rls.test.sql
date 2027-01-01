begin;
create extension if not exists pgtap with schema extensions;
set search_path = public, extensions;
select no_plan();

-- Fixtures: Asha owns a project with one row in every project table. Bo is
-- another allow-listed user.
insert into auth.users (id, email) values
  ('00000000-0000-0000-0000-00000000000a', 'asha@example.test'),
  ('00000000-0000-0000-0000-00000000000b', 'bo@example.test');
insert into profiles (id, email) values
  ('00000000-0000-0000-0000-00000000000a', 'asha@example.test'),
  ('00000000-0000-0000-0000-00000000000b', 'bo@example.test')
  on conflict (id) do nothing;
insert into allowlist (email, status) values
  ('asha@example.test', 'active'), ('bo@example.test', 'revoked');
insert into projects (id, owner_id, title) values
  ('10000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-00000000000a', 'Trip');
insert into media_items (id, project_id, source, kind, filename, sha256) values
  ('20000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000001',
   'device', 'photo', 'a.jpg', 'abc');
insert into media_analyses (project_id, sha256) values
  ('10000000-0000-0000-0000-000000000001', 'abc');
insert into embeddings (media_id, embedding) values
  ('20000000-0000-0000-0000-000000000001', '[1,2,3]');
insert into people (project_id, label) values
  ('10000000-0000-0000-0000-000000000001', 'Person A');
insert into faces (media_id, bbox, embedding)
  select '20000000-0000-0000-0000-000000000001', '{}', array_fill(0.1::real, array[128])::vector;
insert into library_tracks (id, title, artist, source_url, license, license_snapshot_key, audio_key, sha256)
  values ('30000000-0000-0000-0000-000000000001', 'T', 'A', 'https://example.test', 'test', 'l', 'a', 's');
insert into audio_sources (project_id, kind, library_track_id) values
  ('10000000-0000-0000-0000-000000000001', 'library', '30000000-0000-0000-0000-000000000001');
insert into song_uploads (audio_key, project_id, title, filename, bytes) values
  ('k', '10000000-0000-0000-0000-000000000001', 'T', 'a.mp3', 1);
insert into director_notes (project_id, version, content) values
  ('10000000-0000-0000-0000-000000000001', 1, '{}');
insert into story_plans (project_id, version, content) values
  ('10000000-0000-0000-0000-000000000001', 1, '{}');
insert into edit_versions (id, project_id, version_no, edl, solver_version, seed, created_by) values
  ('40000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000001',
   1, '{}', 'test', 1, 'system');
insert into renders (id, edit_version_id, kind, variant, status) values
  ('50000000-0000-0000-0000-000000000001', '40000000-0000-0000-0000-000000000001',
   'preview', 'with_audio', 'ready');
insert into chat_messages (project_id, role, text) values
  ('10000000-0000-0000-0000-000000000001', 'user', 'hi');
insert into project_events (project_id, type) values
  ('10000000-0000-0000-0000-000000000001', 'progress');
insert into feedback (project_id, rating) values
  ('10000000-0000-0000-0000-000000000001', 1);

create temp table owned (name text);
insert into owned values ('projects'), ('media_items'), ('media_analyses'), ('embeddings'),
  ('people'), ('faces'), ('audio_sources'), ('song_uploads'), ('director_notes'), ('story_plans'),
  ('edit_versions'), ('renders'), ('chat_messages'), ('project_events'), ('feedback');
create temp table private (name text);
insert into private values ('allowlist'), ('music_analyses'), ('share_links'), ('segment_cache'),
  ('jobs'), ('cost_ledger'), ('audit_log'), ('app_settings'), ('dead_letters');
grant select on owned, private to authenticated, anon;

select is((select count(*)::int from pg_class c join pg_namespace n on n.oid = c.relnamespace
  where n.nspname = 'public' and c.relkind = 'r' and not c.relrowsecurity), 0,
  'every table has RLS enabled');
select is((select count(*)::int from pg_tables where schemaname = 'public'
    and tablename not in (select name from owned union select name from private)
    and tablename not in ('profiles', 'library_tracks')), 0,
  'every table is covered by this test');

set local role authenticated;

select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select results_eq(format('select count(*)::int from public.%I', name), array[1],
  'the project owner reads ' || name) from owned;
select results_eq('select count(*)::int from library_tracks', array[1],
  'an allow-listed user reads the library');

select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select is_empty(format('select 1 from public.%I', name),
  'another user cannot read ' || name) from owned;
select is_empty('select 1 from library_tracks', 'a revoked user cannot read the library');
select results_eq('select count(*)::int from profiles', array[1],
  'a member reads only their own profile');
select throws_ok(format('select 1 from public.%I', name), '42501', null,
  'clients cannot read ' || name) from private;

select throws_ok($$update profiles set role = 'owner'$$, '42501', null,
  'a member cannot make themselves owner');
select throws_ok('update profiles set quota_reels_month = 99', '42501', null,
  'a member cannot raise their quota');
select lives_ok($$update profiles set display_name = 'Bo'$$, 'a member can rename themselves');
select throws_ok($$insert into edit_versions (project_id, version_no, edl, solver_version, seed, created_by)
  values ('10000000-0000-0000-0000-000000000001', 2, '{}', 'x', 1, 'user')$$, '42501', null,
  'clients cannot write edit versions');

reset role;
set local role anon;
select throws_ok(format('select 1 from public.%I', name), '42501', null,
  'signed-out visitors cannot read ' || name) from (select name from owned union select name from private) t;
reset role;

select is((select display_name from profiles where email = 'asha@example.test'), null,
  'a member cannot rename someone else');
select throws_ok($$update edit_versions set edl = '{"changed":true}'$$, 'P0001', null,
  'edit versions are immutable');
select lives_ok($$delete from auth.users where id = '00000000-0000-0000-0000-00000000000a'$$,
  'deleting an account removes its data');
select is((select count(*)::int from projects), 0, 'no project survives account deletion');

select * from finish();
rollback;
