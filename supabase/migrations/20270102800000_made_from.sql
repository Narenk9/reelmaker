-- What the last whole reel was made from: its song, files and their parts, as make_reel() sent
-- them to the worker. The page compares it with the choices now, and says what isn't in the
-- reel yet. Changes to single shots don't touch it.
alter table public.projects add column made_from jsonb;

update public.projects p set made_from = (
  select jsonb_build_object('song', j.payload -> 'song', 'files', j.payload -> 'files',
      'parts', coalesce(j.payload -> 'parts', '{}'))
    from public.jobs j
    where j.project_id = p.id and j.type = 'reel' and j.status = 'succeeded'
      and not j.payload ? 'ops'
    order by j.finished_at desc limit 1)
  where p.current_version_id is not null;
