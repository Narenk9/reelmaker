begin;
create extension if not exists pgtap with schema extensions;
set search_path = public, extensions;
select no_plan();

insert into allowlist (email) values ('asha@example.test'), ('bo@example.test');
insert into auth.users (id, email, email_confirmed_at) values
  ('00000000-0000-0000-0000-00000000000a', 'asha@example.test', now()),
  ('00000000-0000-0000-0000-00000000000b', 'bo@example.test', now());
insert into projects (id, owner_id, title, last_activity_at) values
  ('10000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-00000000000a', 'Trip', now() - interval '3 days');

create function pg_temp.start(title text default 'Song', rights boolean default true,
  filename text default 'a.mp3', bytes bigint default 1000) returns text
language sql as $$
  select start_song('10000000-0000-0000-0000-000000000001', title, rights, filename, bytes) $$;

select is(has_function_privilege('anon', 'start_song(uuid, text, boolean, text, bigint)', 'execute'), false,
  'signed-out visitors cannot add a song');
select is(has_function_privilege('anon', 'finish_song(uuid, text)', 'execute'), false,
  'signed-out visitors cannot finish a song');

set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select throws_ok('select pg_temp.start()', 'P0001', 'not_found', 'another user cannot add a song');

select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select throws_ok('select pg_temp.start(rights => false)', 'P0001', 'rights_required', 'no song without the rights checkbox');
select throws_ok('select pg_temp.start(rights => null)', 'P0001', 'rights_required', 'an unclear answer is not a yes');
select throws_ok($$select pg_temp.start(title => '  ')$$, 'P0001', 'bad_title', 'no song without a title');
select throws_ok($$select pg_temp.start(title => repeat('x', 101))$$, 'P0001', 'bad_title', 'no endless titles');
select throws_ok('select pg_temp.start(bytes => 0)', 'P0001', 'empty', 'no empty files');
select throws_ok('select pg_temp.start(bytes => 52428801)', 'P0001', 'too_big', 'no files over 50 MB');
select is((select count(*)::int from song_uploads), 0, 'refused songs leave nothing behind');

select set_config('song.key', pg_temp.start(title => '  Blinding Lights '), true);
select matches(current_setting('song.key'), '^projects/10000000-0000-0000-0000-000000000001/audio/[0-9a-f-]{36}$',
  'the storage key is made by the server, inside the project');
select is(pg_temp.start(), current_setting('song.key'), 'trying the same file again continues it');
select isnt(pg_temp.start(filename => 'b.mp3'), current_setting('song.key'), 'another file gets its own place');
select is((select count(*)::int from audio_sources), 0, 'a song counts only once its file has arrived');
select throws_ok('select count(*) from audit_log', '42501', null, 'users cannot read the audit log');

create function pg_temp.finish(filename text default 'a.mp3') returns void language sql as $$
  select finish_song('10000000-0000-0000-0000-000000000001', pg_temp.start(filename => filename)) $$;

select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select is((select count(*)::int from song_uploads), 0, 'another user cannot see the upload');
select throws_ok($$select finish_song('10000000-0000-0000-0000-000000000001', current_setting('song.key'))$$,
  'P0001', 'not_found', 'another user cannot finish the song');

select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select throws_ok($$select finish_song('10000000-0000-0000-0000-000000000001', 'projects/x')$$,
  'P0001', 'not_found', 'only a started song can be finished');
select lives_ok($$select finish_song('10000000-0000-0000-0000-000000000001', current_setting('song.key'))$$,
  'the owner finishes the song');
select lives_ok($$select finish_song('10000000-0000-0000-0000-000000000001', current_setting('song.key'))$$,
  'finishing again changes nothing');
select results_eq('select kind, platform_song_title, status, audio_key, rights_ack_at is not null from audio_sources',
  $$values ('platform_sync', 'Song', 'uploaded', current_setting('song.key'), true)$$, 'it is now the project''s song');
select is((select last_activity_at from projects), now(), 'adding a song counts as activity');
select throws_ok($$update audio_sources set audio_key = 'x'$$, '42501', null, 'clients cannot change the song directly');
select throws_ok($$update song_uploads set bytes = 1$$, '42501', null, 'or an upload');

select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select is((select count(*)::int from audio_sources), 0, 'another user cannot see the song');
select throws_ok('select * from music_analyses', '42501', null, 'nobody reads analyses directly');

reset role;
select is((select count(*)::int from audit_log where action = 'song.rights_confirmed'
  and actor_id = '00000000-0000-0000-0000-00000000000a'
  and target = '10000000-0000-0000-0000-000000000001'), 2, 'each song''s confirmation is in the audit log');
select results_eq('select type, payload, status from jobs',
  $$select 'music', jsonb_build_object('audio_key', current_setting('song.key')), 'queued'$$, 'the analysis is queued');

update jobs set status = 'dead';
select results_eq('select status, error from audio_sources', $$values ('failed', 'gave_up')$$,
  'a song whose job gives up is failed');
update audio_sources set status = 'analyzed', error = null, sha256 = 'x', window_start_s = 1, window_end_s = 61,
  preview_key = 'p.m4a';
insert into music_analyses (sha256, length_s, starts, waveform, candidate_windows)
  values ('x', 100.5, '[1, 3.25, 40.5]', '[10, 100]', '[{"start_s": 3.25, "end_s": 63.25}]');

create function pg_temp.choose(start_s numeric, key text default current_setting('song.key')) returns void
language sql as $$ select choose_section('10000000-0000-0000-0000-000000000001', key, start_s) $$;
select is(has_function_privilege('anon', 'song_section(uuid)', 'execute'), false, 'signed-out visitors see no song parts');
select is(has_function_privilege('anon', 'choose_section(uuid, text, numeric)', 'execute'), false, 'or choose one');

set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', true);
select is(song_section('10000000-0000-0000-0000-000000000001'), null, 'another user cannot see the song parts');
select throws_ok('select pg_temp.choose(3.25)', 'P0001', 'not_found', 'or choose one');

select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select is(song_section('10000000-0000-0000-0000-000000000001') - 'key',
  '{"title": "Song", "start": 1, "preview": "p.m4a", "length": 100.5, "starts": [1, 3.25, 40.5],
    "waveform": [10, 100], "suggested": [3.25]}'::jsonb, 'the owner sees the choices');
select throws_ok('select pg_temp.choose(3)', 'P0001', 'not_found', 'the part must start on an offered beat');
select throws_ok('select pg_temp.choose(null)', 'P0001', 'not_found', 'and somewhere');
select throws_ok($$select pg_temp.choose(3.25, 'projects/old')$$, 'P0001', 'not_found', 'and be for the current song');
select lives_ok('select pg_temp.choose(3.25)', 'the owner chooses a part');
select results_eq('select window_start_s, window_end_s from audio_sources', 'values (3.25, 63.25)', 'of 60 seconds');
select pg_temp.choose(40.5);
select is((select window_end_s from audio_sources), 100.5, 'which ends with the song at the latest');
reset role;

set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', true);
select isnt(pg_temp.start(filename => 'c.mp3'), null, 'a replacement can be started');
select is((select status from audio_sources), 'analyzed', 'and the current song stays until it has arrived');
select lives_ok($$select pg_temp.finish('c.mp3')$$, 'then it takes over');
select results_eq('select status, error, sha256, window_start_s from audio_sources',
  $$values ('uploaded', null::text, null::text, null::numeric)$$, 'and starts afresh');
select is((select preview_key from audio_sources), null, 'without the old preview');

select * from finish();
rollback;
