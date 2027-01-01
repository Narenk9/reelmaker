-- The user chooses which part of the song the reel uses (ADR-0024).

alter table public.music_analyses
  add column length_s numeric,
  add column starts jsonb,    -- Where the part may start, in seconds
  add column waveform jsonb;  -- Loudness of each half second, 0 to 100
alter table public.audio_sources add column preview_key text;  -- Plays in every browser

-- What the screen needs to offer the choice. Null until the song is analysed.
create function public.song_section(project uuid) returns jsonb
language sql stable security definer set search_path = '' as $$
  select jsonb_build_object('key', a.audio_key, 'title', a.platform_song_title,
      'start', a.window_start_s, 'preview', a.preview_key, 'length', m.length_s,
      'starts', m.starts, 'waveform', m.waveform,
      'suggested', jsonb_path_query_array(m.candidate_windows, '$[*].start_s'))
    from public.audio_sources a join public.music_analyses m on m.sha256 = a.sha256
    where a.project_id = project and a.status = 'analyzed' and a.preview_key is not null
      and public.is_project_owner(project)
$$;

-- The key makes sure that the choice was made for this song, not for one it replaced.
create function public.choose_section(project uuid, key text, start_s numeric) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if not public.is_project_owner(project) then raise exception 'not_found'; end if;
  update public.audio_sources a
    set window_start_s = start_s, window_end_s = least(start_s + 60, m.length_s)
    from public.music_analyses m
    where a.project_id = project and a.audio_key = key and a.status = 'analyzed'
      and m.sha256 = a.sha256 and m.starts @> to_jsonb(start_s);
  if not found then raise exception 'not_found'; end if;
  update public.projects set last_activity_at = now() where id = project;
end $$;

revoke execute on function public.song_section(uuid), public.choose_section(uuid, text, numeric)
  from public, anon;
grant execute on function public.song_section(uuid), public.choose_section(uuid, text, numeric)
  to authenticated;

-- A new song has no preview yet.
create function public.forget_song_preview() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  new.preview_key = null;
  return new;
end $$;
revoke execute on function public.forget_song_preview() from public, anon, authenticated;
create trigger forget_song_preview before update of audio_key on public.audio_sources
  for each row when (new.audio_key is distinct from old.audio_key)
  execute function public.forget_song_preview();
