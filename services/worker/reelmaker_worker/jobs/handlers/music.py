"""Analyses the user's song and picks its best part. Safe to run twice."""

import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from psycopg import Connection
from psycopg.types.json import Jsonb

from reelmaker_worker.media.tools import BadFile
from reelmaker_worker.music.analyse import VERSION, analyse, load_audio
from reelmaker_worker.music.beats import SAMPLE_RATE
from reelmaker_worker.music.preview import make_preview, waveform
from reelmaker_worker.music.sections import possible_starts
from reelmaker_worker.storage import Storage


def analyse_song(audio_key: str, conn: Connection[Any], storage: Storage) -> None:
    waiting = conn.execute(
        "select 1 from audio_sources where audio_key = %s and status in ('uploaded', 'failed')",
        (audio_key,),
    ).fetchone()
    if not waiting:
        return  # Already done, or replaced by another song.

    try:
        sha256, window, preview_key = _prepare(audio_key, conn, storage)
    except BadFile as error:
        conn.execute(
            "update audio_sources set status = 'skipped', error = %s"
            " where audio_key = %s and status in ('uploaded', 'failed')",
            (str(error), audio_key),
        )
        return
    conn.execute(
        "update audio_sources set status = 'analyzed', error = null, sha256 = %s,"
        " window_start_s = %s, window_end_s = %s, preview_key = %s"
        " where audio_key = %s and status in ('uploaded', 'failed')",
        (sha256, window["start_s"], window["end_s"], preview_key, audio_key),
    )


def _prepare(
    audio_key: str, conn: Connection[Any], storage: Storage
) -> tuple[str, dict[str, float], str]:
    """Saves the analysis and a preview. Returns the song's checksum, its best part, and
    where the preview is."""
    with TemporaryDirectory() as name:
        song, preview = Path(name) / "song", Path(name) / "preview"
        storage.download(audio_key, song)
        sha256 = hashlib.sha256(song.read_bytes()).hexdigest()
        window = _saved_window(conn, sha256) or _analyse(song, sha256, conn)
        make_preview(song, preview)
        preview_key = f"{audio_key}.m4a"
        storage.upload(preview, preview_key, "audio/mp4")
    return sha256, window, preview_key


def _analyse(song: Path, sha256: str, conn: Connection[Any]) -> dict[str, float]:
    audio = load_audio(song)
    length = len(audio) / SAMPLE_RATE
    found = analyse(audio)
    windows = [w.model_dump() for w in found.windows]
    conn.execute(
        """
        insert into music_analyses
          (sha256, bpm, beats, downbeats, sections, energy, candidate_windows,
           length_s, starts, waveform, analyzer_versions)
        values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        on conflict (sha256) do update set bpm = excluded.bpm, beats = excluded.beats,
          downbeats = excluded.downbeats, sections = excluded.sections,
          energy = excluded.energy, candidate_windows = excluded.candidate_windows,
          length_s = excluded.length_s, starts = excluded.starts,
          waveform = excluded.waveform, analyzer_versions = excluded.analyzer_versions
        """,
        (
            *(sha256, found.bpm, Jsonb(found.beats), Jsonb(found.downbeats)),
            Jsonb(found.sections),
            Jsonb([h.model_dump() for h in found.hits]),
            *(Jsonb(windows), length),
            Jsonb(possible_starts(length, found.beats, found.downbeats)),
            *(Jsonb(waveform(audio)), VERSION),
        ),
    )
    return windows[0]


def _saved_window(conn: Connection[Any], sha256: str) -> dict[str, float] | None:
    row = conn.execute(
        "select candidate_windows -> 0 from music_analyses"
        " where sha256 = %s and analyzer_versions = %s",
        (sha256, VERSION),
    ).fetchone()
    return row[0] if row else None
