begin;
create extension if not exists pgtap with schema extensions;
select plan(12);

insert into allowlist (email) values ('a@example.test'), ('b@example.test');
insert into auth.users (id, email, email_confirmed_at) values
  ('00000000-0000-0000-0000-00000000000a', 'a@example.test', now()),
  ('00000000-0000-0000-0000-00000000000b', 'b@example.test', now());
insert into projects (id, owner_id, title, status)
  values ('10000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-00000000000a', 'T', 'done');
insert into music_analyses (sha256, bpm, beats, downbeats, sections, energy, candidate_windows)
  values ('edit', 120, '[]', '[]', '[]', '[{"time_s":9.5},{"time_s":10},{"time_s":15.5,"kind":"downbeat"},{"time_s":69},{"time_s":71}]', '[]');
insert into audio_sources (project_id, kind, audio_key, sha256, status, window_start_s)
  values ('10000000-0000-0000-0000-000000000001', 'platform_sync', 'k', 'edit', 'analyzed', 30);
insert into edit_versions (id, project_id, version_no, edl, solver_version, seed, created_by)
  select ('30000000-0000-0000-0000-00000000000' || n)::uuid,
    '10000000-0000-0000-0000-000000000001', n, '{"music":{"audio_key":"k","start_s":10,"end_s":20}}', 's', 0, 'system'
  from generate_series(1, 2) n;
update projects set current_version_id = '30000000-0000-0000-0000-000000000002';

create function pg_temp.edit(version int, ops jsonb) returns void language sql as $$
  select edit_reel('10000000-0000-0000-0000-000000000001',
    ('30000000-0000-0000-0000-00000000000' || version)::uuid, ops) $$;
create function pg_temp.act_as(letter text) returns void language sql as $$
  select set_config('role', 'authenticated', true), set_config('request.jwt.claims',
    format('{"sub":"00000000-0000-0000-0000-00000000000%s","role":"authenticated"}', letter), true)
$$;

select is(has_function_privilege('anon', 'edit_reel(uuid,uuid,jsonb)', 'execute'), false,
  'a visitor cannot change reels');
select pg_temp.act_as('b');
select throws_ok($$select pg_temp.edit(2, '[1]')$$, 'P0001', 'not_found', 'nor can another user');
select is(reel_beats('30000000-0000-0000-0000-000000000002'), null, 'or see its hits');

select pg_temp.act_as('a');
select is(reel_beats('30000000-0000-0000-0000-000000000002'), '{"hits": [10, 15.5, 69], "downbeats": [15.5]}',
  'the hits are those of a minute from its start, also after another part was chosen');
select throws_ok($$select pg_temp.edit(1, '[1]')$$, 'P0001', 'reel_changed',
  'changes are for the reel that is shown now');
select throws_ok($$select pg_temp.edit(2, '[]')$$, 'P0001', 'bad_edit', 'there must be a change');
select throws_ok($$select pg_temp.edit(2, '{}')$$, 'P0001', 'bad_edit', 'in a list');
select pg_temp.edit(2, '[1]');
select is((select status from projects), 'exporting', 'the reel is made');
select throws_ok($$select pg_temp.edit(2, '[2]')$$, 'P0001', 'reel_changed', 'one at a time');
reset role;
select is((select payload ->> 'version' from jobs), '30000000-0000-0000-0000-000000000002',
  'from the version the user saw');

update projects set status = 'done';
update audio_sources set audio_key = 'other';
select pg_temp.act_as('a');
select throws_ok($$select pg_temp.edit(2, '[1]')$$, 'P0001', 'song_changed',
  'the song of the reel must still be there');
select is(reel_beats('30000000-0000-0000-0000-000000000002'), null, 'for its hits too');

select * from finish();
rollback;
