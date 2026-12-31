import json

import pytest
from pydantic import ValidationError

from reelmaker_worker.domain.export_schemas import render
from reelmaker_worker.domain.story_plan import Act


@pytest.mark.parametrize("share", [0, -0.1, 1.1])
def test_act_rejects_a_share_outside_the_reel(share: float) -> None:
    with pytest.raises(ValidationError):
        Act(id="beach", title="Beach", share=share, moment_ids=[])


def test_act_rejects_unknown_fields_such_as_timings() -> None:
    with pytest.raises(ValidationError):
        Act.model_validate(
            {"id": "beach", "title": "Beach", "share": 0.5, "moment_ids": [], "start_s": 3}
        )


def test_schema_export_is_deterministic_and_contains_every_model() -> None:
    assert render() == render()
    assert "Act" in json.loads(render())["$defs"]
