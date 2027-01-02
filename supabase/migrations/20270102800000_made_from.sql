-- What the last whole reel was made from: its song, files and their parts, as make_reel() sent
-- them to the worker. The page compares it with the choices now, and says what isn't in the
-- reel yet. Changes to single shots don't touch it.
-- Null for reels from before this, so the page says nothing about them.
alter table public.projects add column made_from jsonb;
