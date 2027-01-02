"""The exact timeline of a reel (docs/EDIT_ENGINE.md §3). Times are seconds on a 30 fps grid.

It has only what M1's cut uses. Crops, looks, transitions and text come with the slices that
decide them.
"""

from itertools import pairwise
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

FPS = 30
MAX_REEL_S = 60.0
FRAME_S = 1 / FPS
ROUNDING_S = 1e-4


class Moment(BaseModel):
    """A candidate for the reel: a whole photo, or the part of a video from src_in to src_out."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    media_id: str = Field(min_length=1)
    kind: Literal["photo", "video"]
    src_in: float = Field(default=0, ge=0)
    src_out: float = 0

    @model_validator(mode="after")
    def _has_length(self) -> Self:
        if self.kind == "video" and self.src_out <= self.src_in:
            raise ValueError("a video moment must end after it starts")
        return self


class MusicRef(BaseModel):
    """The part of the stored song that plays under the reel."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    audio_key: str = Field(min_length=1)
    start_s: float = Field(ge=0)
    end_s: float


class Crop(BaseModel):
    """The centre of what is shown, as a share of the picture, at the start and end of a slot."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    start: float = Field(ge=0, le=1)
    end: float = Field(ge=0, le=1)


class Slot(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(min_length=1)
    media_id: str = Field(min_length=1)
    start: float = Field(ge=0)
    end: float
    src_in: float = Field(ge=0, description="0 for photos")
    src_out: float = Field(ge=0, description="0 for photos")
    crop: Crop | None = Field(default=None, description="Null for the middle")


class EDL(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, serialize_by_alias=True)

    version: Literal["edl@1"] = Field(alias="schema")
    duration: float = Field(gt=0, le=MAX_REEL_S)
    music: MusicRef
    slots: list[Slot] = Field(min_length=1)

    @model_validator(mode="after")
    def _fits_together(self) -> Self:
        if self.slots[0].start != 0 or self.slots[-1].end != self.duration:
            raise ValueError("the slots must fill the reel")
        if any(a.end != b.start for a, b in pairwise(self.slots)):
            raise ValueError("each slot must start where the last one ends")
        if any(s.end <= s.start for s in self.slots):
            raise ValueError("a slot must end after it starts")
        if len({s.id for s in self.slots}) != len(self.slots):
            raise ValueError("slot ids must be unique")
        for s in self.slots:
            source = s.src_out - s.src_in
            if (s.src_in or s.src_out) and abs(source - (s.end - s.start)) > ROUNDING_S:
                raise ValueError("a video must play at normal speed")
        if abs(self.music.end_s - self.music.start_s - self.duration) > ROUNDING_S:
            raise ValueError("the music must end with the picture")
        return self
