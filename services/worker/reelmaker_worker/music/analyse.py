"""From a song file to its MusicAnalysis."""

from pathlib import Path

import numpy as np

from reelmaker_worker.domain.music import MusicAnalysis
from reelmaker_worker.media.tools import BadFile, run
from reelmaker_worker.music.beats import SAMPLE_RATE, find_beats
from reelmaker_worker.music.hits import find_hits
from reelmaker_worker.music.sections import best_windows, find_sections

# Change it whenever results can change.
VERSION = "beat_this-1.1.0-final0/sections-1/hits-1/waveform-1"
MIN_S, MAX_S = 60, 15 * 60
FORMATS = "mp3,aac,mov,wav,flac,ogg"


def load_audio(path: Path) -> np.ndarray:
    """The sound as one channel. Raises BadFile if it isn't a song of 1 to 15 minutes."""
    raw = run(
        *("ffmpeg", "-protocol_whitelist", "file,pipe", "-format_whitelist", FORMATS, "-i", path),
        *("-map", "0:a:0", "-t", str(MAX_S + 1), "-ac", "1", "-ar", str(SAMPLE_RATE)),
        *("-f", "f32le", "pipe:1"),
        bad="not_audio",
    )  # fmt: skip
    audio = np.frombuffer(raw, dtype="<f4")
    if len(audio) == 0:
        raise BadFile("not_audio")
    if len(audio) < MIN_S * SAMPLE_RATE:
        raise BadFile("too_short")
    if len(audio) > MAX_S * SAMPLE_RATE:
        raise BadFile("too_long")
    return audio


def analyse(audio: np.ndarray) -> MusicAnalysis:
    beats, downbeats = find_beats(audio)
    if len(beats) < 2:
        raise BadFile("no_beat")
    sections = find_sections(audio, downbeats)
    windows = best_windows(audio, beats, downbeats, sections)
    if not windows:
        raise BadFile("no_beat")
    return MusicAnalysis(
        bpm=60 / float(np.median(np.diff(beats))),
        beats=beats,
        downbeats=downbeats,
        sections=sections,
        hits=find_hits(audio, beats, downbeats),
        windows=windows,
    )
