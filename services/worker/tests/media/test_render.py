"""The finished videos, checked with ffprobe on small generated files."""

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from reelmaker_worker.domain.edl import Crop
from reelmaker_worker.media.render import add_song, join, render_segment
from tests.media.make import ffmpeg, photo, video

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")
FRAMES = (17, 40, 10)
LENGTH = sum(FRAMES) / 30


def probe(path: Path, *args: str) -> dict[str, Any]:
    command = ["ffprobe", "-v", "error", "-of", "json", *args, str(path)]
    return json.loads(subprocess.run(command, check=True, capture_output=True).stdout)


def frame(path: Path, number: int) -> bytes:
    """One picture as 9 x 16 RGB pixels."""
    command = ["ffmpeg", "-v", "error", "-i", str(path), "-vf"]
    command += [f"select=eq(n\\,{number}),scale=9:16", "-frames:v", "1"]
    command += ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    return subprocess.run(command, check=True, capture_output=True).stdout


def packets(path: Path) -> str:
    """A fingerprint of the stored pictures."""
    command = ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v", "-c", "copy"]
    command += ["-f", "streamhash", "-"]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


def tone(path: Path, *, volume: str = "0dB", seconds: int = 20) -> Path:
    ffmpeg(
        "-f", "lavfi", "-i", f"anoisesrc=d={seconds}:c=pink:seed=1", "-af", f"volume={volume}", path
    )
    return path


