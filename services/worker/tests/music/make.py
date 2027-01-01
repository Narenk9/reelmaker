"""Makes simple songs: a beat with a marked first beat of each bar, and a chord that changes."""

import subprocess
from pathlib import Path

import numpy as np

SR = 22050


def song(*parts: tuple[int, float, float], bpm: float = 120) -> np.ndarray:
    """Each part is (bars, loudness 0..1, pitch of its chord in Hz). Bars have 4 beats."""
    rng = np.random.default_rng(1)
    beat = 60 / bpm
    bars = sum(part[0] for part in parts)
    audio = np.zeros(int((bars * 4 * beat + 0.5) * SR), dtype=np.float32)

    def put(at: float, sound: np.ndarray) -> None:
        start = int(at * SR)
        end = min(len(audio), start + len(sound))
        audio[start:end] += sound[: end - start].astype(np.float32)

    bar = 0
    for count, loudness, pitch in parts:
        for _ in range(count):
            start = bar * 4 * beat
            t = np.arange(int(4 * beat * SR)) / SR
            root = pitch * (1, 1.33, 1.5, 1.2)[bar % 4]
            chord = sum(np.sin(2 * np.pi * root * k * t) for k in (1, 1.25, 1.5))
            put(start, 0.08 * loudness * chord * np.exp(-t))
            for n in range(4):
                t = np.arange(int(0.25 * SR)) / SR
                kick = np.sin(2 * np.pi * (50 * t + 8 * (1 - np.exp(-t * 30)))) * np.exp(-t * 14)
                noise = rng.standard_normal(len(t)) * np.exp(-t * 30)
                put(start + n * beat, loudness * (0.6 if n in (0, 2) else 0.15) * kick)
                put(start + n * beat, loudness * (0.3 if n in (1, 3) else 0.05) * noise)
                put(start + (n + 0.5) * beat, loudness * 0.05 * noise)
            bar += 1
    return np.clip(audio, -1, 1)


def save(audio: np.ndarray, path: Path) -> Path:
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", path],
        input=audio.astype("<f4").tobytes(),
        check=True,
    )
    return path
