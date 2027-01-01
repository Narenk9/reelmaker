"""Where a song changes, and which part suits a reel. Tested by ear in SP2."""

from itertools import pairwise

import numpy as np

from reelmaker_worker.domain.music import Window, cut_points
from reelmaker_worker.music.beats import SAMPLE_RATE

WINDOW_S = 60.0
MIN_WINDOW_S = 50.0  # For a song of barely a minute.
MAX_WINDOWS = 5
MIN_APART_S = 12.0  # Windows closer together than this would feel the same.


def find_sections(audio: np.ndarray, downbeats: list[float]) -> list[float]:
    """Compares the sound of the bars before and after each downbeat, and keeps big changes."""
    size, around, min_bars = 16384, 4, 4
    edges = np.geomspace(40, 10000, 25) * size / SAMPLE_RATE
    bars: list[np.ndarray] = []
    for start, end in pairwise(downbeats):
        # Only the first `size` samples of a bar are used (0.7 s), as in SP2.
        samples = audio[int(start * SAMPLE_RATE) : int(end * SAMPLE_RATE)]
        spectrum = np.abs(np.fft.rfft(samples, size)) ** 2
        bands = [spectrum[int(a) : max(int(b), int(a) + 1)].mean() for a, b in pairwise(edges)]
        bars.append(np.log(np.array(bands) + 1e-9))
    count = len(bars)
    if count < 2 * min_bars:
        return []

    sound = np.array(bars)
    sound = (sound - sound.mean(0)) / (sound.std(0) + 1e-9)
    alike = -((sound[:, None] - sound[None]) ** 2).mean(-1)
    change = np.zeros(count)
    for i in range(2, count - 1):
        m = min(around, i, count - i)
        before, after = slice(i - m, i), slice(i, i + m)
        change[i] = (
            alike[before, before].mean()
            + alike[after, after].mean()
            - 2 * alike[before, after].mean()
        )
    picked: list[int] = []
    for i in np.argsort(-change):
        if change[i] <= change.mean() + 0.75 * change.std():
            break
        if all(abs(int(i) - other) >= min_bars for other in picked):
            picked.append(int(i))
    return sorted(downbeats[i] for i in picked)


def possible_starts(length: float, beats: list[float], downbeats: list[float]) -> list[float]:
    """Where a reel's part of the song may start. None if the beat starts too late to fill one."""
    starts = cut_points(beats, downbeats)
    if fitting := [s for s in starts if s + WINDOW_S <= length]:
        return fitting
    return starts[:1] if starts and length - starts[0] >= MIN_WINDOW_S else []


def best_windows(
    audio: np.ndarray, beats: list[float], downbeats: list[float], sections: list[float]
) -> list[Window]:
    """Up to 5 windows, best first. Loud parts that open strongly on a change score highest."""
    length = len(audio) / SAMPLE_RATE
    starts = possible_starts(length, beats, downbeats)
    if len(starts) == 1:
        return [Window(start_s=starts[0], end_s=min(starts[0] + WINDOW_S, length))]

    step = SAMPLE_RATE // 2
    halves = audio[: len(audio) // step * step].reshape(-1, step)
    level = 20 * np.log10(np.sqrt((halves**2).mean(1)) + 1e-6)
    loud = np.percentile(level, 80)

    def score(start: float) -> float:
        first = int(start * 2)
        overall = np.clip(level[first : first + int(WINDOW_S * 2)] - loud, -20, 0).mean()
        opens_on_change = min((abs(start - s) for s in sections), default=9) < 0.3
        ends_on_change = min(abs(start + WINDOW_S - s) for s in [*sections, length]) < 2.5
        weak_opening = max(0, loud - 6 - level[first : first + 8].mean())
        return float(overall + 2 * opens_on_change + ends_on_change - 0.5 * weak_opening)

    chosen: list[float] = []
    for start in sorted(starts, key=score, reverse=True):
        if all(abs(start - other) > MIN_APART_S for other in chosen):
            chosen.append(start)
        if len(chosen) == MAX_WINDOWS:
            break
    return [Window(start_s=start, end_s=start + WINDOW_S) for start in chosen]
