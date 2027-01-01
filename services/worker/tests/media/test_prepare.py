"""What ingest does to one file, without a database or storage."""

import json
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from reelmaker_worker.media.prepare import prepare
from reelmaker_worker.media.tools import BadFile
from tests.media.make import MARKERS, photo, video

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")

CAPTURED = datetime(2026, 12, 20, 13, 0, tzinfo=UTC)
HLG = (
    *("-c:v", "libx265", "-pix_fmt", "yuv420p10le", "-tag:v", "hvc1", "-x265-params"),
    "log-level=error:colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc",
)


def stream(path: Path) -> dict[str, Any]:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", path],
        capture_output=True,
        check=True,
    )
    return next(s for s in json.loads(out.stdout)["streams"] if s["codec_type"] == "video")


def assert_no_private_data(path: Path) -> None:
    data = path.read_bytes()
    assert [marker for marker in MARKERS if marker in data] == []


@pytest.mark.parametrize("name", ["a.jpg", "a.HEIC", "a.png", "a.webp"])
def test_every_photo_type_gets_a_clean_jpeg(tmp_path: Path, name: str) -> None:
    source = photo(tmp_path / name)
    assert any(marker in source.read_bytes() for marker in MARKERS)
    made = prepare(source, tmp_path)
    assert (made.kind, made.width, made.height) == ("photo", 400, 300)
    assert made.captured_at == CAPTURED
    for path in (made.proxy, made.thumb):
        assert Image.open(path).format == "JPEG"
        assert_no_private_data(path)


def test_a_photo_is_turned_upright_and_made_smaller(tmp_path: Path) -> None:
    made = prepare(photo(tmp_path / "a.jpg", size=(4000, 3000), orientation=6), tmp_path)
    assert (made.width, made.height) == (3000, 4000)
    with Image.open(made.proxy) as proxy, Image.open(made.thumb) as thumb:
        assert proxy.size == (1536, 2048)
        assert max(thumb.size) == 512
        top = proxy.convert("RGB").getpixel((768, 100))
    assert isinstance(top, tuple)
    assert top[0] > 200 > 60 > top[2], "the left side, red, is on top after turning"


def test_a_phone_jpeg_with_two_pictures_inside_works(tmp_path: Path) -> None:
    first, second = Image.new("RGB", (300, 200), "red"), Image.new("RGB", (30, 20), "blue")
    first.save(tmp_path / "a.jpg", format="MPO", save_all=True, append_images=[second])
    made = prepare(tmp_path / "a.jpg", tmp_path)
    assert (made.kind, made.width, made.height) == ("photo", 300, 200)


def test_a_16_bit_grey_photo_keeps_its_shades(tmp_path: Path) -> None:
    grey = Image.new("I;16", (200, 100), 0x8000)
    grey.save(tmp_path / "a.png")
    with Image.open(prepare(tmp_path / "a.png", tmp_path).proxy) as proxy:
        middle = proxy.getpixel((100, 50))
    assert isinstance(middle, tuple)
    assert middle[0] == pytest.approx(128, abs=3)


def test_a_video_gets_a_clean_standard_copy(tmp_path: Path) -> None:
    source = video(tmp_path / "a.mov")
    assert b"+15.5527" in source.read_bytes()
    made = prepare(source, tmp_path)
    assert (made.kind, made.width, made.height, made.hdr) == ("video", 320, 180, False)
    assert made.duration_s == pytest.approx(1, abs=0.1)
    assert made.fps == pytest.approx(30)
    assert made.captured_at == CAPTURED
    proxy = stream(made.proxy)
    assert (proxy["codec_name"], proxy["pix_fmt"], proxy["r_frame_rate"]) == (
        "h264",
        "yuv420p",
        "30/1",
    )
    for path in (made.proxy, made.thumb):
        assert_no_private_data(path)


def test_a_video_without_sound_works(tmp_path: Path) -> None:
    assert prepare(video(tmp_path / "a.mp4", audio=False), tmp_path).kind == "video"


