"""Makes the videos of a reel with ffmpeg (docs/MEDIA_PIPELINE.md §5).

Every segment is encoded in the same way, so they can be joined without encoding them again.
"""

import json
from pathlib import Path
from typing import Literal

from reelmaker_worker.domain.edl import FPS, Crop
from reelmaker_worker.media.tools import run
from reelmaker_worker.music.analyse import FORMATS
from reelmaker_worker.music.preview import IN_A_ROW

# Part of each segment's name in the cache. Change it whenever a segment would look different.
VERSION = "centre-crop-1"
WIDTH, HEIGHT = 1080, 1920
LOUDNESS, PEAK = -14, -1.5  # LUFS and dB
SILENCE = -70.0  # The lowest loudness that is reported.
FADE_IN_S, FADE_OUT_S = 0.02, 0.3  # Without them the song starts and stops with a click.


def render_segment(
    source: Path,
    kind: Literal["photo", "video"],
    src_in: float,
    frames: int,
    out: Path,
    crop: Crop | None = None,
) -> None:
    """One slot of the reel, without sound. `source` is a proxy."""
    matrix, late_s = ("auto", 0.0) if kind == "photo" else _facts(source)
    filters = (
        "setpts=PTS-STARTPTS",
        f"fps={FPS}",
        *_fit(crop, frames, f"in_color_matrix={matrix}:out_color_matrix=bt709:out_range=tv"),
        "setsar=1",
        "format=yuv420p",
        # If the clip is a moment shorter than it says, its last picture stays.
        "tpad=stop=-1:stop_mode=clone",
    )
    read = (
        ("-loop", "1", "-framerate", str(FPS))
        if kind == "photo"
        else ("-ss", f"{late_s + src_in:.4f}")
    )
    run(
        *("ffmpeg", "-y", *read, "-i", source, "-map", "0:v:0", "-map_metadata", "-1"),
        *("-vf", ",".join(filters), "-frames:v", str(frames)),
        *("-c:v", "libx264", "-profile:v", "high", "-preset", "veryfast", "-crf", "18"),
        *("-maxrate", "16M", "-bufsize", "32M", "-threads", "4", "-bf", "0"),
        *("-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"),
        *("-color_range", "tv", "-video_track_timescale", str(FPS * 1000), out),
        bad="render_failed",
    )  # fmt: skip


def join(segments: list[Path], out: Path) -> None:
    """The reel without sound."""
    listing = out.with_suffix(".txt")
    listing.write_text("".join(f"file '{path.resolve()}'\n" for path in segments))
    run(
        *("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy"),
        *("-movflags", "+faststart", out),
        bad="render_failed",
    )  # fmt: skip


def add_song(reel: Path, song: Path, start_s: float, duration: float, out: Path) -> None:
    """The same pictures, with the song from `start_s`."""
    # The song is read from its beginning: jumping into an MP3 can miss by a few frames, and the
    # cuts were timed on the whole song.
    part = (
        f"{IN_A_ROW},aformat=channel_layouts=stereo,atrim={start_s:.4f}:{start_s + duration:.4f},"
        "asetpts=PTS-STARTPTS,"
        f"afade=in:d={FADE_IN_S},afade=out:st={duration - FADE_OUT_S:.4f}:d={FADE_OUT_S}"
    )
    read = ("-protocol_whitelist", "file,pipe", "-format_whitelist", FORMATS, "-i", song)
    heard = _loudness(read, part)
    # One volume for the whole part keeps its loud and soft. The limiter only holds back peaks.
    gain = LOUDNESS - heard if heard > SILENCE else 0
    level = f"volume={gain:.2f}dB,alimiter=limit={PEAK}dB:level=false"
    run(
        *("ffmpeg", "-y", "-i", reel, *read, "-map", "0:v:0", "-map", "1:a:0"),
        *("-map_metadata", "-1", "-c:v", "copy"),
        *("-af", f"{part},{level}", "-ar", "48000"),
        *("-c:a", "aac", "-b:a", "320k", "-t", f"{duration:.4f}"),
        *("-movflags", "+faststart", out),
        bad="render_failed",
    )  # fmt: skip


def _loudness(read: tuple[str | Path, ...], part: str) -> float:
    """In LUFS, for the whole part."""
    report = run(
        *("ffmpeg", *read, "-map", "0:a:0", "-af"),
        f"{part},ebur128=metadata=1,ametadata=print:key=lavfi.r128.I:file=-",
        *("-f", "null", "-"),
        bad="render_failed",
    )  # fmt: skip
    return float(report.decode().rsplit("=", 1)[-1])


def _fit(crop: Crop | None, frames: int, colours: str) -> tuple[str, str]:
    """Cuts out what is shown, in the size of the reel."""
    size = f"'min(iw,ih*{WIDTH}/{HEIGHT})':'min(ih,iw*{HEIGHT}/{WIDTH})'"
    scale = f"flags=bicubic:{colours}"
    if not crop:
        return f"crop={size}", f"scale={WIDTH}:{HEIGHT}:{scale}"
    if crop.start == crop.end:
        place = f"'iw*{crop.start}-ow/2':'ih*{crop.start}-oh/2'"
        return f"crop={size}:{place}", f"scale={WIDTH}:{HEIGHT}:{scale}"
    # Enlarged first, because otherwise it would move in visible steps.
    centre = f"({crop.start}+{crop.end - crop.start:.4f}*min(1,n/{max(1, frames - 1)}))"
    return (
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase:{scale}",
        f"crop={WIDTH}:{HEIGHT}:'iw*{centre}-ow/2':'ih*{centre}-oh/2':exact=1",
    )


def _facts(source: Path) -> tuple[str, float]:
    """How a proxy stores its colours, and how long after its sound the picture starts.

    `src_in` counts from the first picture, but ffmpeg counts from the start of the file.
    """
    entries = "stream=color_space,start_time:format=start_time"
    found = json.loads(
        run(
            *("ffprobe", "-select_streams", "v:0", "-show_entries", entries, "-of", "json", source),
            bad="render_failed",
        )
    )
    picture = found["streams"][0]
    late_s = float(picture.get("start_time", 0)) - float(found["format"].get("start_time", 0))
    # Video that doesn't say is HD.
    known = picture.get("color_space", "unknown") != "unknown"
    return "auto" if known else "bt709", max(0.0, late_s)
