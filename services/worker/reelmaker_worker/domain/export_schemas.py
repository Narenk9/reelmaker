"""Export the domain models as one JSON Schema file for packages/schemas."""

import json
import sys
from pathlib import Path

from pydantic.json_schema import models_json_schema

from reelmaker_worker.domain.edit_ops import EditOps
from reelmaker_worker.domain.edl import EDL
from reelmaker_worker.domain.story_plan import Act

EXPORTED = (Act, EDL, EditOps)


def render() -> str:
    _, schema = models_json_schema(
        [(model, "validation") for model in EXPORTED], title="ReelmakerSchemas"
    )
    return json.dumps(schema, indent=2, sort_keys=True) + "\n"


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(render(), encoding="utf-8", newline="\n")
