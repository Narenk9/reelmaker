"""Applies the user's changes to a finished reel. Pure and deterministic.

The browser shows the same changes before they are made (apps/web/src/lib/shots.ts). Both are
tested with tests/golden/edit.json.
"""

from collections.abc import Collection, Mapping
from itertools import pairwise
from math import floor

from reelmaker_worker.domain.edit_ops import (
    EditOps,
    InsertSlot,
    MoveSlot,
    ReplaceSlot,
    ResizeSlot,
)
from reelmaker_worker.domain.edl import EDL, FPS, MAX_REEL_S, ROUNDING_S, Slot
from reelmaker_worker.engine.simple_cut import MAX_SLOT, MIN_SLOT


class BadEdit(Exception):
    """A change that doesn't fit this reel."""


def apply_edits(
    edl: EDL,
    ops: EditOps,
    lengths: Mapping[str, float | None],
    hits: Collection[float],
    downbeats: Collection[float] = (),
) -> EDL:
    """`lengths` has the seconds of each video, and None for a photo. `hits` are in the song, and
    `downbeats` are those on which a longer reel should end."""
    slots = list(edl.slots)
    allowed = {_frame(hit - edl.music.start_s) for hit in hits}
    endings = {_frame(hit - edl.music.start_s) for hit in downbeats}
    # Where each video should start. A move into a longer place may show it from earlier, but
    # the next move starts from this again.
    wanted = {slot.id: slot.src_in for slot in slots}
    for op in ops.root:
        if isinstance(op, InsertSlot):
            slots = _insert(slots, op, lengths, allowed, endings, wanted)
            _check(slots)
            continue
        at = next((n for n, slot in enumerate(slots) if slot.id == op.slot), None)
        if at is None:
            raise BadEdit(f"no slot {op.slot}")
        before = set(slots)
        if isinstance(op, ReplaceSlot):
            slots[at] = _replace(slots[at], op, lengths)
        elif isinstance(op, MoveSlot):
            slots = _move(slots, at, op, lengths, allowed, wanted)
        else:
            slots = _resize(slots, at, op, lengths, allowed)
        if not isinstance(op, MoveSlot):
            wanted |= {slot.id: slot.src_in for slot in slots if slot not in before}
        _check(slots)
    duration = slots[-1].end
    music = edl.music
    if duration != edl.duration:
        music = music.model_copy(update={"end_s": round(music.start_s + duration, 6)})
    return edl.model_copy(update={"slots": slots, "duration": duration, "music": music})


def _check(slots: list[Slot]) -> None:
    if any(a.media_id == b.media_id and not a.src_out for a, b in pairwise(slots)):
        raise BadEdit("the same photo twice in a row")


def _replace(slot: Slot, op: ReplaceSlot, lengths: Mapping[str, float | None]) -> Slot:
    if op.media_id not in lengths:
        raise BadEdit(f"no file {op.media_id}")
    return _show(slot, _frame(slot.start), _frame(slot.end), op.media_id, op.src_in, lengths)


def _resize(
    slots: list[Slot],
    at: int,
    op: ResizeSlot,
    lengths: Mapping[str, float | None],
    allowed: set[int],
) -> list[Slot]:
    """A longer slot starts the next one later, and removes those it covers. A shorter one
    starts the next one earlier."""
    slot, cut = slots[at], _frame(op.end)
    if cut not in allowed | {_frame(s.end) for s in slots} or cut > _frame(slots[-1].end):
        raise BadEdit("a cut must be on a hit")
    rest = [s for s in slots[at + 1 :] if _frame(s.end) > cut]
    if not rest and cut != _frame(slots[-1].end):
        raise BadEdit("the reel must keep its length")
    changed = [_show(slot, _frame(slot.start), cut, slot.media_id, slot.src_in, lengths)]
    if rest:
        late = (cut - _frame(rest[0].start)) / FPS
        src_in = max(0.0, rest[0].src_in + late) if rest[0].src_out else 0.0
        changed.append(_show(rest[0], cut, _frame(rest[0].end), rest[0].media_id, src_in, lengths))
    return [*slots[:at], *changed, *rest[1:]]


def _move(
    slots: list[Slot],
    at: int,
    op: MoveSlot,
    lengths: Mapping[str, float | None],
    allowed: set[int],
    wanted: Mapping[str, float],
) -> list[Slot]:
    others = [*slots[:at], *slots[at + 1 :]]
    to = _position(others, op.before)
    if to == at:
        raise BadEdit("no other place")
    order = [*others[:to], slots[at], *others[to:]]
    return _rearrange(slots, order, at, to, lengths, allowed, wanted)


def _insert(
    slots: list[Slot],
    op: InsertSlot,
    lengths: Mapping[str, float | None],
    allowed: set[int],
    endings: set[int],
    wanted: dict[str, float],
) -> list[Slot]:
    if op.media_id not in lengths or any(slot.id == op.slot for slot in slots):
        raise BadEdit("no such file, or the id is taken")
    wanted[op.slot] = op.src_in

    def new(place: Slot) -> Slot:
        end = min(place.end, place.start + MAX_SLOT / FPS)
        ids = {"id": op.slot, "media_id": op.media_id}
        return Slot(**ids, crop=None, start=place.start, end=end, src_in=0, src_out=0)

    if op.out is not None:
        at = _position(slots, op.out)
        others = [*slots[:at], *slots[at + 1 :]]
        to = at if op.before == op.out else _position(others, op.before)
        order = [*others[:to], new(slots[to]), *others[to:]]
        return _rearrange(slots, order, at, to, lengths, allowed, wanted)

    to = _position(slots, op.before)
    order = [new(slots[min(to, len(slots) - 1)]), *slots[to:]]
    cuts = [*(_frame(s.start) for s in slots[to:]), _frame(slots[-1].end)]
    for end in _ends(cuts[-1], allowed, endings):
        try:
            return _arrange(slots[:to], order, [], [*cuts, end], lengths, allowed, wanted)
        except BadEdit:
            pass
    raise BadEdit("the reel is full, or it doesn't fit")


