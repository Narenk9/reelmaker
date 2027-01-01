"""Makes small test files that look like phone media. They carry a location on purpose."""

import io
import subprocess
from pathlib import Path

import pillow_heif
from PIL import Image

MARKERS = (b"+15.5527", b"SECRET", b"Exif", b"GPS", b"http://ns.adobe.com/xap")
GPS_IFD = {1: "N", 2: (15.0, 33.0, 9.7), 3: "E", 4: (73.0, 45.0, 6.1)}


def ffmpeg(*args: str | Path) -> None:
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, args)], check=True)


def photo(path: Path, *, size: tuple[int, int] = (400, 300), orientation: int = 1) -> Path:
    """Left half red, right half blue, before the orientation is applied."""
    image = Image.new("RGB", size, "red")
    image.paste("blue", (size[0] // 2, 0, size[0], size[1]))
    exif = Image.Exif()
    exif[0x0112] = orientation
    exif[0x010F] = "SECRET maker"
    exif.get_ifd(0x8769).update({0x9003: "2026:12:20 18:30:00", 0x9011: "+05:30"})
    exif.get_ifd(0x8825).update(GPS_IFD)
    if path.suffix.lower() == ".heic":
        pillow_heif.from_pillow(image).save(path, exif=exif.tobytes(), quality=90)
    elif path.suffix.lower() in {".jpg", ".jpeg"}:
        image.save(path, exif=exif, comment=b"SECRET comment", quality=95)
    else:
        image.save(path, exif=exif)
    return path


def video(
    path: Path,
    *,
    size: str = "320x180",
    rate: int = 30,
    seconds: float = 1,
    filters: str = "null",
    encode: tuple[str, ...] = ("-c:v", "libx264", "-pix_fmt", "yuv420p"),
    rotate: int = 0,
    audio: bool = True,
) -> Path:
    plain = path.with_name(f"plain-{path.name}")
    sound = ("-f", "lavfi", "-i", f"sine=duration={seconds}") if audio else ()
    ffmpeg(
        *("-f", "lavfi", "-i", f"testsrc2=size={size}:rate={rate}:duration={seconds}", *sound),
        *("-vf", filters, "-fps_mode", "vfr", *encode, plain),
    )  # fmt: skip
    ffmpeg(
        *("-display_rotation", str(rotate), "-i", plain, "-c", "copy"),
        *("-metadata", "location=+15.5527+073.7517/", "-metadata", "title=SECRET"),
        *("-metadata", "creation_time=2026-12-20T13:00:00Z", path),
    )  # fmt: skip
    plain.unlink()
    return path


def jpeg_size(data: bytes) -> tuple[int, int]:
    return Image.open(io.BytesIO(data)).size
