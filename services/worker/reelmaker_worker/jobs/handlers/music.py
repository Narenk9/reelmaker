"""Analyses the user's song and picks its best part. Safe to run twice."""

import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from psycopg import Connection
from psycopg.types.json import Jsonb

from reelmaker_worker.media.tools import BadFile
from reelmaker_worker.music.analyse import VERSION, analyse, load_audio
from reelmaker_worker.storage import Storage


def analyse_song(audio_key: str, conn: Connection[Any], storage: Storage) -> None:
    waiting = conn.execute(
        "select 1 from audio_sources where audio_key = %s and status in ('uploaded', 'failed')",
        (audio_key,),
    ).fetchone()
    if not waiting:
        return  # Already done, or replaced by another song.

    with TemporaryDirectory() as name:
        song = Path(name) / "song"
        storage.download(audio_key, song)
        sha256 = hashlib.sha256(song.read_bytes()).hexdigest()
        window = _saved_window(conn, sha256)
        if not window:
            try:
                found = analyse(load_audio(song))
            except BadFile as error:
                conn.execute(
                    "update audio_sources set status = 'skipped', error = %s"
                    " where audio_key = %s and status in ('uploaded', 'failed')",
                    (str(error), audio_key),
                )
                return
            windows = [w.model_dump() for w in found.windows]
            conn.execute(
                """
                insert into music_analyses
                  (sha256, bpm, beats, downbeats, sections, energy, candidate_windows,
                   analyzer_versions)
                values (%s, %s, %s, %s, %s, %s, %s, %s)
                on conflict (sha256) do update set bpm = excluded.bpm, beats = excluded.beats,
                  downbeats = excluded.downbeats, sections = excluded.sections,
                  energy = excluded.energy,
                  candidate_windows = excluded.candidate_windows,
                  analyzer_versions = excluded.analyzer_versions
                """,
                (
                    *(sha256, found.bpm, Jsonb(found.beats), Jsonb(found.downbeats)),
                    Jsonb(found.sections),
                    Jsonb([h.model_dump() for h in found.hits]),
                    *(Jsonb(windows), VERSION),
                ),
            )
            window = windows[0]

    conn.execute(
        "update audio_sources set status = 'analyzed', error = null, sha256 = %s,"
        " window_start_s = %s, window_end_s = %s"
        " where audio_key = %s and status in ('uploaded', 'failed')",
        (sha256, window["start_s"], window["end_s"], audio_key),
    )


def _saved_window(conn: Connection[Any], sha256: str) -> dict[str, float] | None:
    row = conn.execute(
        "select candidate_windows -> 0 from music_analyses"
        " where sha256 = %s and analyzer_versions = %s",
        (sha256, VERSION),
    ).fetchone()
    return row[0] if row else None