def test_a_rotated_video_is_turned_upright(tmp_path: Path) -> None:
    made = prepare(video(tmp_path / "a.mov", rotate=90), tmp_path)
    assert (made.width, made.height) == (180, 320)
    proxy = stream(made.proxy)
    assert (proxy["width"], proxy["height"]) == (180, 320)
    assert "side_data_list" not in proxy
    with Image.open(made.thumb) as thumb:
        assert thumb.height > thumb.width


def test_a_stretched_video_gets_its_real_shape(tmp_path: Path) -> None:
    made = prepare(video(tmp_path / "a.mp4", size="240x180", filters="setsar=4/3"), tmp_path)
    assert (made.width, made.height) == (320, 180)
    proxy = stream(made.proxy)
    assert (proxy["width"], proxy["height"], proxy["sample_aspect_ratio"]) == (320, 180, "1:1")


def test_hdr_becomes_standard_colour(tmp_path: Path) -> None:
    made = prepare(video(tmp_path / "a.mov", encode=HLG), tmp_path)
    assert made.hdr
    proxy = stream(made.proxy)
    assert (proxy["pix_fmt"], proxy["color_transfer"]) == ("yuv420p", "bt709")


def test_a_changing_frame_rate_becomes_constant(tmp_path: Path) -> None:
    uneven = "select='lt(n,30)+not(mod(n,3))'"
    made = prepare(video(tmp_path / "a.mp4", seconds=2, filters=uneven), tmp_path)
    proxy = stream(made.proxy)
    assert proxy["r_frame_rate"] == proxy["avg_frame_rate"] == "30/1"
    assert int(proxy["nb_read_frames"]) == pytest.approx(60, abs=3)


@pytest.mark.parametrize(
    ("size", "rate", "expected"),
    [
        ("3840x2160", 30, (3414, 1920, "30/1")),  # Landscape 4K: tall enough for a full crop.
        ("2160x3840", 30, (1080, 1920, "30/1")),
        ("1920x1080", 60, (1920, 1080, "60/1")),  # Kept for slow motion.
        ("321x181", 24, (320, 180, "30/1")),  # Never enlarged, and always even.
    ],
)
def test_the_size_and_speed_of_the_copy(
    tmp_path: Path, size: str, rate: int, expected: tuple[int, int, str]
) -> None:
    encode = ("-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv444p")
    source = video(tmp_path / "a.mp4", size=size, rate=rate, seconds=0.2, encode=encode)
    made = prepare(source, tmp_path)
    proxy = stream(made.proxy)
    assert (proxy["width"], proxy["height"], proxy["r_frame_rate"]) == expected


def test_files_that_are_not_media_are_refused(tmp_path: Path) -> None:
    (tmp_path / "a.jpg").write_text("just some text")
    with pytest.raises(BadFile, match="not_media"):
        prepare(tmp_path / "a.jpg", tmp_path)


def test_a_playlist_cannot_pull_in_other_files(tmp_path: Path) -> None:
    video(tmp_path / "other.mp4")
    (tmp_path / "a.mp4").write_text("#EXTM3U\n#EXTINF:1,\nother.mp4\n#EXT-X-ENDLIST\n")
    with pytest.raises(BadFile, match="not_media"):
        prepare(tmp_path / "a.mp4", tmp_path)


@pytest.mark.parametrize("name", ["a.jpg", "a.mp4"])
def test_half_a_file_is_refused(tmp_path: Path, name: str) -> None:
    source = (photo if name.endswith("jpg") else video)(tmp_path / name)
    source.write_bytes(source.read_bytes()[: source.stat().st_size // 2])
    with pytest.raises(BadFile):
        prepare(source, tmp_path)


def test_sound_only_is_refused(tmp_path: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=1", tmp_path / "a.mp4"],
        check=True,
    )
    with pytest.raises(BadFile, match="not_media"):
        prepare(tmp_path / "a.mp4", tmp_path)


def test_a_conversion_that_takes_too_long_is_stopped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("reelmaker_worker.media.tools.TIME_LIMIT_S", 0.1)
    with pytest.raises(BadFile, match="too_slow"):
        prepare(video(tmp_path / "a.mp4", size="1920x1080", seconds=3), tmp_path)
