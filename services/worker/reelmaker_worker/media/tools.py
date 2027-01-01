"""Runs ffmpeg and ffprobe on files from strangers."""

import subprocess
from pathlib import Path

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
    if done.returncode == 0:
        return done.stdout
    message = done.stderr.decode(errors="replace")[-500:]
    # Killed, or the machine is full: our side, so the job should be tried again.
    if done.returncode < 0 or "No space left" in message or "Cannot allocate" in message:
        raise RuntimeError(f"{tool} was stopped: {done.returncode} {message}")
    raise BadFile(bad)
