import shutil
from pathlib import Path

import numpy as np
import pytest

from reelmaker_worker.media.tools import run
from reelmaker_worker.music.analyse import load_audio
from reelmaker_worker.music.preview import make_preview, waveform
from reelmaker_worker.music.sections import possible_starts
from tests.music.make import SR, save, song


def test_the_waveform_shows_how_loud_each_half_second_is() -> None:
    audio = np.repeat(np.array([0, 0.25, 0.5], dtype=np.float32), SR)
    assert waveform(audio) == [0, 0, 50, 50, 100, 100]
    assert waveform(np.zeros(SR, dtype=np.float32)) == [0, 0]


def test_a_part_never_runs_past_the_end_of_the_song() -> None:
    beats = [float(n) for n in range(100)]
    assert possible_starts(100, beats, beats[::4])[-1] == 40
    assert possible_starts(55, beats[3:], beats[3:]) == [3]
    assert possible_starts(52, beats[3:], beats[3:]) == []


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")
def test_the_preview_keeps_the_timing(tmp_path: Path) -> None:
    path = save(song((30, 0.05, 110), (40, 0.5, 220)), tmp_path / "a.mp3")
    make_preview(path, tmp_path / "out")
    original, copy = load_audio(path), load_audio(tmp_path / "out")
    assert len(copy) == pytest.approx(len(original), abs=0.1 * SR)
    found = [int(np.argmax(np.abs(a) > 0.3)) / SR for a in (original, copy)]
    assert found[0] == pytest.approx(found[1], abs=0.02)
    codec = run(
        *("ffprobe", "-show_entries", "stream=codec_name:format_tags=title", "-of", "csv=p=0"),
        tmp_path / "out",
        bad="x",
    )
    assert codec.split() == [b"aac"]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")
def test_a_damaged_song_keeps_the_timing_too(tmp_path: Path) -> None:
    path = save(song((30, 0.05, 110), (40, 0.5, 220)), tmp_path / "a.mp3")
    data = bytearray(path.read_bytes())
    data[200_000:232_000] = bytes(32_000)  # Before the loud part, which starts at 60 s.
    path.write_bytes(data)
    make_preview(path, tmp_path / "out")
    found = [int(np.argmax(np.abs(load_audio(p)) > 0.3)) / SR for p in (path, tmp_path / "out")]
    assert found[0] < 59.5, "the test has no gap"
    assert found[0] == pytest.approx(found[1], abs=0.03)
