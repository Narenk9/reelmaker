"""Applies the user's changes to a finished reel. Pure and deterministic.

The browser shows the same changes before they are made (apps/web/src/lib/shots.ts). Both are
tested with tests/golden/edit.json.
"""

from collections.abc import Collection, Mapping
from itertools import pairwise
from math import floor

from reelmaker_worker.domain.edit_ops import EditOps, MoveSlot, ReplaceSlot, ResizeSlot
from reelmaker_worker.domain.edl import EDL, FPS, ROUNDING_S, Slot
from reelmaker_worker.engine.simple_cut import MAX_SLOT, MIN_SLOT


class BadEdit(Exception):
    """A change that doesn't fit this reel."""


def apply_edits(
    edl: EDL, ops: EditOps, lengths: Mapping[str, float | None], hits: Collection[float]
) -> EDL:
    """`lengths` has the seconds of each video, and None for a photo. `hits` are in the song."""
    slots = list(edl.slots)
    allowed = {_frame(hit - edl.music.start_s) for hit in hits}
    # Where each video should start. A move into a longer place may show it from earlier, but
    # the next move starts from this again.
    wanted = {slot.id: slot.src_in for slot in slots}
    for op in ops.root:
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
        if any(a.media_id == b.media_id and not a.src_out for a, b in pairwise(slots)):
            raise BadEdit("the same photo twice in a row")
    return edl.model_copy(update={"slots": slots})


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
    """The cuts stay where they are, so that the reel keeps its rhythm, and only the pictures
    move. If one wouldn't fit or would repeat a part of its video, or a place is longer than
    usual because the user made it so, each shot takes its length along, and the cuts go to the
    nearest hits."""
    others = [*slots[:at], *slots[at + 1 :]]
    to = next((n for n, s in enumerate(others) if s.id == op.before), None)
    if op.before is None:
        to = len(others)
    if to is None or to == at:
        raise BadEdit("no other place")
    first, last = min(at, to), max(at, to) + 1
    order = [*others[:to], slots[at], *others[to:]][first:last]
    cuts = [_frame(slots[first].start), *(_frame(s.end) for s in slots[first:last])]

    def fill(cuts: list[int]) -> list[Slot]:
        return [
            _show(slot, a, b, slot.media_id, wanted[slot.id], lengths)
            for slot, (a, b) in zip(order, pairwise(cuts), strict=True)
        ]

    if all(b - a <= MAX_SLOT for a, b in pairwise(cuts)):
        try:
            moved = [*slots[:first], *fill(cuts), *slots[last:]]
            if not any(map(_repeats, moved, moved[1:])):
                return moved
        except BadEdit:
            pass
    points = sorted(allowed | {_frame(s.end) for s in slots})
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
    return [*slots[:first], *fill([*new, cuts[-1]]), *slots[last:]]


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
