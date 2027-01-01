"""Turns one uploaded file into a working copy and a thumbnail, without private metadata.

Files come from strangers, so the type is decided by what is inside, never by the name.
"""

import io
import json
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from fractions import Fraction
from pathlib import Path
from typing import Any, Literal

from PIL import Image, ImageCms, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener  # pyright: ignore[reportUnknownVariableType]

register_heif_opener()
Image.MAX_IMAGE_PIXELS = 110_000_000  # Refuses over twice this. Phones go up to 200 megapixels.

PHOTO_FORMATS = ("JPEG", "HEIF", "PNG", "WEBP")
VIDEO_CODECS = {"h264", "hevc"}
HDR_TRANSFERS = {"smpte2084", "arib-std-b67"}
PHOTO_EDGE, THUMB_EDGE = 2048, 512
TIME_LIMIT_S = 45 * 60.0  # For converting one video.


class BadFile(Exception):
    """The file itself is the problem, so trying again won't help. The message is a code."""


@dataclass(frozen=True)
class Prepared:
    kind: Literal["photo", "video"]
    width: int  # As seen by a viewer, after any rotation.
    height: int
    captured_at: datetime | None
    proxy: Path
    thumb: Path
    duration_s: float | None = None
    fps: float | None = None
    hdr: bool = False


def prepare(source: Path, folder: Path) -> Prepared:
    """Writes the results into `folder`. Raises BadFile if the file can't be used."""
    try:
        image = Image.open(source, formats=PHOTO_FORMATS)
    except UnidentifiedImageError:
        return _video(source, folder)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        raise BadFile("broken") from error
    with image:
        return _photo(image, folder)


def _photo(image: Image.Image, folder: Path) -> Prepared:
    try:
        exif = image.getexif()
        captured_at = _photo_time(dict(exif.get_ifd(0x8769)))
        width, height = image.size
        if exif.get(0x0112, 1) in (5, 6, 7, 8):  # Stored on its side.
            width, height = height, width
        image.thumbnail((PHOTO_EDGE, PHOTO_EDGE))
        upright = _srgb(ImageOps.exif_transpose(image))
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        raise BadFile("broken") from error

    # A new picture holds only pixels. Saving the opened one can carry its comment along.
    clean = Image.new("RGB", upright.size, "white")
    clean.paste(upright, mask=upright.getchannel("A") if upright.mode == "RGBA" else None)
    proxy, thumb = folder / "proxy.jpg", folder / "thumb.jpg"
    clean.save(proxy, quality=90)
    clean.thumbnail((THUMB_EDGE, THUMB_EDGE))
    clean.save(thumb, quality=80)
    return Prepared("photo", width, height, captured_at, proxy, thumb)


def _srgb(image: Image.Image) -> Image.Image:
    """Phones often save wide colours, which look dull once their colour profile is gone."""
    if image.mode.startswith("I"):  # 16-bit grey, which `convert` would clip to white.
        image = image.convert("I").point(lambda value: value * (1 / 256)).convert("L")
    profile = image.info.get("icc_profile")
    image = image.convert("RGBA" if image.has_transparency_data else "RGB")
    if profile:
        try:
            wide = ImageCms.ImageCmsProfile(io.BytesIO(profile))
            ImageCms.profileToProfile(image, wide, ImageCms.createProfile("sRGB"), inPlace=True)
        except (ImageCms.PyCMSError, OSError, ValueError):
            pass  # A broken or unusual profile. The picture itself is fine.
    return image


