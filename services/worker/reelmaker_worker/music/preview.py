"""What the browser needs to show and play a song."""

from pathlib import Path

import numpy as np

from reelmaker_worker.media.tools import run
from reelmaker_worker.music.analyse import FORMATS
from reelmaker_worker.music.beats import SAMPLE_RATE

# A damaged song has gaps in its times. The analysis ignores them, so its copies must too.
IN_A_ROW = "asetpts=N/SR/TB"


def waveform(audio: np.ndarray) -> list[int]:
    """How loud each half second is, from 0 to 100 for the loudest."""
    step = SAMPLE_RATE // 2
    halves = audio[: len(audio) // step * step].reshape(-1, step)
    level = np.sqrt((halves**2).mean(1))
    return [round(float(v)) for v in 100 * level / (level.max() + 1e-9)]


def make_preview(song: Path, out: Path) -> None:
    """A copy that every browser can play, and can jump around in accurately."""
    run(
        *("ffmpeg", "-protocol_whitelist", "file,pipe", "-format_whitelist", FORMATS, "-i", song),
        *("-map", "0:a:0", "-map_metadata", "-1", "-af", IN_A_ROW, "-ac", "2", "-ar", "44100"),
        *("-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-f", "mp4", out),
        bad="not_audio",
    )  # fmt: skip
