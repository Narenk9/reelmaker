"""What a user can change in a finished reel (docs/EDIT_ENGINE.md §4, ADR-0036)."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, RootModel


class ReplaceSlot(BaseModel):
    """Shows another photo or video, or another moment of the same video, for just as long."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    op: Literal["replace_slot"]
    slot: str = Field(min_length=1)
    media_id: str = Field(min_length=1)
    src_in: float = Field(ge=0, description="0 for photos")


class ResizeSlot(BaseModel):
    """Moves the cut after a slot. What comes after the next slots doesn't move."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    op: Literal["resize_slot"]
    slot: str = Field(min_length=1)
    end: float = Field(gt=0, description="On a hit, in seconds in the reel")


class EditOps(RootModel[list[Annotated[ReplaceSlot | ResizeSlot, Field(discriminator="op")]]]):
    """In the order the user made them."""
