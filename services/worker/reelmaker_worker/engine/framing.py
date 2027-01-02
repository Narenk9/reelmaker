"""Which part of a picture the upright reel shows. Pure and deterministic.

Positions are shares of the picture, from 0 to 1. A wide picture is cropped at its sides, and one
that is taller than the reel at its top and bottom.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from reelmaker_worker.domain.edl import Crop

REEL = 9 / 16
WHOLE = 0.99  # Cropping less than this isn't worth looking for faces.
AROUND_S = 0.25  # Faces this long before and after a shot count too.
STEPS = 200
INSIDE = 0.98  # Of a face.
ENOUGH = 0.95  # Of the moments in which the main face is seen.
FOLLOW = 0.75  # Of the shot must lie between its first and last sighting.


@dataclass(frozen=True)
class Look:
    """What the detector saw at one time: x, y, width and height of each face."""

    time: float
    faces: Sequence[Sequence[float]]


@dataclass(frozen=True)
class _Face:
    at: float  # Its centre.
    size: float
    weight: float


def visible(width: int, height: int) -> float:
    """The share of the picture that fits."""
    ratio = width / height / REEL
    return min(ratio, 1 / ratio)


def place_crop(
    looks: Sequence[Look], width: int, height: int, src_in: float = 0, src_out: float = 0
) -> Crop | None:
    """Keeps as many faces as possible in sight, large ones first. None is the middle.

    The crop stands still if that keeps the main face inside. Otherwise it moves evenly with it.
    """
    half = visible(width, height) / 2
    if 2 * half > WHOLE:
        return None
    axis = 0 if width / height > REEL else 1
    near = [
        look
        for look in looks
        if src_out <= src_in or src_in - AROUND_S <= look.time <= src_out + AROUND_S
    ]
    seen = [
        (look.time, [_Face(f[axis] + f[axis + 2] / 2, f[axis + 2], f[3]) for f in look.faces])
        for look in near
        if look.faces
    ]
    if not seen:
        return None

    def clamp(at: float) -> float:
        return min(1 - half, max(half, at))

    def shown(face: _Face, at: float) -> float:
        low = max(at - half, face.at - face.size / 2)
        high = min(at + half, face.at + face.size / 2)
        return max(0.0, high - low) / min(face.size, 2 * half)

    everyone = [face for _, faces in seen for face in faces]

    def score(at: float) -> float:
        # A half face is worth much less than half.
        return sum(face.weight * shown(face, at) ** 4 for face in everyone)

    places = [half + n * (1 - 2 * half) / STEPS for n in range(STEPS + 1)]
    still = max(places, key=lambda at: (round(score(at), 9), -abs(at - 0.5)))
    inside = [face for face in everyone if shown(face, still) >= INSIDE]
    if inside:
        # In the middle of all that are in sight, instead of only just.
        low = min(face.at - face.size / 2 for face in inside)
        high = max(face.at + face.size / 2 for face in inside)
        centred = clamp((low + high) / 2)
        if score(centred) >= score(still) - 1e-9:
            still = centred

    main = _follow(seen)
    steady = sum(shown(face, still) >= INSIDE for _, face in main) >= ENOUGH * len(main)
    length = src_out - src_in
    if steady or length <= 0 or main[-1][0] - main[0][0] < FOLLOW * length:
        return _crop(still, still)
    line = _line(main)
    # Not past where the face was seen, which the line could be at the ends of the shot.
    least, most = min(f.at for _, f in main), max(f.at for _, f in main)
    first, last = (clamp(min(most, max(least, line(t)))) for t in (src_in, src_out))

    def along(time: float) -> float:
        share = min(1.0, max(0.0, (time - src_in) / length))
        return first + share * (last - first)

    followed = sum(shown(face, along(time)) ** 4 for time, face in main)
    stood = sum(shown(face, still) ** 4 for _, face in main)
    return _crop(first, last) if followed > stood else _crop(still, still)


def _crop(start: float, end: float) -> Crop:
    return Crop(start=round(start, 4), end=round(end, 4))


def _follow(seen: Sequence[tuple[float, list[_Face]]]) -> list[tuple[float, _Face]]:
    """The same person through the shot, from where their face is largest."""
    largest = max(range(len(seen)), key=lambda n: max(face.weight for face in seen[n][1]))
    start = max(seen[largest][1], key=lambda face: face.weight)
    path = {largest: start}
    for order in (range(largest + 1, len(seen)), range(largest - 1, -1, -1)):
        last = start
        for n in order:
            close = min(seen[n][1], key=lambda face: abs(face.at - last.at))
            if abs(close.at - last.at) <= 2 * max(close.size, last.size):
                path[n] = last = close
    return [(seen[n][0], path[n]) for n in sorted(path)]


def _line(main: Sequence[tuple[float, _Face]]) -> Callable[[float], float]:
    """The straight line that is closest to the face's centres."""
    middle = sum(time for time, _ in main) / len(main)
    centre = sum(face.at for _, face in main) / len(main)
    spread = sum((time - middle) ** 2 for time, _ in main)
    tilt = sum((time - middle) * (face.at - centre) for time, face in main) / max(spread, 1e-9)
    return lambda time: centre + tilt * (time - middle)


def focus(looks: Sequence[Look], width: int, height: int) -> list[list[float]]:
    """For previews: at each time the centre of the best place. Empty if the middle is fine."""
    found: list[list[float]] = []
    for look in looks:
        near = [other for other in looks if abs(other.time - look.time) <= 0.5]
        crop = place_crop(near, width, height)
        if crop:
            found.append([round(look.time, 2), crop.start])
    return found
