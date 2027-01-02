"""The detector itself, on pictures without faces. Real faces were measured in SP3 and SP4."""

import shutil
from pathlib import Path

import pytest

from reelmaker_worker.analysis.faces import MODEL_PATH, find_faces
from reelmaker_worker.media.tools import BadFile, run_in_pieces
from tests.media.make import photo, video

pytestmark = pytest.mark.skipif(
    not (shutil.which("ffmpeg") and MODEL_PATH.exists()), reason="needs ffmpeg and the model"
)


def test_it_looks_four_times_a_second(tmp_path: Path) -> None:
    clip = video(tmp_path / "a.mp4", size="1920x1080", seconds=2)
    looks = find_faces(clip, "video", 1920, 1080)
    assert [look.time for look in looks] == [n / 4 for n in range(8)]
    assert all(look.faces == [] for look in looks)
    picture = photo(tmp_path / "a.jpg", size=(1600, 900))
    assert [(look.time, look.faces) for look in find_faces(picture, "photo", 1600, 900)] == [
        (0, [])
    ]


def test_a_broken_file_is_noticed(tmp_path: Path) -> None:
    (tmp_path / "a.mp4").write_bytes(b"nothing")
    with pytest.raises(BadFile):
        find_faces(tmp_path / "a.mp4", "video", 1920, 1080)


def test_pieces_can_be_left_unread() -> None:
    endless = run_in_pieces(
        *("ffmpeg", "-f", "lavfi", "-i", "testsrc2=size=64x64", "-f", "rawvideo", "-"),
        size=64,
        bad="broken",
    )
    assert len(next(endless)) == 64
    endless.close()  # pyright: ignore[reportAttributeAccessIssue]
