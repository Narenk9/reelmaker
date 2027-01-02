"""M1's cut: everything in the order it was taken, cut to the song. Pure and deterministic.

It first chooses when to cut, from the song alone, and then which moment goes where. It works
in whole frames, so that cuts and source ranges add up exactly.
"""

from bisect import bisect
from collections.abc import Collection, Sequence
from itertools import pairwise
from math import log2
from statistics import median, quantiles

from reelmaker_worker.domain.edl import EDL, FPS, MAX_REEL_S, Moment, MusicRef, Slot
from reelmaker_worker.domain.music import Hit, MusicAnalysis, Window

MIN_SLOT = FPS // 3  # At most 3 changes a second, for people with photosensitive epilepsy.
MAX_SLOT = 2 * FPS + 1  # 2 s. The extra frame is for rounding: a bar at 120 BPM is 2 s.
MAX_PARTS = 4  # Of one clip.
PART_GAP = FPS // 2  # Left out around each part, so that the picture really changes.

# Found by fitting 70 cuts that the owner tapped (ADR-0031).
SLOWEST_BEATS, SPEED_UP = 2, 1.2  # From every 2 beats to every 2 / 2^1.2 = 0.9 beats.
KIND_COST = {"downbeat": 0, "beat": 5, "between": 12}
STRENGTH_GAIN, PACE_COST = 6, 40
OFF_BEAT = {"kind": "between", "strength": 0.0}

KEEP_COST = 10_000_000  # More than any even spread could save.
MUCH_LONGER = 1.5  # A reel at another pace has to be this much longer to be preferred.


class TooLittleMedia(Exception):
    """Nothing can be placed so that the reel ends on a downbeat."""


def simple_cut(
    moments: Sequence[Moment],
    music: MusicAnalysis,
    window: Window,
    audio_key: str,
    user_cuts: Sequence[float] = (),
    keep: Collection[str] = (),
) -> EDL:
    """Keeps the cuts that the user tapped (seconds in the song), and adds its own only where
    those are too far apart.

    If there is too much media, it uses the files in `keep` first, and an even spread of the
    others. If there is too little, the reel is shorter but still ends on a downbeat (ADR-0029).
    """
    usable = [m for m in moments if _frames(m) >= MIN_SLOT]
    if not usable:
        raise TooLittleMedia
    best: tuple[float, list[int], list[int]] | None = None
    # If the song's own pace doesn't fill the window: shorter slots, for trips with only short
    # clips, or longer ones, for very few moments.
    typical = min(MAX_SLOT, int(median(map(_frames, usable))))
    for slower, longest in ((1, MAX_SLOT), (1, typical), (2, MAX_SLOT)):
        endings = _cut_times(music, window, user_cuts, slower, longest)
        for cuts in endings:
            shots = _share_out(usable, [b - a for a, b in pairwise(cuts)], keep)
            if shots is not None:
                if best is None or cuts[-1] > best[0]:
                    factor = MUCH_LONGER if best is None else 1
                    best = (cuts[-1] * factor, cuts, shots)
                break
        if best and endings and best[1] is endings[0]:
            break
    if best is None and user_cuts:  # Too few moments for even the first of those cuts.
        return simple_cut(moments, music, window, audio_key, keep=keep)
    if best is None:
        raise TooLittleMedia
    return _edl(usable, best[2], best[1], window, audio_key)


