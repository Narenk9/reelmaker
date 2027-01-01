"""Song in, best part out: the queue, the database and the analysis together."""

import shutil
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from reelmaker_worker.domain.music import MusicAnalysis, Window
from reelmaker_worker.jobs import runner
from reelmaker_worker.jobs.handlers import music
from reelmaker_worker.media.tools import BadFile
from tests.integration.conftest import OWNER, PROJECT, Db, MemoryStorage, as_user
from tests.music.make import save, song

COLUMNS = "status, error, window_start_s::float, window_end_s::float, sha256 is not null"


@pytest.fixture(autouse=True)
def analyses(db: Db, project: None, monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """Counts the analyses, and replaces the slow beat model."""
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg is not installed")
    runs: list[int] = []

    def quick(audio: np.ndarray) -> MusicAnalysis:
        runs.append(len(audio))
        beats = [n / 2 for n in range(200)]
        return MusicAnalysis(
            bpm=120,
            beats=beats,
            downbeats=beats[::4],
            sections=[10],
            hits=[],
            windows=[Window(start_s=10, end_s=70)],
        )

    monkeypatch.setattr(music, "analyse", quick)
    db.execute("delete from music_analyses")
    return runs


def upload(db: Db, storage: MemoryStorage, path: Path) -> str:
    """As the browser does: ask for a place, store the file, then say it is finished."""
    with as_user(db, OWNER):
        row = db.execute(
            "select start_song(%s, 'Song', true, %s, 1000)", (PROJECT, path.name)
        ).fetchone()
        assert row
        storage.files[row[0]] = path.read_bytes()
        db.execute("select finish_song(%s, %s)", (PROJECT, row[0]))
    return row[0]


def source(db: Db) -> tuple[object, ...] | None:
    return db.execute(f"select {COLUMNS} from audio_sources").fetchone()  # pyright: ignore[reportArgumentType, reportCallIssue]


def section(db: Db) -> dict[str, Any]:
    with as_user(db, OWNER):
        row = db.execute("select song_section(%s)", (PROJECT,)).fetchone()
    assert row
    return row[0]


def test_a_song_is_analysed_once_per_file(
    db: Db, storage: MemoryStorage, tmp_path: Path, analyses: list[int]
) -> None:
    path = save(song((40, 0.5, 110)), tmp_path / "a.mp3")
    key = upload(db, storage, path)
    assert runner.drain(db, storage, "w1") == 1
    assert source(db) == ("analyzed", None, 10, 70, True)
    saved = db.execute(
        "select bpm::float, downbeats->1, candidate_windows from music_analyses"
    ).fetchone()
    assert saved == (120, 2, [{"start_s": 10, "end_s": 70}])
    offered = section(db)
    assert offered["length"] == pytest.approx(80.5, abs=0.1)
    assert (offered["starts"][0], offered["starts"][-1]) == (0, 20)
    assert len(offered["waveform"]) == 161
    assert offered["preview"] == f"{key}.m4a"
    assert storage.files[f"{key}.m4a"][4:8] == b"ftyp"

    again = upload(db, storage, path.rename(tmp_path / "renamed.mp3"))
    runner.drain(db, storage, "w1")
    assert section(db)["preview"] == f"{again}.m4a"
    assert source(db) == ("analyzed", None, 10, 70, True)
    assert len(analyses) == 1, "the same song is not analysed twice"


def test_a_bad_song_is_skipped_with_a_reason(
    db: Db, storage: MemoryStorage, tmp_path: Path
) -> None:
    upload(db, storage, save(song((10, 0.5, 110)), tmp_path / "a.mp3"))
    runner.drain(db, storage, "w1")
    assert source(db) == ("skipped", "too_short", None, None, False)


def test_a_song_without_a_preview_is_skipped_too(
    db: Db, storage: MemoryStorage, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(song: Path, out: Path) -> None:
        raise BadFile("not_audio")

    monkeypatch.setattr(music, "make_preview", fail)
    upload(db, storage, save(song((40, 0.5, 110)), tmp_path / "a.mp3"))
    runner.drain(db, storage, "w1")
    assert source(db) == ("skipped", "not_audio", None, None, False)


def test_a_replaced_song_is_not_analysed(
    db: Db, storage: MemoryStorage, tmp_path: Path, analyses: list[int]
) -> None:
    upload(db, storage, save(song((40, 0.5, 110)), tmp_path / "a.mp3"))
    upload(db, storage, save(song((40, 0.5, 220)), tmp_path / "b.mp3"))
    assert runner.drain(db, storage, "w1") == 2
    assert source(db) == ("analyzed", None, 10, 70, True)
    assert len(analyses) == 1
