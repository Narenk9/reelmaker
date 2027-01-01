"""Sections and windows, with known beats so that no model is needed."""

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError

from reelmaker_worker.domain.music import MusicAnalysis, Window
from reelmaker_worker.music.sections import best_windows, find_sections
from tests.music.make import song


def grid(bars: int, bpm: float = 120) -> tuple[list[float], list[float]]:
    beats = [n * 60 / bpm for n in range(bars * 4)]
    return beats, beats[::4]


def test_a_section_change_is_found_on_its_downbeat() -> None:
    audio = song((16, 0.2, 110), (24, 1, 220))
    assert 32.0 in find_sections(audio, grid(40)[1])


def test_the_best_window_skips_a_quiet_intro() -> None:
    audio = song((16, 0.1, 110), (40, 1, 220))
    beats, downbeats = grid(56)
    windows = best_windows(audio, beats, downbeats, find_sections(audio, downbeats))
    assert windows[0] == Window(start_s=32, end_s=92)


def test_at_most_five_windows_that_differ_and_fit() -> None:
    audio = song(*[(16, 1 if n % 2 else 0.4, 110 * (1 + n % 3)) for n in range(8)])
    beats, downbeats = grid(128)
    windows = best_windows(audio, beats, downbeats, find_sections(audio, downbeats))
    starts = [w.start_s for w in windows]
    assert 2 <= len(windows) <= 5
    assert min(np.diff(sorted(starts))) > 12
    assert all(w.end_s <= len(audio) / 22050 for w in windows)


def test_a_song_of_barely_a_minute_still_gets_a_window() -> None:
    audio = song((30, 1, 110))  # 60.5 seconds.
    beats, _ = grid(30)
    late = [b + 0.9 for b in beats]
    windows = best_windows(audio, late, late[::4], [])
    assert windows[0].start_s == late[0]
    assert windows[0].end_s == pytest.approx(60.5)


def test_a_beat_that_starts_too_late_gives_no_window() -> None:
    beats = [40 + n * 0.5 for n in range(70)]  # Only 35 of the 75 seconds have a beat.
    assert best_windows(song((37, 1, 110)), beats, beats[::4], []) == []


def test_uneven_bars_fall_back_to_beats() -> None:
    beats = [n * 0.5 for n in range(300)]
    empty = {"sections": [], "hits": [], "windows": []}
    steady = MusicAnalysis(
        bpm=120, beats=beats, downbeats=beats[::4], sections=[], hits=[], windows=[]
    )
    assert steady.cut_points == steady.downbeats
    uneven = [b for n, b in enumerate(beats) if n % 12 in (0, 4, 6, 8)]
    shaky = MusicAnalysis(bpm=120, beats=beats, downbeats=uneven, **empty)
    assert shaky.cut_points == shaky.beats


@pytest.mark.parametrize(
    "change",
    [
        {"beats": [0, 1, 1]},
        {"beats": [0, 2, 1]},
        {"downbeats": [0.5]},
        {"sections": [0.5]},
        {"windows": [{"start_s": 0.5, "end_s": 60}]},
        {"windows": [{"start_s": 1, "end_s": 1}]},
    ],
)
def test_impossible_analyses_are_refused(change: dict[str, object]) -> None:
    good = {
        "bpm": 60,
        "beats": [0, 1, 2],
        "downbeats": [0],
        "sections": [],
        "hits": [],
        "windows": [],
    }
    MusicAnalysis.model_validate(good)
    with pytest.raises(ValidationError):
        MusicAnalysis.model_validate(good | change)


@given(
    bars=st.integers(min_value=31, max_value=60),
    levels=st.lists(st.floats(min_value=0, max_value=1), min_size=3, max_size=3),
)
def test_windows_always_start_on_a_downbeat(bars: int, levels: list[float]) -> None:
    audio = np.concatenate([np.full(len(p), lv) * p for p, lv in zip(
        np.array_split(np.random.default_rng(2).standard_normal(bars * 2 * 22050), 3), levels,
        strict=True)]).astype(np.float32)  # fmt: skip
    beats, downbeats = grid(bars)
    sections = find_sections(audio, downbeats)
    windows = best_windows(audio, beats, downbeats, sections)
    MusicAnalysis(
        bpm=120, beats=beats, downbeats=downbeats, sections=sections, hits=[], windows=windows
    )
    assert windows
    assert all(w.start_s in downbeats for w in windows)
