"""Fail if media, secret files or very large files are in git, now or in the history.

The repo is public, so a file added in one commit and deleted in the next is still leaked.
Keys pasted inside normal files are GitHub secret scanning's job, not this script's.
"""

import re
import subprocess
import sys
from pathlib import Path

# Files that look private but are meant to be public, such as an app icon. Add exact paths only.
ALLOWED: frozenset[str] = frozenset()

# ".mts" is left out: it is also a TypeScript extension. Camera clips are caught by content.
MEDIA = re.compile(
    r"\.(jpe?g|jfif|png|gif|webp|avif|hei[cf]|tiff?|bmp|dng|raw|cr2|nef|arw"
    r"|mp4|mov|m4v|avi|mkv|webm|3gp|m2ts|mpe?g|wmv|flv"
    r"|mp3|m4a|aac|amr|wav|flac|ogg|opus|wma|aiff?)$",
    re.IGNORECASE,
)
SECRET = re.compile(
    r"(^|/)(\.env(\.(?!example$)[^/]*)?|\.envrc|\.netrc|\.npmrc|\.pypirc|\.modal\.toml"
    r"|[^/]*\.(pem|key|p12|pfx|jks|keystore)|id_(rsa|dsa|ecdsa|ed25519)"
    r"|token\.json|[^/]*(credentials|client[-_]secret|service[-_]account)[^/]*\.json)$",
    re.IGNORECASE,
)
SIGNATURES = (
    *(b"\xff\xd8\xff", b"\x89PNG\r\n", b"GIF8", b"II*\0", b"MM\0*"),  # photos
    *(b"\x1aE\xdf\xa3", b"\0\0\x01\xba", b"\0\0\x01\xb3", b"0&\xb2u", b"FLV\x01"),  # video
    *(b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2", b"\xff\xf1", b"\xff\xf9"),  # MP3 and AAC
    *(b"fLaC", b"OggS", b"#!AMR"),  # other audio
)
MAX_BYTES = 5_000_000


def name_problem(path: str) -> str | None:
    if MEDIA.search(path):
        return "photo, video or audio file"
    if SECRET.search(path):
        return "file that usually holds secrets"
    return None


def content_problem(head: bytes, size: int) -> str | None:
    """Catch media saved under another name, from the first bytes of the file."""
    riff = head[:4] == b"RIFF" and head[8:12] in (b"WAVE", b"WEBP", b"AVI ")
    camera = len(head) > 196 and head[4] == 0x47 and head[196] == 0x47  # AVCHD clips
    if head.startswith(SIGNATURES) or head[4:8] == b"ftyp" or riff or camera:
        return "photo, video or audio saved under another name"
    if size > MAX_BYTES:
        return f"larger than {MAX_BYTES // 1_000_000} MB"
    return None


def git(root: Path, *args: str, stdin: bytes | None = None) -> bytes:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, input=stdin
    ).stdout


def names(raw: bytes) -> set[str]:
    return {p.strip("\n") for p in raw.decode("utf-8", "surrogateescape").split("\0")} - {""}


def history_blobs(root: Path) -> list[tuple[str, bytes, int]]:
    """Every version of every committed file: path, first bytes, size."""
    if not git(root, "rev-list", "--all", "--max-count=1"):
        return []
    listed = git(root, "rev-list", "--objects", "HEAD").split(b"\n")
    paths = dict(line.split(b" ", 1) for line in listed if b" " in line)
    raw = git(root, "cat-file", "--batch", stdin=b"\n".join(paths) + b"\n")
    blobs: list[tuple[str, bytes, int]] = []
    at = 0
    while at < len(raw):
        end = raw.index(b"\n", at)
        sha, kind, length = raw[at:end].split(b" ")
        size = int(length)
        if kind == b"blob":
            path = paths[sha].decode("utf-8", "surrogateescape")
            blobs.append((path, raw[end + 1 : end + 201], size))
        at = end + 1 + size + 1
    return blobs


def find_problems(root: Path) -> list[str]:
    tracked = names(git(root, "ls-files", "-z"))
    blobs = history_blobs(root)
    seen = set(tracked)
    if blobs:
        log = ("log", "-m", "--format=", "--name-only", "--diff-filter=ACMR", "-z", "HEAD")
        seen |= names(git(root, *log))
    problems = {path: why for path in seen if (why := name_problem(path))}
    for path in tracked:
        file = root / path
        if file.is_file() and not file.is_symlink():
            with file.open("rb") as f:
                blobs.append((path, f.read(200), file.stat().st_size))
    for path, head, size in blobs:
        if path not in problems and (why := content_problem(head, size)):
            problems[path] = why
    return [f"{path}: {why}" for path, why in sorted(problems.items()) if path not in ALLOWED]


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    if git(root, "rev-parse", "--is-shallow-repository").strip() == b"true":
        sys.exit("The full git history is needed to check it (fetch-depth: 0).")
    if found := find_problems(root):
        print("These files must not be in this public repo:", *found, sep="\n  ")
        sys.exit(
            "If they were committed, deleting them is not enough: they stay in the history. "
            "Don't merge; ask for help."
        )
    print("No media, secret files or very large files in the repo or its history.")
