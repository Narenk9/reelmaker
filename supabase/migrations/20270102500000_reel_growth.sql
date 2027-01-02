-- A reel that is shorter than a minute can get longer when the user puts in more files
-- (ADR-0037). So the page also needs the hits after its end, and which are downbeats.
create function public.reel_beats(version uuid) returns jsonb
language sql stable security definer set search_path = '' as $$
  select (select jsonb_build_object(
        'hits', coalesce(jsonb_agg(h -> 'time_s' order by n), '[]'),
        'downbeats', coalesce(jsonb_agg(h -> 'time_s' order by n)
          filter (where h ->> 'kind' = 'downbeat'), '[]'))
      from jsonb_array_elements(m.energy) with ordinality as hits (h, n)
      where (h ->> 'time_s')::numeric between (v.edl #>> '{music,start_s}')::numeric
        and (v.edl #>> '{music,start_s}')::numeric + 60.05) -- The page rounds to frames, as the worker does.
    from public.edit_versions v
    join public.audio_sources a on a.project_id = v.project_id
      and a.audio_key = v.edl #>> '{music,audio_key}' and a.status = 'analyzed'
    join public.music_analyses m on m.sha256 = a.sha256
    where v.id = version and public.is_project_owner(v.project_id)
$$;
revoke execute on function public.reel_beats(uuid) from public, anon;
grant execute on function public.reel_beats(uuid) to authenticated;
drop function public.reel_hits(uuid);

-- To show which files came after the reel. Unknown for those that are there already.
alter table public.media_items add column created_at timestamptz;
alter table public.media_items alter column created_at set default now();