def loudness(path: Path) -> tuple[float, float]:
    """In LUFS, and the highest peak in dB."""
    command = ["ffmpeg", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"]
    report = subprocess.run(command, capture_output=True, text=True, check=True).stderr
    summary = report[report.rindex("Summary") :]
    found = [re.search(rf"{name}:\s+(-?[\d.]+)", summary) for name in ("I", "Peak")]
    assert found[0] and found[1]
    return float(found[0][1]), float(found[1][1])


def reel(folder: Path) -> Path:
    upright = photo(folder / "a.jpg", size=(300, 400))
    clip = video(folder / "b.mp4", size="640x360", rate=60, seconds=3)
    sources = [(upright, "photo", 0), (clip, "video", 1.2), (upright, "photo", 0)]
    parts: list[Path] = []
    for n, ((source, kind, src_in), frames) in enumerate(zip(sources, FRAMES, strict=True)):
        parts.append(folder / f"{n}.mp4")
        render_segment(source, kind, src_in, frames, parts[-1])  # pyright: ignore[reportArgumentType]
    join(parts, folder / "reel.mp4")
    return folder / "reel.mp4"


def test_both_videos(tmp_path: Path) -> None:
    silent, full = reel(tmp_path), tmp_path / "full.mp4"
    add_song(silent, tone(tmp_path / "song.mp3"), 5, LENGTH, full)

    for path, streams in ((silent, ["video"]), (full, ["video", "audio"])):
        found = probe(path, "-show_streams", "-show_format", "-count_frames")
        assert [s["codec_type"] for s in found["streams"]] == streams
        picture = found["streams"][0]
        assert (picture["width"], picture["height"]) == (1080, 1920)
        assert (picture["codec_name"], picture["profile"]) == ("h264", "High")
        assert (picture["pix_fmt"], picture["color_space"]) == ("yuv420p", "bt709")
        assert picture["avg_frame_rate"] == "30/1"
        assert int(picture["nb_read_frames"]) == sum(FRAMES)
        assert float(found["format"]["duration"]) == pytest.approx(LENGTH, abs=1 / 30)
        data = path.read_bytes()
        assert data.index(b"moov") < data.index(b"mdat"), "it can play while it downloads"
    sound = probe(full, "-show_streams")["streams"][1]
    assert (sound["codec_name"], sound["channels"], sound["sample_rate"]) == ("aac", 2, "48000")
    assert packets(silent) == packets(full)


def test_cuts_are_on_the_exact_frame(tmp_path: Path) -> None:
    path = reel(tmp_path)
    found = probe(path, "-select_streams", "v", "-show_entries", "frame=pts_time")
    times = [float(f["pts_time"]) for f in found["frames"]]
    assert times == pytest.approx([n / 30 for n in range(sum(FRAMES))], abs=0.001)
    shots = [frame(path, n) for n in (0, 16, 17, 56, 57, 66)]
    assert shots[0] == pytest.approx(shots[1], abs=8)
    assert shots[1] != pytest.approx(shots[2], abs=8)
    assert shots[3] != pytest.approx(shots[4], abs=8)
    assert shots[0] == pytest.approx(shots[5], abs=8)


def test_the_centre_is_kept_with_its_colours(tmp_path: Path) -> None:
    render_segment(photo(tmp_path / "a.jpg", size=(1600, 900)), "photo", 0, 10, tmp_path / "a.mp4")
    row = frame(tmp_path / "a.mp4", 5)[8 * 27 : 9 * 27]
    assert list(row[:3]) == pytest.approx([254, 0, 0], abs=12)
    assert list(row[-3:]) == pytest.approx([0, 0, 254], abs=12)


def test_a_clip_that_ends_early_keeps_its_last_picture(tmp_path: Path) -> None:
    render_segment(video(tmp_path / "a.mp4", seconds=1), "video", 0.8, 20, tmp_path / "out.mp4")
    found = probe(tmp_path / "out.mp4", "-show_streams", "-count_frames")
    assert found["streams"][0]["nb_read_frames"] == "20"


def test_a_picture_that_starts_late_is_counted_from_its_start(tmp_path: Path) -> None:
    plain, late = video(tmp_path / "a.mp4", seconds=4, audio=False), tmp_path / "late.mp4"
    sound = ("-f", "lavfi", "-i", "sine=duration=5")
    ffmpeg(
        *sound, "-itsoffset", "1.5", "-i", plain, "-map", "1:v", "-map", "0:a", "-c:v", "copy", late
    )
    shots: list[bytes] = []
    for source in (plain, late):
        render_segment(source, "video", 1, 10, tmp_path / "out.mp4")
        shots.append(frame(tmp_path / "out.mp4", 0))
    assert shots[0] == pytest.approx(shots[1], abs=8)


@pytest.mark.parametrize("volume", ["0dB", "-25dB", "12dB"])
def test_every_song_is_equally_loud(tmp_path: Path, volume: str) -> None:
    part, silent, full = (tmp_path / f"{n}.mp4" for n in ("part", "silent", "full"))
    render_segment(photo(tmp_path / "a.jpg"), "photo", 0, 300, part)
    join([part], silent)
    add_song(silent, tone(tmp_path / "song.wav", volume=volume), 5, 10, full)
    level, peak = loudness(full)
    assert level == pytest.approx(-14, abs=1)
    assert peak < 0


def test_surround_sound_is_equally_loud(tmp_path: Path) -> None:
    silent, full = reel(tmp_path), tmp_path / "full.mp4"
    noise = "anoisesrc=d=20:c=pink:seed=1,pan=5.1|FC=c0|BL=c0|BR=c0"
    ffmpeg("-f", "lavfi", "-i", noise, tmp_path / "song.flac")
    add_song(silent, tmp_path / "song.flac", 5, LENGTH, full)
    assert loudness(full)[0] == pytest.approx(-14, abs=1)


def test_a_silent_song_stays_silent(tmp_path: Path) -> None:
    silent = reel(tmp_path)
    song = tmp_path / "song.wav"
    ffmpeg("-f", "lavfi", "-i", "anullsrc=d=10", song)
    add_song(silent, song, 2, LENGTH, tmp_path / "full.mp4")
    assert len(probe(tmp_path / "full.mp4", "-show_streams")["streams"]) == 2


def test_the_song_starts_where_the_part_does(tmp_path: Path) -> None:
    """A beep 1 s into the part, in an MP3 whose size per second varies."""
    song, silent = tmp_path / "song.mp3", reel(tmp_path)
    beep = "aevalsrc='if(between(t,8,8.1),sin(2000*PI*t),0.001*sin(200*PI*t))':d=20:s=44100"
    ffmpeg("-f", "lavfi", "-i", beep, "-q:a", "4", song)
    add_song(silent, song, 7, LENGTH, tmp_path / "full.mp4")
    command = ["ffmpeg", "-v", "error", "-i", str(tmp_path / "full.mp4"), "-vn", "-ac", "1"]
    command += ["-ar", "1000", "-f", "s16le", "-"]
    raw = subprocess.run(command, check=True, capture_output=True).stdout
    samples = memoryview(raw).cast("h")
    top = max(map(abs, samples))
    first = next(n for n, v in enumerate(samples) if abs(v) > top / 2)
    assert first / 1000 == pytest.approx(1, abs=0.02)


def colours(path: Path, number: int) -> list[str]:
    """Of the first and last pixel of the middle row."""
    row = frame(path, number)[8 * 27 : 9 * 27]
    return ["red" if pixel[0] > pixel[2] else "blue" for pixel in (row[:3], row[-3:])]


def test_the_crop_shows_what_it_is_told(tmp_path: Path) -> None:
    source, out = photo(tmp_path / "a.jpg", size=(1600, 900)), tmp_path / "a.mp4"
    for at, side in ((0.2, "red"), (0.8, "blue")):
        render_segment(source, "photo", 0, 10, out, Crop(start=at, end=at))
        assert colours(out, 0) == colours(out, 9) == [side, side]


def apart(a: bytes, b: bytes) -> float:
    """How different two pictures are on average, of 255."""
    return sum(abs(x - y) for x, y in zip(a, b, strict=True)) / len(a)


def test_a_moving_crop_starts_and_ends_where_it_should(tmp_path: Path) -> None:
    source, out = video(tmp_path / "a.mp4", size="640x360", seconds=2), tmp_path / "out.mp4"
    render_segment(source, "video", 0.5, 20, out, Crop(start=0.2, end=0.8))
    found = probe(out, "-show_streams", "-count_frames")["streams"][0]
    assert (found["width"], found["height"], found["nb_read_frames"]) == (1080, 1920, "20")
    for number, at in ((0, 0.2), (19, 0.8)):
        still = tmp_path / "still.mp4"
        render_segment(source, "video", 0.5, 20, still, Crop(start=at, end=at))
        assert apart(frame(out, number), frame(still, number)) < 4
    assert apart(frame(out, 0), frame(still, 0)) > 20