def _ends(reel_end: int, allowed: set[int], endings: set[int]) -> list[int]:
    """Where the reel could end with one more shot, best first: the latest downbeat, or else the
    latest hit, but only if another file can still bring it to a downbeat. Some songs have none."""
    limit = int(MAX_REEL_S * FPS)
    last = max((hit for hit in endings if hit <= limit), default=0)
    ends = [
        hit
        for hit in allowed
        if reel_end + MIN_SLOT <= hit <= min(reel_end + MAX_SLOT, limit)
        and (not endings or hit in endings or hit + MIN_SLOT <= last)
    ]
    return sorted(ends, key=lambda hit: (hit in endings, hit), reverse=True)


def _rearrange(
    slots: list[Slot],
    order: list[Slot],
    at: int,
    to: int,
    lengths: Mapping[str, float | None],
    allowed: set[int],
    wanted: Mapping[str, float],
) -> list[Slot]:
    """Shows `order` in the places of `slots`. They differ only between `at` and `to`."""
    first, last = min(at, to), max(at, to) + 1
    cuts = [_frame(slots[first].start), *(_frame(s.end) for s in slots[first:last])]
    between = order[first:last]
    return _arrange(slots[:first], between, slots[last:], cuts, lengths, allowed, wanted)


def _position(slots: list[Slot], before: str | None) -> int:
    if before is None:
        return len(slots)
    at = next((n for n, slot in enumerate(slots) if slot.id == before), None)
    if at is None:
        raise BadEdit(f"no slot {before}")
    return at


def _arrange(
    before: list[Slot],
    order: list[Slot],
    after: list[Slot],
    cuts: list[int],
    lengths: Mapping[str, float | None],
    allowed: set[int],
    wanted: Mapping[str, float],
) -> list[Slot]:
    """Shows `order` between `cuts`. These stay where they are, so that the reel keeps its
    rhythm, and only the pictures move. If one wouldn't fit or would repeat a part of its video,
    or a place is longer than usual because the user made it so, each shot takes its length
    along, and the cuts go to the nearest hits."""

    def fill(cuts: list[int]) -> list[Slot]:
        shown = [
            _show(slot, a, b, slot.media_id, wanted[slot.id], lengths)
            for slot, (a, b) in zip(order, pairwise(cuts), strict=True)
        ]
        return [*before, *shown, *after]

    if all(b - a <= MAX_SLOT for a, b in pairwise(cuts)):
        try:
            same = fill(cuts)
            if not any(map(_repeats, same, same[1:])):
                return same
        except BadEdit:
            pass
    points = sorted(allowed | set(cuts))
    new, target = [cuts[0]], cuts[0]
    for n, slot in enumerate(order[:-1], 1):
        target += _frame(slot.end) - _frame(slot.start)
        later = order[n:]  # They must still fill the rest.
        earliest = max(new[-1] + MIN_SLOT, cuts[-1] - sum(_longest(s, lengths) for s in later))
        latest = min(new[-1] + _longest(slot, lengths), cuts[-1] - MIN_SLOT * len(later))
        near = [point for point in points if earliest <= point <= latest]
        if not near:
            raise BadEdit("no hit to cut on")
        new.append(min(near, key=lambda point: abs(point - target)))
    return fill([*new, cuts[-1]])


def _repeats(a: Slot, b: Slot) -> bool:
    """Whether the same part of a video is in both."""
    return a.media_id == b.media_id and a.src_in < b.src_out - 1e-4 and b.src_in < a.src_out - 1e-4


def _longest(slot: Slot, lengths: Mapping[str, float | None]) -> int:
    """How many frames a slot could show of its own file."""
    length = lengths.get(slot.media_id)
    if length is None:
        # A photo that was longer already may stay so.
        before = 0 if slot.src_out else _frame(slot.end) - _frame(slot.start)
        return max(MAX_SLOT, before)
    return floor((length + ROUNDING_S) * FPS)


def _show(
    slot: Slot,
    start: int,
    end: int,
    media_id: str,
    src_in: float,
    lengths: Mapping[str, float | None],
) -> Slot:
    """The slot with this file from `src_in`, or from a little earlier if it ends too soon."""
    frames, length = end - start, lengths.get(media_id)
    if frames < MIN_SLOT:
        raise BadEdit("too short to see")
    src_out = 0.0
    if length is None:
        if frames > _longest(slot.model_copy(update={"media_id": media_id}), lengths):
            raise BadEdit("too long for a photo")
        src_in = 0.0
    else:
        if frames / FPS > length + ROUNDING_S:
            raise BadEdit("the video is too short")
        src_in = max(0.0, min(src_in, length - frames / FPS))
        src_out = src_in + frames / FPS
    return Slot(
        id=slot.id,
        media_id=media_id,
        start=round(start / FPS, 6),
        end=round(end / FPS, 6),
        src_in=round(src_in, 6),
        src_out=round(src_out, 6),
    )


def _frame(seconds: float) -> int:
    return floor(seconds * FPS + 0.5)  # Halves go up, as in the browser. round() differs.