def _photo_time(exif: dict[int, Any]) -> datetime | None:
    """Without a stated offset the clock time is taken as UTC."""
    taken, offset = exif.get(0x9003), exif.get(0x9011)
    try:
        time = datetime.strptime(str(taken).strip("\x00 "), "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None
    try:
        return datetime.strptime(f"{time:%Y%m%d%H%M%S}{str(offset).strip()}", "%Y%m%d%H%M%S%z")
    except ValueError:
        return time.replace(tzinfo=UTC)


def _video(source: Path, folder: Path) -> Prepared:
    # Only the MP4/MOV reader and only local files, so nothing inside can point elsewhere.
    read = ("-protocol_whitelist", "file", "-f", "mov")
    found = _run(
        "ffprobe", *read, "-show_streams", "-show_format", "-of", "json", source, bad="not_media"
    )
    info = json.loads(found)
    stream = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    if not stream or not stream.get("width"):
        raise BadFile("not_media")
    if stream.get("codec_name") not in VIDEO_CODECS:
        raise BadFile("unsupported")

    width, height = int(stream["width"]), int(stream["height"])
    # Some cameras store pixels that are wider than they are tall. `scale` and `setsar` undo that.
    pixel = _rate(stream.get("sample_aspect_ratio", "").replace(":", "/")) or 1
    width = round(width * pixel)
    turned = next((s["rotation"] for s in stream.get("side_data_list", []) if "rotation" in s), 0)
    if round(float(turned)) % 180:
        width, height = height, width
    fps = _rate(stream.get("avg_frame_rate")) or _rate(stream.get("r_frame_rate"))
    duration = float(stream.get("duration") or info["format"].get("duration") or 0)
    if not fps or duration <= 0:
        raise BadFile("broken")
    transfer = stream.get("color_transfer")
    hdr = transfer in HDR_TRANSFERS

    # Landscape clips stay taller, for a full-height 9:16 crop (ADR-0028).
    shrink = min(1, 1920 / height if width > height else 1080 / width)
    filters = [f"scale={_even(width * shrink)}:{_even(height * shrink)}", "setsar=1"]
    if hdr:
        filters += [
            f"setparams=color_primaries=bt2020:color_trc={transfer}:colorspace=bt2020nc",
            "zscale=t=linear:npl=203",
            "format=gbrpf32le",
            "zscale=p=bt709",
            "tonemap=hable:desat=0",
            "zscale=t=bt709:m=bt709:r=tv",
        ]
    filters += [f"fps={60 if fps >= 50 else 30}", "format=yuv420p"]

    proxy, thumb = folder / "proxy.mp4", folder / "thumb.jpg"
    _run(
        *("ffmpeg", "-y", "-xerror", *read, "-i", source),
        *("-map", "0:v:0", "-map", "0:a:0?", "-map_metadata", "-1", "-map_chapters", "-1"),
        *("-vf", ",".join(filters), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18"),
        *("-g", "30", "-c:a", "aac", "-ac", "2", "-ar", "48000", "-movflags", "+faststart", proxy),
        bad="broken",
    )  # fmt: skip
    _run(
        *("ffmpeg", "-y", "-ss", f"{min(1, duration / 2):.3f}", "-i", proxy, "-frames:v", "1"),
        *("-vf", f"scale={THUMB_EDGE}:{THUMB_EDGE}:force_original_aspect_ratio=decrease"),
        *("-update", "1", "-q:v", "4", thumb),
        bad="broken",
    )  # fmt: skip
    tags: dict[str, str] = info["format"].get("tags", {})
    return Prepared(
        *("video", width, height, _video_time(tags), proxy, thumb), duration, float(fps), hdr
    )


def _run(tool: str, *args: str | Path, bad: str) -> bytes:
    try:
        done = subprocess.run(
            [tool, "-v", "error", *map(str, args)],
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=TIME_LIMIT_S,
        )
    except subprocess.TimeoutExpired as error:
        raise BadFile("too_slow") from error
    if done.returncode == 0:
        return done.stdout
    message = done.stderr.decode(errors="replace")[-500:]
    # Killed, or the machine is full: our side, so the job should be tried again.
    if done.returncode < 0 or "No space left" in message or "Cannot allocate" in message:
        raise RuntimeError(f"{tool} was stopped: {done.returncode} {message}")
    raise BadFile(bad)


def _rate(text: str | None) -> Fraction | None:
    try:
        return Fraction(text or "0") or None
    except (ValueError, ZeroDivisionError):
        return None


def _even(number: float) -> int:
    return max(2, round(number / 2) * 2)


def _video_time(tags: dict[str, str]) -> datetime | None:
    for name in ("com.apple.quicktime.creationdate", "creation_time"):
        try:
            time = datetime.fromisoformat(tags.get(name, ""))
        except ValueError:
            continue
        if time.tzinfo and time.year >= 1990:  # Cameras without a clock write 1904 or 1970.
            return time
    return None
