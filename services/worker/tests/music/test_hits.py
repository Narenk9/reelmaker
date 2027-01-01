import numpy as np
import pytest

from reelmaker_worker.music.hits import find_hits
from tests.music.make import SR


def click(audio: np.ndarray, at: float, loud: float = 1) -> None:
    noise = np.random.default_rng(3).standard_normal(1500) * np.exp(-np.arange(1500) / 200)
    audio[int(at * SR) : int(at * SR) + 1500] += (loud * 0.3 * noise).astype(np.float32)


def test_hits_are_the_beats_and_the_points_between() -> None:
    beats = [0.5 * n for n in range(20)]
    hits = find_hits(np.zeros(10 * SR, dtype=np.float32), beats, beats[::4])
    assert [h.time_s for h in hits] == [0.25 * n for n in range(39)]
    kinds = [h.kind for h in hits[:9]]
    assert kinds == [
        "downbeat",
        *["between", "beat"] * 3,
        "between",
        "downbeat",
    ]


def test_a_hit_moves_onto_a_strong_sound_nearby() -> None:
    audio = np.zeros(10 * SR, dtype=np.float32)
    for n in range(1, 19):
        click(audio, 0.5 * n + 0.03)
    hits = {round(h.time_s * 4) / 4: h for h in find_hits(audio, [0.5 * n for n in range(20)], [0])}
    assert hits[3.0].time_s == pytest.approx(3.03, abs=0.015)
    assert hits[3.0].strength > 1 > hits[3.25].strength
    assert hits[3.25].time_s == 3.25, "there is nothing to move to"


def test_bright_parts_are_marked() -> None:
    audio = np.zeros(20 * SR, dtype=np.float32)
    for n in range(40, 78):
        click(audio, n / 4)
    hits = find_hits(audio, [0.5 * n for n in range(40)], [0])
    brightness = {h.time_s: h.brightness for h in hits}
    assert brightness[2] == 0
    assert max(h.brightness for h in hits if h.time_s > 11) > 0.01


def test_a_break_in_the_beat_is_counted_on() -> None:
    beats = [0.5 * n for n in range(40) if not 10 < n < 17]
    times = [h.time_s for h in find_hits(np.zeros(20 * SR, dtype=np.float32), beats, [0])]
    assert max(np.diff(times)) < 0.3
    kinds = {h.time_s: h.kind for h in find_hits(np.zeros(20 * SR, dtype=np.float32), beats, [0])}
    assert (kinds[7.0], kinds[7.25]) == ("beat", "between")


def test_two_beats_on_the_same_sound_give_one_hit() -> None:
    audio = np.zeros(10 * SR, dtype=np.float32)
    click(audio, 5.04)
    beats = sorted([0.5 * n for n in range(20)] + [5.08])
    times = [h.time_s for h in find_hits(audio, beats, [0, 5])]
    assert min(np.diff(times)) >= 0.05
    assert {h.kind for h in find_hits(audio, beats, [0, 5]) if 4.9 < h.time_s < 5.1} == {"downbeat"}