def _cut_times(
    music: MusicAnalysis,
    window: Window,
    user_cuts: Sequence[float],
    slower: float,
    longest: int,
) -> list[list[int]]:
    """The best cuts, in frames, for each downbeat the reel could end on. Longest reel first."""
    length = round(min(window.end_s - window.start_s, MAX_REEL_S) * FPS)
    # Downbeats, or all beats for a song whose bars are unreliable (ADR-0026).
    # Inside the reel even those downbeats help: without them, the tapped song matched less well.
    ends = {"downbeat"} if music.cut_points is music.downbeats else {"downbeat", "beat"}
    hits: list[Hit] = []
    frames = [0]
    for hit in music.hits:
        frame = round((hit.time_s - window.start_s) * FPS)
        if hit.kind in ends and length < frame <= length + 2:
            frame = length  # Its hit moved just past the end.
        # Half a slot, because the hit that starts the window may have moved a little.
        if max(frames[-1], MIN_SLOT // 2) < frame <= length:
            hits.append(hit)
            frames.append(frame)
    if not user_cuts:
        return _best_paths(music, window, hits, frames, ends, set(), slower, longest)

    wanted = sorted(round((t - window.start_s) * FPS) for t in user_cuts)
    found: list[list[int]] = []
    for last in range(len(hits), 0, -1):
        if hits[last - 1].kind in ends:
            room = _make_room(hits[:last], frames[: last + 1], wanted, longest)
            paths = _best_paths(music, window, *room[:2], ends, room[2], slower, longest)
            if paths and paths[0][-1] == frames[last]:
                found.append(paths[0])
    return found


def _best_paths(
    music: MusicAnalysis,
    window: Window,
    hits: list[Hit],
    frames: list[int],
    ends: set[str],
    fixed: set[int],
    slower: float,
    longest: int,
) -> list[list[int]]:
    """For each hit the reel could end on, the best way there that doesn't skip a fixed cut."""
    if len(hits) < 2:
        return []
    pace = [min(longest, slower * p) for p in _pace(music, window, hits, frames)]
    cost, came_from = [0.0], [0]
    for end, hit in enumerate(hits, 1):
        best = (float("inf"), 0)
        for start in range(end - 1, -1, -1):
            span = frames[end] - frames[start]
            if span > longest:
                break
            if span >= MIN_SLOT:
                off_pace = abs(log2(span / pace[start])) * span / (FPS * pace[start]) ** 0.5
                best = min(best, (cost[start] + PACE_COST * off_pace, start))
            if frames[start] in fixed:
                break
        here = KIND_COST[hit.kind] - STRENGTH_GAIN * min(2, hit.strength)
        cost.append(best[0] + here)
        came_from.append(best[1])

    found: list[list[int]] = []
    for end in range(len(hits), 0, -1):
        if hits[end - 1].kind in ends and cost[end] < float("inf"):
            path = [end]
            while path[-1]:
                path.append(came_from[path[-1]])
            found.append([frames[n] for n in reversed(path)])
    return found


def _make_room(
    hits: list[Hit], frames: list[int], wanted: list[int], longest: int
) -> tuple[list[Hit], list[int], set[int]]:
    """Puts the user's cuts among the hits, and removes the hits they make unnecessary.

    The last hit, where the reel ends, stays. The set has the user's cuts that fit.
    `frames` has one more item than `hits`: the start.
    """
    last = frames[-1]
    fixed = [0]
    for frame in wanted:
        if fixed[-1] + MIN_SLOT <= frame <= last - MIN_SLOT:
            fixed.append(frame)
    if len(fixed) == 1:
        return hits, frames, set()

    points = dict(zip(frames[1:], hits, strict=True))
    kept = {last: hits[-1]}
    for a, b in pairwise([*fixed, last]):
        if b - a > longest:
            inside = [f for f in points if a + MIN_SLOT <= f <= b - MIN_SLOT]
            kept |= {f: points[f] for f in inside}
            for c, d in pairwise([a, *inside, b]):  # For short clips, hits can be too far apart.
                parts = -(-(d - c) // longest)
                for n in range(1, parts if (d - c) // parts >= MIN_SLOT else 1):
                    kept[c + n * (d - c) // parts] = hits[0].model_copy(update=OFF_BEAT)
        if b != last:
            near = points[min(points, key=lambda f: abs(f - b))]
            kept[b] = points.get(b) or near.model_copy(update=OFF_BEAT)
    order = sorted(kept)
    return [kept[f] for f in order], [0, *order], set(fixed[1:])


def _pace(music: MusicAnalysis, window: Window, hits: list[Hit], frames: list[int]) -> list[float]:
    """How long a slot that starts at each cut should last: shorter where the song is bright."""
    levels = quantiles([h.brightness for h in hits], n=20)
    dull, bright = levels[2], levels[16]
    pace: list[float] = []
    for frame, hit in zip(frames, [hits[0], *hits], strict=True):
        at = bisect(music.beats, window.start_s + frame / FPS + 0.1)
        near = music.beats[max(0, at - 2) : at + 2]  # The tempo can change within a song.
        beat = median(b - a for a, b in pairwise(near)) if len(near) > 1 else 60 / music.bpm
        lively = (hit.brightness - dull) / (bright - dull) if bright > dull else 0
        beats = SLOWEST_BEATS * 2 ** (-SPEED_UP * min(1, max(0, lively)))
        pace.append(min(MAX_SLOT, max(0.4 * FPS, beats * beat * FPS)))
    return pace


def _frames(moment: Moment) -> int:
    if moment.kind == "photo":
        return MAX_SLOT
    return int((moment.src_out - moment.src_in) * FPS + 1e-6)


def _parts(moment: Moment) -> int:
    if moment.kind == "photo":
        return 1
    return max(1, min(MAX_PARTS, _frames(moment) // (MIN_SLOT + PART_GAP)))


def _share_out(
    moments: Sequence[Moment], lengths: list[int], keep: Collection[str]
) -> list[int] | None:
    """How many slots in a row each moment fills, or None if they can't fill them all.

    With few moments, it uses them all if it can, and takes extra parts from the longest clips.
    With more moments than slots, it spreads the choice evenly, with the first and the last.
    """
    starts = [0]
    for length in lengths:
        starts.append(starts[-1] + length)
    slots = len(lengths)
    step = (len(moments) - 1) / (slots - 1) if len(moments) > slots > 1 else None
    unused = float("inf")
    cost = [0.0] + [unused] * slots  # To fill the first n slots with the moments so far.
    choices: list[list[int]] = []
    for index, moment in enumerate(moments):
        available = _frames(moment)
        skip = KEEP_COST if moment.media_id in keep else 1000
        after = [c + skip for c in cost]
        choice = [0] * (slots + 1)
        for parts in range(1, _parts(moment) + 1):
            for end in range(parts, slots + 1):
                if cost[end - parts] == unused:
                    continue
                needed = starts[end] - starts[end - parts]
                if parts > 1:
                    needed += parts * PART_GAP
                if needed <= available:
                    total = cost[end - parts] + 10 * (parts - 1) * needed / available
                    if step:
                        total += (index - step * (end - 1)) ** 2
                    if total < after[end]:
                        after[end], choice[end] = total, parts
        cost = after
        choices.append(choice)
    if cost[slots] == unused:
        return None
    shots: list[int] = []
    left = slots
    for choice in reversed(choices):
        shots.append(choice[left])
        left -= choice[left]
    return shots[::-1]


def _edl(
    moments: Sequence[Moment], shots: list[int], cuts: list[int], window: Window, audio_key: str
) -> EDL:
    slots: list[Slot] = []
    for moment, parts in zip(moments, shots, strict=True):
        first = len(slots)
        # What isn't shown is spread evenly around the parts. People often start and stop
        # filming with a shaky hand, so the ends are left out.
        spare = _frames(moment) - (cuts[first + parts] - cuts[first])
        for part in range(parts):
            start, end = cuts[first + part], cuts[first + part + 1]
            src_in = src_out = 0.0
            if moment.kind == "video":
                skipped = spare * (2 * part + 1) // (2 * parts)
                src_in = moment.src_in + (skipped + start - cuts[first]) / FPS
                src_out = src_in + (end - start) / FPS
            slots.append(
                Slot(
                    id=f"s{len(slots) + 1}",
                    media_id=moment.media_id,
                    start=round(start / FPS, 6),
                    end=round(end / FPS, 6),
                    src_in=round(src_in, 6),
                    src_out=round(src_out, 6),
                )
            )
    duration = slots[-1].end
    song = MusicRef(
        audio_key=audio_key, start_s=window.start_s, end_s=round(window.start_s + duration, 6)
    )
    return EDL(schema="edl@1", duration=duration, music=song, slots=slots)
