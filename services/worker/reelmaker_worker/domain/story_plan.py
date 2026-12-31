"""Story plan models (docs/EDIT_ENGINE.md §1).

Only fully specified models live here. ``StoryPlan`` itself lands in M2, once
its looks and title spec are decided.
"""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class Act(BaseModel):
    """A named story section of the reel."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    share: Annotated[float, Field(gt=0, le=1, description="Target fraction of the reel")]
    moment_ids: list[str] = Field(description="Ranked candidate moments for this act")
    mood_shift: str | None = None
