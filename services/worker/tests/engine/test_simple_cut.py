import json
import os
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from reelmaker_worker.domain.edl import EDL, FPS, Moment
from reelmaker_worker.domain.music import MusicAnalysis, Window
from reelmaker_worker.engine.simple_cut import TooLittleMedia, simple_cut

GOLDEN = Path(__file__).parents[1] / "golden" / "simple_cut.json"
FRAME = 1 / FPS + 1e-4


def song(
    bpm: float = 120, start: float = 30, uneven: bool = False, per_bar: int = 4
) -> tuple[MusicAnalysis, Window]:
    beats = [round(n * 60 / bpm, 2) for n in range(int(120 * bpm / 60))]
    downbeats = (
        [b for n, b in enumerate(beats) if n % 12 in (0, 4, 6, 8)] if uneven else beats[::per_bar]
    )
    first = next(d for d in downbeats if d >= start)
    window = Window(start_s=first, end_s=first + 60)
    return (
        MusicAnalysis(bpm=bpm, beats=beats, downbeats=downbeats, sections=[], windows=[window]),
        window,
    )


def photos(count: int) -> list[Moment]:
    return [Moment(media_id=f"p{n}", kind="photo") for n in range(count)]


def video(name: str, seconds: float, start: float = 0) -> Moment:
    return Moment(media_id=name, kind="video", src_in=start, src_out=start + seconds)


def cut(moments: list[Moment], bpm: float = 120) -> EDL:
    return simple_cut(moments, *song(bpm), "song")


@st.composite
def media(draw: st.DrawFn) -> list[Moment]:
    lengths = draw(st.lists(st.one_of(st.none(), st.floats(0.05, 40)), min_size=1, max_size=70))
    return [
        Moment(media_id=f"m{n}", kind="photo") if s is None else video(f"m{n}", s, start=n / 7)
        for n, s in enumerate(lengths)
    ]


@settings(deadline=None, max_examples=150)
@given(moments=media(), bpm=st.floats(60, 190), uneven=st.booleans(), start=st.floats(0, 55))
def test_every_reel_keeps_the_rules(
    moments: list[Moment], bpm: float, uneven: bool, start: float
) -> None:
    music, window = song(bpm, start, uneven)
    try:
        edl = simple_cut(moments, music, window, "song")
    except TooLittleMedia:
        assert len(moments) < 8 or all(m.kind == "video" for m in moments)
        return
    assert edl == simple_cut(moments, music, window, "song"), "the same reel every time"

    beats = [b - window.start_s for b in music.beats]
    for slot in edl.slots:
        assert min(abs(slot.end - b) for b in beats) <= FRAME, "cuts are on beats"
    ends = [d - window.start_s for d in music.cut_points]
    assert min(abs(edl.duration - d) for d in ends) <= FRAME, "the reel ends on a downbeat"

    known = {m.media_id: (n, m) for n, m in enumerate(moments)}
    order = [known[slot.media_id][0] for slot in edl.slots]
    assert order == sorted(set(order)), "in order, and nothing twice"
    for slot in edl.slots:
        moment, length = known[slot.media_id][1], slot.end - slot.start
        assert length >= 0.5 - 1e-4
        if moment.kind == "photo":
            assert length <= 2 + FRAME
            assert slot.src_in == slot.src_out == 0
        else:
            assert length <= 4 + 1e-4
            assert slot.src_in >= moment.src_in - 1e-4
            assert slot.src_out <= moment.src_out + 1e-4


@pytest.mark.parametrize("bpm", [75, 91, 94, 120, 125, 128, 174])
def test_enough_media_fills_the_window(bpm: float) -> None:
    mixed = [video(f"v{n}", 8) if n % 4 == 0 else p for n, p in enumerate(photos(100))]
    edl = cut(mixed, bpm)
    assert edl.duration > 60 - 4 * 60 / bpm
    used = [s.media_id for s in edl.slots]
    assert used[0] == mixed[0].media_id
    assert used[-1] == mixed[-1].media_id


def test_every_cut_is_on_a_downbeat_when_a_bar_suits_the_media() -> None:
    edl = cut(photos(40), 125)
    bar = 4 * 60 / 125
    assert all(abs(s.end / bar - round(s.end / bar)) * bar < 2 * FRAME for s in edl.slots)


