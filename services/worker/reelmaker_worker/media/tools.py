"""Runs ffmpeg and ffprobe on files from strangers."""

import subprocess
import time
from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryFile

TIME_LIMIT_S = 45 * 60.0  # For one step, such as converting a long video.


class BadFile(Exception):
    """The file itself is the problem, so trying again won't help. The message is a code."""


def run(tool: str, *args: str | Path, bad: str) -> bytes:
    """Returns what the tool printed. Raises BadFile(bad) if it can't use the file."""
    try:
        done = subprocess.run(
            [tool, "-v", "error", *map(str, args)],
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=TIME_LIMIT_S,
        )
    except subprocess.TimeoutExpired as error:
        raise BadFile("too_slow") from error
    _check(tool, done.returncode, done.stderr, bad)
    return done.stdout


def run_in_pieces(tool: str, *args: str | Path, size: int, bad: str) -> Iterator[bytes]:
    """Like run(), for more than fits in memory. Each piece has `size` bytes."""
    limit = time.monotonic() + TIME_LIMIT_S
    with (
        TemporaryFile() as errors,
        subprocess.Popen(
            [tool, "-v", "error", *map(str, args)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=errors,
        ) as process,
    ):
        assert process.stdout
        try:
            while len(piece := process.stdout.read(size)) == size:
                yield piece
                if time.monotonic() > limit:
                    raise BadFile("too_slow")
            process.wait()
        finally:
            process.kill()  # If nobody wants the rest.
        errors.seek(0)
        _check(tool, process.returncode, errors.read(), bad)


def _check(tool: str, code: int, errors: bytes, bad: str) -> None:
    if code == 0:
        return
    message = errors.decode(errors="replace")[-500:]
    # Killed, or the machine is full: our side, so the job should be tried again.
    if code < 0 or "No space left" in message or "Cannot allocate" in message:
        raise RuntimeError(f"{tool} was stopped: {code} {message}")
    raise BadFile(bad)
