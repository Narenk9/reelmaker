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


class MoveSlot(BaseModel):
    """Shows a shot earlier or later in the reel. Those in between make room."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    op: Literal["move_slot"]
    slot: str = Field(min_length=1)
    before: str | None = Field(description="The slot that comes after it, or null for the end")


class InsertSlot(BaseModel):
    """Puts another photo or video between two shots. The reel gets longer, and those after it
    move on by one place. If it can't get longer, the user says which shot to take out, and only
    those in between move."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    op: Literal["insert_slot"]
    # The worker uses it in file names, so nothing else is allowed.
    slot: str = Field(pattern=r"^n[1-9][0-9]{0,5}$", description="A new id")
    media_id: str = Field(min_length=1)
    src_in: float = Field(ge=0, description="0 for photos")
    before: str | None = Field(description="The slot that comes after it, or null for the end")
    out: str | None = Field(default=None, description="The slot that makes room, in a full reel")


EditOp = Annotated[ReplaceSlot | ResizeSlot | MoveSlot | InsertSlot, Field(discriminator="op")]


class EditOps(RootModel[list[EditOp]]):
    """In the order the user made them."""