def test_a_song_with_three_beats_in_a_bar() -> None:
    edl = simple_cut(photos(100), *song(per_bar=3), "song")
    assert {s.end - s.start for s in edl.slots} == {1.5}
    assert edl.duration == 60


@pytest.mark.parametrize("gap", [(30, 34), (50, 53.2)])
def test_a_break_in_the_beat_does_not_shorten_the_reel(gap: tuple[float, float]) -> None:
    music, window = song()
    beats = [b for b in music.beats if not gap[0] < b < gap[1]]
    music = music.model_copy(
        update={"beats": beats, "downbeats": [d for d in music.downbeats if d in beats]}
    )
    edl = simple_cut(photos(100), music, window, "song")
    assert edl.duration == 60
    assert all(s.end - s.start >= 1 for s in edl.slots)


def test_the_last_bar_is_not_lost_to_rounding() -> None:
    beats = [round(59.98 + n / 2, 2) for n in range(130)]
    window = Window(start_s=59.98, end_s=59.98 + 60)
    assert window.end_s - window.start_s < 60
    music = MusicAnalysis(bpm=120, beats=beats, downbeats=beats[::4], sections=[], windows=[])
    assert simple_cut(photos(60), music, window, "song").duration == 60


def test_photos_in_a_slow_song_take_half_a_bar() -> None:
    edl = cut(photos(80), 90)
    assert {round(s.end - s.start, 1) for s in edl.slots} == {1.3}


def test_a_few_photos_make_a_shorter_reel() -> None:
    edl = cut(photos(5))
    assert edl.duration == 10
    assert len(edl.slots) == 5
    assert (edl.music.start_s, edl.music.end_s) == (30, 40)


def test_few_photos_are_cut_on_strong_beats() -> None:
    edl = cut(photos(6), 94)
    half_bar = 2 * 60 / 94
    assert len(edl.slots) == 6
    assert all(abs(s.end / half_bar - round(s.end / half_bar)) < 0.05 for s in edl.slots)


def test_the_middle_of_a_long_video_is_used() -> None:
    edl = cut([video("v", 24, start=10)])
    (slot,) = edl.slots
    assert (slot.src_in, slot.src_out) == (20, 24)


def test_videos_too_short_to_see_are_left_out() -> None:
    edl = cut([photos(1)[0], video("blink", 0.3), video("v", 5)])
    assert [s.media_id for s in edl.slots] == ["p0", "v"]


@pytest.mark.parametrize("moments", [[], [video("blink", 0.3)]])
def test_nothing_usable_is_refused(moments: list[Moment]) -> None:
    with pytest.raises(TooLittleMedia):
        cut(moments)


def test_golden_reel() -> None:
    lengths = [None, None, 3.2, None, 12, 0.9, None, None, 1.4, 30, None, 2.1]
    moments = [
        Moment(media_id=f"m{n}", kind="photo") if s is None else video(f"m{n}", s)
        for n, s in enumerate(lengths)
    ]
    made = json.loads(cut(moments, 94).model_dump_json())
    if os.environ.get("UPDATE_GOLDEN"):
        GOLDEN.write_text(json.dumps(made, indent=2) + "\n", encoding="utf-8", newline="\n")
    assert made == json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert EDL.model_validate(made).model_dump(mode="json") == made


@pytest.mark.parametrize(
    "change",
    [
        {"duration": 3},
        {"music": {"audio_key": "a", "start_s": 5, "end_s": 20}},
        {"slots": []},
        {"slots": [{"id": "s1", "media_id": "m", "start": 1, "end": 2, "src_in": 0, "src_out": 0}]},
        {"slots": [{"id": "s1", "media_id": "m", "start": 0, "end": 2, "src_in": 0, "src_out": 3}]},
    ],
)
def test_impossible_reels_are_refused(change: dict[str, object]) -> None:
    good = cut(photos(1)).model_dump(mode="json")
    assert good["duration"] == 2
    EDL.model_validate(good)
    with pytest.raises(ValidationError):
        EDL.model_validate(good | change)
