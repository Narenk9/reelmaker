from hypothesis import given
from hypothesis import strategies as st

from reelmaker_worker.engine.framing import Look, focus, place_crop, visible

WIDE = (1920, 1080)
HALF = visible(*WIDE) / 2


def face(at: float, size: float = 0.1) -> list[float]:
    return [at - size / 2, 0.3, size, size * 16 / 9]


def moving(start: float, end: float, seconds: float = 2) -> list[Look]:
    times = [n / 4 for n in range(int(seconds * 4) + 1)]
    return [Look(t, [face(start + (end - start) * t / seconds)]) for t in times]


def test_a_face_at_the_side_is_in_the_middle_of_the_reel() -> None:
    crop = place_crop([Look(0, [face(0.25)])], *WIDE)
    assert crop
    assert crop.start == crop.end == 0.25


def test_at_the_edge_it_stays_in_the_picture() -> None:
    crop = place_crop([Look(0, [face(0.06)])], *WIDE)
    assert crop
    assert crop.start == round(HALF, 4)


def test_without_faces_or_without_cropping_it_is_the_middle() -> None:
    assert place_crop([Look(0, [])], *WIDE) is None
    assert place_crop([], *WIDE) is None
    assert place_crop([Look(0, [face(0.2)])], 1080, 1920) is None


def test_two_people_who_fit_are_both_in() -> None:
    crop = place_crop([Look(0, [face(0.2), face(0.35)])], *WIDE)
    assert crop
    assert crop.start == 0.275


def test_of_two_who_do_not_fit_the_larger_one_is_whole() -> None:
    crop = place_crop([Look(0, [face(0.1, 0.08), face(0.8, 0.15)])], *WIDE)
    assert crop
    assert abs(crop.start - 0.8) < 0.01


def test_small_moves_do_not_move_the_crop() -> None:
    crop = place_crop(moving(0.30, 0.36), *WIDE, 0, 2)
    assert crop
    assert crop.start == crop.end


def test_it_goes_along_with_someone_who_walks_through() -> None:
    crop = place_crop(moving(0.2, 0.8), *WIDE, 0, 2)
    assert crop
    assert abs(crop.start - 0.2) < 0.01
    assert abs(crop.end - 0.8) < 0.01


def test_it_does_not_run_ahead_of_someone_who_stops() -> None:
    looks = [*moving(0.30, 0.60, 1), *(Look(1 + n / 4, []) for n in range(1, 13))]
    crop = place_crop(looks, *WIDE, 0, 4)
    assert crop
    assert crop.start == crop.end


def test_only_the_part_that_is_shown_counts() -> None:
    looks = [Look(t / 4, [face(0.2 if t < 20 else 0.8)]) for t in range(40)]
    early, late = place_crop(looks, *WIDE, 1, 2), place_crop(looks, *WIDE, 7, 8)
    assert early
    assert late
    assert (early.start, late.start) == (0.2, 0.8)


def test_a_very_tall_picture_is_cropped_at_the_top_and_bottom() -> None:
    crop = place_crop([Look(0, [[0.4, 0.1, 0.2, 0.1]])], 1000, 3000)
    assert crop
    assert crop.start == round(visible(1000, 3000) / 2, 4)


def test_previews_get_the_place_at_each_time() -> None:
    assert focus([Look(0, [face(0.25)]), Look(3, [])], *WIDE) == [[0, 0.25]]


boxes = st.builds(face, st.floats(0.05, 0.95), st.floats(0.03, 0.6))
many = st.lists(st.lists(boxes, max_size=4), max_size=9).map(
    lambda all: [Look(n / 4, faces) for n, faces in enumerate(all)]
)


@given(many, st.sampled_from([(1920, 1080), (4000, 3000), (3000, 4000), (1000, 3000)]))
def test_it_never_leaves_the_picture(looks: list[Look], size: tuple[int, int]) -> None:
    half = visible(*size) / 2
    crop = place_crop(looks, *size, 0, 2)
    assert crop == place_crop(looks, *size, 0, 2)
    if crop:
        for at in (crop.start, crop.end):
            assert half - 1e-4 <= at <= 1 - half + 1e-4
