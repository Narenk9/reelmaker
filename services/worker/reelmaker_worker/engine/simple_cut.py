"""M1's cut: everything in the order it was taken, cut to the beat. Pure and deterministic.

It works in whole frames, so that cuts and source ranges add up exactly.
"""

from collections.abc import Sequence

from reelmaker_worker.domain.edl import EDL, FPS, MAX_REEL_S, Moment, MusicRef, Slot
from reelmaker_worker.domain.music import MusicAnalysis, Window, beats_per_bar

MIN_SLOT = FPS // 2
# The limits in EDIT_ENGINE §3. The extra frame is for rounding: a bar at 120 BPM is 2 s.
MAX_SLOT = {"photo": 2 * FPS + 1, "video": 4 * FPS}
COMFORT = {"photo": 2 * FPS + 1, "video": 3 * FPS}  # How long a slot is when there's a choice.

# What the cutter avoids, counted like frames away from a comfortable length.
MID_BAR, OFF_BEAT = 15, 45
SKIPPED = 10_000
SHORTER = 1.6  # For each frame. Enough to stretch videos, but not photos over weak beats.

# A cost, and the (moment, start beat, end beat) of each slot so far.
type Step = tuple[float, tuple[tuple[int, int, int], ...]]


class TooLittleMedia(Exception):
    """Nothing can be placed so that the reel ends on a downbeat."""


def simple_cut(
    moments: Sequence[Moment], music: MusicAnalysis, window: Window, audio_key: str
) -> EDL:
    """Cuts on beats, and on downbeats where the lengths allow it.

    If there is too much media, it uses an even spread. If there is too little, the reel is
    shorter but still ends on a downbeat (ADR-0029).
    """
    per_bar = beats_per_bar(music.beats, music.downbeats) or 4
    beats, costs = _grid(music, window, per_bar)
    last = max(b for b, cost in zip(beats, costs, strict=True) if not cost)
    beat = 60 * FPS / music.bpm
    usable = [m for m in moments if _longest(m) >= MIN_SLOT]

    placed: list[tuple[Moment, int, int]] = []
    bar = beat * per_bar
    total = 0.0
    count = 0
    while count < len(usable) and total < last - beat / 2:
        count += 1
        total = sum(_comfort(m, bar) for m in _spread(usable, count))
    while count <= len(usable):
        chosen = _spread(usable, count)
        placed = _place(chosen, beats, costs, bar)
        if (placed and placed[-1][2] == last) or count == len(usable):
            break
        count += 1
    if not placed:
        raise TooLittleMedia

    slots = [_slot(n, *spot) for n, spot in enumerate(placed, 1)]
    duration = slots[-1].end
    song = MusicRef(
        audio_key=audio_key, start_s=window.start_s, end_s=round(window.start_s + duration, 6)
    )
    return EDL(schema="edl@1", duration=duration, music=song, slots=slots)


def _grid(music: MusicAnalysis, window: Window, per_bar: int) -> tuple[list[int], list[int]]:
    """The beats in the window as frames from its start, and how much a cut there is avoided."""
    good = set(music.cut_points)  # All beats, for a song whose bars are unreliable (ADR-0026).
    length = round(min(window.end_s - window.start_s, MAX_REEL_S) * FPS)
    beat = 60 * FPS / music.bpm
    frames, costs = [0], [0]
    since = 0
    for t in music.beats:
        since = 0 if t in good else since + 1
        frame = round((t - window.start_s) * FPS)
        if frame <= frames[-1]:
            continue
        # Where the beat drops out for a while, it is counted on at the song's tempo.
        last, missing = frames[-1], round((frame - frames[-1]) / beat) - 1
        for n in range(1, missing + 1):
            frames.append(round(last + n * (frame - last) / (missing + 1)))
            costs.append(OFF_BEAT)
        frames.append(frame)
        costs.append(0 if since == 0 else MID_BAR if since * 2 == per_bar else OFF_BEAT)
    inside = sum(f <= length for f in frames)
    return frames[:inside], costs[:inside]


def _longest(moment: Moment) -> int:
    limit = MAX_SLOT[moment.kind]
    if moment.kind == "photo":
        return limit
    return min(limit, int((moment.src_out - moment.src_in) * FPS + 1e-6))


def _comfort(moment: Moment, bar: float) -> float:
    """A bar, or the biggest half, quarter... of it that suits the moment."""
    limit = min(COMFORT[moment.kind], _longest(moment))
    length = bar
    while length > limit:
        length /= 2
    return length


def _spread(moments: Sequence[Moment], count: int) -> list[Moment]:
    """`count` moments, evenly spread, with the first and the last."""
    if count == 1:
        return [moments[0]]
    last = len(moments) - 1
    return [moments[(n * last + (count - 1) // 2) // (count - 1)] for n in range(count)]


def _place(
    moments: Sequence[Moment], beats: list[int], costs: list[int], bar: float
) -> list[tuple[Moment, int, int]]:
    """Finds the best way to use these moments and end on a downbeat.

    best[b] is the lowest cost of reaching beat b with the moments so far, and how it was done.
    """
    best: dict[int, Step] = {0: (0, ())}
    for index, moment in enumerate(moments):
        longest, comfort = _longest(moment), _comfort(moment, bar)
        after: dict[int, Step] = {b: (cost + SKIPPED, way) for b, (cost, way) in best.items()}
        for start, (cost, way) in best.items():
            for end in range(start + 1, len(beats)):
                length = beats[end] - beats[start]
                if length > longest:
                    break
                if length < MIN_SLOT:
                    continue
                total = cost + abs(length - comfort) + costs[end]
                if end not in after or total < after[end][0]:
                    after[end] = (total, (*way, (index, start, end)))
        best = after
    ends = [b for b in best if b and not costs[b]]
    if not ends:
        return []
    end = min(ends, key=lambda b: best[b][0] - SHORTER * beats[b])
    return [(moments[i], beats[a], beats[b]) for i, a, b in best[end][1]]


def _slot(number: int, moment: Moment, start: int, end: int) -> Slot:
    src_in = src_out = 0.0
    if moment.kind == "video":
        # The middle: people often start and stop filming with a shaky hand.
        spare = (moment.src_out - moment.src_in) - (end - start) / FPS
        src_in = moment.src_in + max(0, int(spare / 2 * FPS)) / FPS
        src_out = src_in + (end - start) / FPS
    return Slot(
        id=f"s{number}",
        media_id=moment.media_id,
        start=round(start / FPS, 6),
        end=round(end / FPS, 6),
        src_in=round(src_in, 6),
        src_out=round(src_out, 6),
    )
