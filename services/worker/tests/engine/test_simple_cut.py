import json
import os
from itertools import groupby, pairwise
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from reelmaker_worker.domain.edl import EDL, FPS, Moment
from reelmaker_worker.domain.music import Hit, MusicAnalysis, Window
from reelmaker_worker.engine.simple_cut import TooLittleMedia, simple_cut

GOLDEN = Path(__file__).parents[1] / "golden" / "simple_cut.json"
FRAME = 1 / FPS + 1e-4
LATE = 2.5 / FPS + 1e-4  # How far past the 60 s the last downbeat may be.


def lands_on(time: float, points: list[float]) -> bool:
    """Within a frame of one of the points. A reel of 60 s may stop just before one."""
    return any(abs(time - p) <= FRAME or (time == 60 and 0 < p - 60 <= LATE) for p in points)


def song(
    bpm: float = 120,
    start: float = 30,
    uneven: bool = False,
    lively: tuple[float, float] = (0, 0),
    strong: tuple[float, ...] = (),
) -> tuple[MusicAnalysis, Window]:
    """It is bright between the two `lively` times. Extra `strong` hits are given by time."""
    beats = [round(n * 60 / bpm, 2) for n in range(int(120 * bpm / 60))]
    downbeats = [b for n, b in enumerate(beats) if n % 12 in (0, 4, 6, 8)] if uneven else beats[::4]
    hits: list[Hit] = []
    for n in range(2 * len(beats) - 1):
        time = beats[n // 2] if n % 2 == 0 else round((beats[n // 2] + beats[n // 2 + 1]) / 2, 3)
        kind = "between" if n % 2 else "downbeat" if time in downbeats else "beat"
        loud = 3 if time in strong else -1
        bright = 1 if lively[0] <= time < lively[1] else 0
        hits.append(Hit(time_s=time, kind=kind, strength=loud, brightness=bright))
    first = next(d for d in downbeats if d >= start)
    window = Window(start_s=first, end_s=first + 60)
    music = MusicAnalysis(
        bpm=bpm, beats=beats, downbeats=downbeats, sections=[], hits=hits, windows=[window]
    )
    return music, window


def photos(count: int) -> list[Moment]:
    return [Moment(media_id=f"p{n}", kind="photo") for n in range(count)]


def video(name: str, seconds: float, start: float = 0) -> Moment:
    return Moment(media_id=name, kind="video", src_in=start, src_out=start + seconds)


def cut(moments: list[Moment], bpm: float = 120) -> EDL:
    return simple_cut(moments, *song(bpm), "song")


@st.composite
def media(draw: st.DrawFn) -> list[Moment]:
    lengths = draw(st.lists(st.one_of(st.none(), st.floats(0.05, 40)), min_size=1, max_size=90))
    return [
        Moment(media_id=f"m{n}", kind="photo") if s is None else video(f"m{n}", s, start=n / 7)
        for n, s in enumerate(lengths)
    ]


@settings(deadline=None, max_examples=150)
@given(
    moments=media(),
    bpm=st.floats(60, 190),
    uneven=st.booleans(),
    start=st.floats(0, 55),
    lively=st.tuples(st.floats(0, 120), st.floats(0, 120)),
    strong=st.lists(st.integers(0, 480), max_size=30),
)
def test_every_reel_keeps_the_rules(
    moments: list[Moment],
    bpm: float,
    uneven: bool,
    start: float,
    lively: tuple[float, float],
    strong: list[int],
) -> None:
    times = [h.time_s for h in song(bpm)[0].hits]
    loud = tuple(times[n % len(times)] for n in strong)
    music, window = song(bpm, start, uneven, lively, loud)
    try:
        edl = simple_cut(moments, music, window, "song")
    except TooLittleMedia:
        usable = [m for m in moments if m.kind == "photo" or m.src_out - m.src_in > 1.1]
        assert len(usable) < 4
        return
    assert edl == simple_cut(moments, music, window, "song"), "the same reel every time"

    hits = [h.time_s - window.start_s for h in music.hits]
    ends = [d - window.start_s for d in music.cut_points]
    assert lands_on(edl.duration, ends), "the reel ends on a downbeat"
    known = {m.media_id: (n, m) for n, m in enumerate(moments)}
    order = [known[slot.media_id][0] for slot in edl.slots]
    assert order == sorted(order), "in the order they were taken"
    for slot in edl.slots:
        assert lands_on(slot.end, hits), "cuts are on hits"
        assert 1 / 3 - 1e-4 <= slot.end - slot.start <= 2 + FRAME
    for media_id, group in groupby(edl.slots, key=lambda s: s.media_id):
        moment, shots = known[media_id][1], list(group)
        if moment.kind == "photo":
            assert len(shots) == 1, "no photo twice"
            assert shots[0].src_in == shots[0].src_out == 0
            continue
        assert shots[0].src_in >= moment.src_in - 1e-4
        assert shots[-1].src_out <= moment.src_out + 1e-4
        gaps = [b.src_in - a.src_out for a, b in pairwise(shots)]
        assert all(gap > 0.4 for gap in gaps), "the picture changes at every cut"


@pytest.mark.parametrize("bpm", [75, 91, 94, 120, 125, 128, 174])
def test_enough_media_fills_the_window(bpm: float) -> None:
    mixed = [video(f"v{n}", 8) if n % 4 == 0 else p for n, p in enumerate(photos(150))]
    edl = cut(mixed, bpm)
    assert edl.duration > 60 - 4 * 60 / bpm
    used = [s.media_id for s in edl.slots]
    assert used[0] == mixed[0].media_id
    assert used[-1] == mixed[-1].media_id
    assert len(set(used)) == len(used), "with so much media, no clip is needed twice"


def test_lively_parts_are_cut_faster() -> None:
    music, window = song(94, lively=(50, 70))
    edl = simple_cut(photos(150), music, window, "song")
    start = window.start_s
    calm = [s.end - s.start for s in edl.slots if start + s.start < 48]
    fast = [s.end - s.start for s in edl.slots if 51 < start + s.start < 68]
    assert sum(calm) / len(calm) > 1.6 * sum(fast) / len(fast)


def test_cuts_move_to_strong_hits_between_the_beats() -> None:
    off_beat = tuple(40.25 + n for n in range(10))
    edl = simple_cut(photos(100), *song(strong=off_beat), "song")
    missed = [t for t in off_beat if min(abs(s.end + 30 - t) for s in edl.slots) > FRAME]
    assert set(missed) <= {40.25, 49.25}, "all but perhaps the first or last"


def test_an_even_song_is_cut_evenly_on_the_beat() -> None:
    edl = cut(photos(100))
    half_bars = [s.end for s in edl.slots]
    assert all(end == round(end * 2) / 2 for end in half_bars)
    assert edl.duration == 60


def test_a_few_photos_make_a_shorter_reel() -> None:
    edl = cut(photos(8))
    assert 4 <= edl.duration <= 16
    assert edl.duration % 2 == 0, "it ends on a downbeat"
    assert edl.music.end_s == 30 + edl.duration
    assert len(edl.slots) >= 6


def test_long_clips_give_several_different_parts() -> None:
    edl = cut([photos(1)[0], video("long", 40), video("short", 1.5), photos(2)[1]])
    parts = [s for s in edl.slots if s.media_id == "long"]
    assert len(parts) >= 3
    assert all(b.src_in - a.src_out > 5 for a, b in pairwise(parts))


def test_the_middle_of_a_clip_is_used() -> None:
    edl = cut([video(f"v{n}", 24, start=10) for n in range(100)])
    slot = edl.slots[3]
    assert (slot.src_in + slot.src_out) / 2 == pytest.approx(22, abs=FRAME)


def test_videos_too_short_to_see_are_left_out() -> None:
    edl = cut([*photos(4), video("blink", 0.3), *photos(100)[4:]])
    assert "blink" not in [s.media_id for s in edl.slots]


def test_the_last_bar_is_not_lost_to_rounding() -> None:
    music, window = song(start=57)
    late = Window(start_s=window.start_s, end_s=window.end_s - 1e-9)
    assert simple_cut(photos(100), music, late, "song").duration == 60


@pytest.mark.parametrize("moments", [[], [video("blink", 0.3)]])
def test_nothing_usable_is_refused(moments: list[Moment]) -> None:
    with pytest.raises(TooLittleMedia):
        cut(moments)


def test_one_photo_is_enough_for_a_bar() -> None:
    assert cut(photos(1)).duration == 2


@pytest.mark.parametrize("bpm", [75, 94, 120])
def test_a_trip_of_short_clips_still_fills_the_reel(bpm: float) -> None:
    edl = cut([video(f"v{n}", 1) for n in range(120)], bpm)
    assert edl.duration > 60 - 4 * 60 / bpm


def test_a_big_trip_is_covered_from_start_to_end() -> None:
    trip = [video(f"{n}", 0.5) if n % 4 == 0 else photo for n, photo in enumerate(photos(300))]
    edl = cut(trip, 94)
    used = [int(s.media_id.strip("p")) for s in edl.slots]
    assert used[0] <= 2
    assert used[-1] == 299
    assert max(b - a for a, b in pairwise(used)) < 2 * 300 / len(used)


def test_a_break_in_the_beat_keeps_the_pace() -> None:
    music, window = song()
    beats = [b for b in music.beats if not 40 < b < 44]
    downbeats = [b for b in music.downbeats if b in beats]
    music = music.model_copy(update={"beats": beats, "downbeats": downbeats})
    edl = simple_cut(photos(100), music, window, "song")
    assert max(s.end - s.start for s in edl.slots) == pytest.approx(1, abs=1e-4)


def test_the_last_downbeat_may_have_moved_past_the_end() -> None:
    music, window = song()
    hits = [h.model_copy(update={"time_s": 90.03}) if h.time_s == 90 else h for h in music.hits]
    edl = simple_cut(photos(100), music.model_copy(update={"hits": hits}), window, "song")
    assert edl.duration == 60


def test_one_long_clip_and_some_blinks_still_make_a_reel() -> None:
    edl = cut([video("long", 5), video("blink1", 0.375), video("blink2", 0.375)], 60)
    assert edl.duration == 4


def cuts_of(edl: EDL) -> list[float]:
    return [round(s.end + edl.music.start_s, 2) for s in edl.slots]


def test_the_users_cuts_are_kept() -> None:
    tapped = [30.5, 31, 32.25, 33.5, 33.84, 35, 36.75]
    tapped += [38 + n for n in range(52)]
    edl = simple_cut(photos(100), *song(), "song", tapped)
    assert cuts_of(edl) == pytest.approx([*tapped, 90], abs=0.021)


def test_gaps_between_the_users_cuts_are_filled() -> None:
    edl = simple_cut(photos(100), *song(), "song", [31.1, 45.3, 60.2])
    made = cuts_of(edl)
    assert all(min(abs(c - t) for c in made) < 0.02 for t in (31.1, 45.3, 60.2))
    assert edl.duration == 60


@settings(deadline=None, max_examples=150)
@given(
    tapped=st.lists(st.floats(25, 95), max_size=180),
    bpm=st.floats(60, 190),
    count=st.integers(3, 200),
)
def test_any_taps_give_a_reel_that_keeps_the_rules(
    tapped: list[float], bpm: float, count: int
) -> None:
    music, window = song(bpm)
    edl = simple_cut(photos(count), music, window, "song", tapped)
    assert all(1 / 3 - 1e-4 <= s.end - s.start <= 2 + FRAME for s in edl.slots)
    assert lands_on(edl.duration, [d - window.start_s for d in music.downbeats])
    if count == 200:
        assert edl.duration > 60 - 4 * 60 / bpm - FRAME


def test_too_few_moments_still_keep_the_users_first_cuts() -> None:
    off_bar = [30.5 + n for n in range(60)]  # Beats 2 and 4, so never where a reel can end.
    edl = simple_cut(photos(30), *song(), "song", off_bar)
    assert edl.duration == 28
    assert cuts_of(edl)[:-1] == pytest.approx(off_bar[:28], abs=0.021)


@pytest.mark.parametrize("bpm", [60, 100, 120, 140])
@pytest.mark.parametrize("seconds", [0.7, 0.8, 1.1])
def test_taps_dont_shorten_a_trip_of_short_clips(bpm: float, seconds: float) -> None:
    clips = [video(f"v{n}", seconds) for n in range(200)]
    music, window = song(bpm)
    beats = [b for b in music.beats if window.start_s + 1 < b < window.end_s - 1]
    tapped = beats[::3]
    edl = simple_cut(clips, music, window, "song", tapped)
    assert edl.duration > 60 - 4 * 60 / bpm - FRAME
    kept = sum(min(abs(c - t) for c in cuts_of(edl)) < 0.02 for t in tapped)
    assert kept >= 0.9 * len(tapped)


def test_golden_reel() -> None:
    lengths = [None, None, 3.2, None, 12, 0.9, None, None, 1.4, 30, None, 2.1]
    moments = [
        Moment(media_id=f"m{n}", kind="photo") if s is None else video(f"m{n}", s)
        for n, s in enumerate(lengths)
    ]
    music, window = song(94, lively=(36, 42), strong=(33.511, 38.617))
    made = json.loads(simple_cut(moments, music, window, "song").model_dump_json())
    if os.environ.get("UPDATE_GOLDEN"):
        GOLDEN.write_text(json.dumps(made, indent=2) + "\n", encoding="utf-8", newline="\n")
    assert made == json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert EDL.model_validate(made).model_dump(mode="json") == made


@pytest.mark.parametrize(
    "change",
    [
        {"duration": 30},
        {"music": {"audio_key": "a", "start_s": 5, "end_s": 20}},
        {"slots": []},
        {"slots": [{"id": "s1", "media_id": "m", "start": 1, "end": 4, "src_in": 0, "src_out": 0}]},
        {"slots": [{"id": "s1", "media_id": "m", "start": 0, "end": 4, "src_in": 0, "src_out": 9}]},
    ],
)
def test_impossible_reels_are_refused(change: dict[str, object]) -> None:
    good = {
        "schema": "edl@1",
        "duration": 4,
        "music": {"audio_key": "a", "start_s": 5, "end_s": 9},
        "slots": [{"id": "s1", "media_id": "m", "start": 0, "end": 4, "src_in": 0, "src_out": 0}],
    }
    EDL.model_validate(good)
    with pytest.raises(ValidationError):
        EDL.model_validate(good | change)


@given(st.integers(80, 200), st.data())
@settings(max_examples=15, deadline=None)
def test_leaving_one_out_changes_only_its_place(count: int, data: st.DataObject) -> None:
    trip = photos(count)
    shown = [slot.media_id for slot in cut(trip).slots]
    gone = data.draw(st.sampled_from(shown))
    rest = [m for m in trip if m.media_id != gone]
    again = simple_cut(rest, *song(), "song", keep=set(shown) - {gone})
    now = {slot.media_id for slot in again.slots}
    assert set(shown) - {gone} <= now, "the other pictures stay"
    assert len(now) == len(set(shown)), "another picture fills the gap"
    assert again.duration == cut(trip).duration
