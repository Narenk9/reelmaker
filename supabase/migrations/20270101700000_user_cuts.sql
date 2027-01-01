-- The user can tap their own cuts while the song plays (ADR-0031).

alter table public.audio_sources add column user_cuts jsonb;  -- Seconds in the song. Null: automatic

-- What the screen needs for tapping. Null until the song is analysed.
create function public.song_hits(project uuid) returns jsonb
language sql stable security definer set search_path = '' as $$
  select jsonb_build_object('key', a.audio_key, 'title', a.platform_song_title,
      'preview', a.preview_key, 'start', a.window_start_s,
      -- The reel ends on a downbeat (ADR-0029). Without one near the end, the bars are
      -- unreliable, and it can end on any beat (ADR-0026).
      'end', (
        select coalesce(max((h ->> 'time_s')::numeric), a.window_end_s)
          from jsonb_array_elements(m.energy) h
          where h ->> 'kind' = 'downbeat'
            and (h ->> 'time_s')::numeric between a.window_end_s - 5 and a.window_end_s),
      'cuts', a.user_cuts, 'hits', (
        select coalesce(jsonb_agg(jsonb_build_array(h -> 'time_s', h -> 'strength') order by n), '[]')
          from jsonb_array_elements(m.energy) with ordinality as hits (h, n)
          where (h ->> 'time_s')::numeric between a.window_start_s and a.window_end_s))
    from public.audio_sources a join public.music_analyses m on m.sha256 = a.sha256
    where a.project_id = project and a.status = 'analyzed' and a.preview_key is not null
      and public.is_project_owner(project)
$$;

-- The key and the start make sure that the cuts were tapped to this part of this song.
create function public.choose_cuts(project uuid, key text, start_s numeric, cuts jsonb) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if not public.is_project_owner(project) then raise exception 'not_found'; end if;
  if cuts is not null then
    if jsonb_typeof(cuts) <> 'array' or jsonb_array_length(cuts) not between 1 and 180
        or exists (select 1 from jsonb_array_elements(cuts) c where jsonb_typeof(c) <> 'number')
      then raise exception 'bad_cuts'; end if;
    -- At most 3 a second, for people with photosensitive epilepsy.
    if exists (select 1 from (
        select c::numeric - lag(c::numeric) over (order by n) as gap
          from jsonb_array_elements(cuts) with ordinality as list (c, n)) gaps where gap < 0.33)
      then raise exception 'bad_cuts'; end if;
  end if;
  update public.audio_sources a set user_cuts = cuts
    where a.project_id = project and a.audio_key = key and a.status = 'analyzed'
      and a.window_start_s = start_s
      and (cuts is null or (cuts -> 0)::numeric > a.window_start_s
        and (cuts -> -1)::numeric < a.window_end_s);
  if not found then raise exception 'not_found'; end if;
  update public.projects set last_activity_at = now() where id = project;
end $$;

revoke execute on function public.song_hits(uuid),
  public.choose_cuts(uuid, text, numeric, jsonb) from public, anon;
grant execute on function public.song_hits(uuid),
  public.choose_cuts(uuid, text, numeric, jsonb) to authenticated;

-- Another song or another part needs new cuts.
create function public.forget_user_cuts() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  new.user_cuts = null;
  return new;
end $$;
revoke execute on function public.forget_user_cuts() from public, anon, authenticated;
create trigger forget_user_cuts before update of window_start_s on public.audio_sources
  for each row when (new.window_start_s is distinct from old.window_start_s)
  execute function public.forget_user_cuts();
