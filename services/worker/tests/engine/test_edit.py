import json
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from reelmaker_worker.domain.edit_ops import EditOps
from reelmaker_worker.domain.edl import EDL, FPS, MusicRef, Slot
from reelmaker_worker.engine.edit import BadEdit, apply_edits
from reelmaker_worker.engine.simple_cut import MIN_SLOT

# The browser's preview is tested with the same examples.
SHARED = json.loads((Path(__file__).parents[1] / "golden" / "edit.json").read_text("utf-8"))
FIELDS = ("id", "media_id", "start", "end", "src_in", "src_out")


def reel() -> EDL:
    slots = [Slot.model_validate(dict(zip(FIELDS, row, strict=True))) for row in SHARED["slots"]]
    start, duration = SHARED["start"], slots[-1].end
    music = MusicRef(audio_key="song", start_s=start, end_s=start + duration)
    return EDL(schema="edl@1", duration=duration, music=music, slots=slots)


def edit(ops: list[dict[str, Any]], case: dict[str, Any] | None = None) -> EDL:
    case = case or {}
    known = SHARED["lengths"] | case.get("lengths", {})
    hits = [*SHARED["hits"], *case.get("hits", [])]
    downbeats = case.get("downbeats", [])
    done = apply_edits(reel(), EditOps.model_validate(ops), known, hits, downbeats)
    return EDL.model_validate(done.model_dump(by_alias=True))


@pytest.mark.parametrize("case", SHARED["cases"], ids=lambda case: case["name"])
def test_a_change_touches_only_its_neighbours(case: dict[str, Any]) -> None:
    if "result" not in case and case["changed"] is None:
        with pytest.raises(BadEdit):
            edit(case["ops"], case)
        return
    rows = case.get("result") or [case["changed"].get(row[0], row) for row in SHARED["slots"]]
    found = [[getattr(slot, field) for field in FIELDS] for slot in edit(case["ops"], case).slots]
    assert found == [row for row in rows if row]


ID = st.sampled_from(["s1", "s2", "s3", "s4", "s5"])
ONE = st.one_of(
    st.fixed_dictionaries(
        {
            "op": st.just("replace_slot"),
            "slot": ID,
            "media_id": st.sampled_from(list(SHARED["lengths"])),
            "src_in": st.floats(0, 9),
        }
    ),
    st.fixed_dictionaries(
        {
            "op": st.just("resize_slot"),
            "slot": ID,
            "end": st.sampled_from([hit - 10 for hit in SHARED["hits"][1:]]),
        }
    ),
    st.fixed_dictionaries(
        {"op": st.just("move_slot"), "slot": ID, "before": st.one_of(st.none(), ID)}
    ),
    st.fixed_dictionaries(
        {
            "op": st.just("insert_slot"),
            "slot": st.sampled_from(["n1", "n2"]),
            "media_id": st.sampled_from(list(SHARED["lengths"])),
            "src_in": st.floats(0, 9),
            "before": st.one_of(st.none(), ID),
            "out": st.one_of(st.none(), ID),
        }
    ),
)


@settings(deadline=None, max_examples=300)
@given(st.lists(ONE, max_size=6))
def test_any_changes_keep_the_rules(ops: list[dict[str, Any]]) -> None:
    try:
        edited = edit(ops)  # Checks that the slots fill the reel, at normal speed.
    except BadEdit:
        return
    assert edited.duration == reel().duration
    for slot in edited.slots:
        assert round((slot.end - slot.start) * FPS) >= MIN_SLOT
        assert slot.src_out <= (SHARED["lengths"][slot.media_id] or 0) + 1e-4


@pytest.mark.parametrize("slot", ["/tmp/x", "../x", "silent", "n1\n", "n1'", "n0", "s1", ""])
def test_a_new_id_is_safe_in_a_file_name(slot: str) -> None:
    op = {"op": "insert_slot", "slot": slot, "media_id": "p1", "src_in": 0, "before": None}
    with pytest.raises(ValidationError):
        EditOps.model_validate([op])
