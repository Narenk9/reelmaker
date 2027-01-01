"""From an audio file to an analysis, with the real beat model where it is installed."""

import shutil
from pathlib import Path

import numpy as np
import pytest

from reelmaker_worker.media.tools import BadFile
from reelmaker_worker.music.analyse import analyse, load_audio
from reelmaker_worker.music.beats import MODEL_PATH
from tests.media.make import video
from tests.music.make import save, song

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")
needs_model = pytest.mark.skipif(not MODEL_PATH.exists(), reason="the beat model is not installed")


@needs_model
@pytest.mark.parametrize("bpm", [90, 128])
def test_a_song_is_understood(tmp_path: Path, bpm: int) -> None:
    bar = 240 / bpm
    audio = song((10, 0.1, 110), (35, 1, 220), bpm=bpm)
    found = analyse(load_audio(save(audio, tmp_path / "a.mp3")))
    assert found.bpm == pytest.approx(bpm, rel=0.02)
    assert set(found.downbeats) <= set(found.beats)
    distance = [abs(d / bar - round(d / bar)) * bar for d in found.downbeats]
    assert np.median(distance) < 0.07
    assert found.windows[0].start_s == pytest.approx(10 * bar, abs=0.1), (
        "the quiet intro is skipped"
    )


@needs_model
def test_sound_without_a_beat_is_refused() -> None:
    with pytest.raises(BadFile, match="no_beat"):
        analyse(np.zeros(70 * 22050, dtype=np.float32))


@pytest.mark.parametrize("name", ["a.mp3", "a.m4a", "a.wav", "a.flac", "a.ogg", "a.aac"])
def test_common_audio_files_can_be_read(tmp_path: Path, name: str) -> None:
    audio = load_audio(save(song((31, 0.5, 110)), tmp_path / name))
    assert len(audio) / 22050 == pytest.approx(62.5, abs=0.2)


@pytest.mark.parametrize(("seconds", "problem"), [(59, "too_short"), (15 * 60 + 2, "too_long")])
def test_songs_of_the_wrong_length_are_refused(tmp_path: Path, seconds: int, problem: str) -> None:
    path = save(np.zeros(seconds * 22050, dtype=np.float32), tmp_path / "a.flac")
    with pytest.raises(BadFile, match=problem):
        load_audio(path)


def test_files_without_sound_are_refused(tmp_path: Path) -> None:
    (tmp_path / "a.mp3").write_text("just some text\n" * 500)
    playlist = tmp_path / "b.mp3"
    save(song((31, 0.5, 110)), tmp_path / "other.mp3")
    playlist.write_text("#EXTM3U\n#EXTINF:1,\nother.mp3\n#EXT-X-ENDLIST\n")
    for path in (tmp_path / "a.mp3", playlist, video(tmp_path / "c.mp4", audio=False)):
        with pytest.raises(BadFile, match="not_audio"):
            load_audio(path)
