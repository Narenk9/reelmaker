"""Where a cut would feel right, and how lively the song is there (ADR-0031)."""

from itertools import pairwise

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from reelmaker_worker.domain.music import Hit
from reelmaker_worker.music.beats import SAMPLE_RATE

SIZE, HOP = 1024, 256
RANK = {"between": 0, "beat": 1, "downbeat": 2}
REACH_S = 0.05  # How far a hit may move onto a strong onset.


def find_hits(audio: np.ndarray, beats: list[float], downbeats: list[float]) -> list[Hit]:
    """All beats and the points halfway between them.

    Where the beat drops out for a while, it is counted on at the song's tempo.
    """
    onset, bright = _listen(audio)
    times = (np.arange(len(onset)) * HOP + SIZE / 2) / SAMPLE_RATE
    onset = (onset - onset.mean()) / (onset.std() + 1e-9)
    beat = float(np.median(np.diff(beats)))
    strong_beats = set(downbeats)

    points = [(b, "downbeat" if b in strong_beats else "beat") for b in beats]
    for a, b in pairwise(beats):
        steps = 2 * max(1, round((b - a) / beat))
        points += [
            (a + n * (b - a) / steps, "between" if n % 2 else "beat") for n in range(1, steps)
        ]

    hits: list[Hit] = []
    for time, kind in sorted(points):
        near = slice(*np.searchsorted(times, (time - REACH_S, time + REACH_S)))
        strength = 0.0
        if near.start < near.stop:
            best = near.start + int(np.argmax(onset[near]))
            strength = float(onset[best])
            if strength > 1:
                time = float(times[best])
        ahead = slice(*np.searchsorted(times, (time - 0.3, time + 2)))
        lively = float(bright[ahead].mean()) if ahead.start < ahead.stop else 0.0
        hit = Hit.model_validate(
            {
                "time_s": round(time, 3),
                "kind": kind,
                "strength": round(strength, 2),
                "brightness": round(lively, 3),
            }
        )
        if hits and hit.time_s < hits[-1].time_s + REACH_S:  # Both moved onto the same sound.
            if RANK[kind] <= RANK[hits[-1].kind]:
                continue
            hits.pop()
        hits.append(hit)
    return hits


def _listen(audio: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each short frame: how much new sound starts, and how much of it is above 5 kHz."""
    frames = sliding_window_view(audio, SIZE)[::HOP]
    window = np.hanning(SIZE).astype(np.float32)
    high = np.fft.rfftfreq(SIZE, 1 / SAMPLE_RATE) > 5000
    onset, bright = np.zeros(len(frames)), np.zeros(len(frames))
    last: np.ndarray | None = None
    for start in range(0, len(frames), 2048):  # In pieces, to save memory on long songs.
        sound = np.abs(np.fft.rfft(frames[start : start + 2048] * window))
        level = np.log1p(100 * sound)
        before = np.vstack([level[:1] if last is None else last, level[:-1]])
        part = slice(start, start + len(sound))
        onset[part] = np.maximum(0, level - before).mean(1)
        bright[part] = np.log1p(sound[:, high]).mean(1)
        last = level[-1:]
    return onset, bright
