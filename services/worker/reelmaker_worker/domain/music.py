"""What we know about a song (docs/MUSIC.md §4). All times are seconds from its start."""

from collections import Counter
from itertools import pairwise
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

STEADY_SHARE = 0.8  # Of the bars with the usual number of beats.


class Window(BaseModel):
    """A part of the song that a reel can use."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    start_s: float = Field(ge=0)
    end_s: float

    @model_validator(mode="after")
    def _has_length(self) -> Self:
        if self.end_s <= self.start_s:
            raise ValueError("a window must end after it starts")
        return self


class Hit(BaseModel):
    """A point where a cut would feel right (ADR-0031)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    time_s: float = Field(ge=0)
    kind: Literal["downbeat", "beat", "between"]
    strength: float = Field(description="Of the sound that starts here. Above 1 is strong")
    brightness: float = Field(description="Of the next 2 seconds: cymbals and claps are bright")


class MusicAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bpm: float = Field(gt=0)
    beats: list[float]
    downbeats: list[float]
    sections: list[float] = Field(description="Downbeats where the song clearly changes")
    hits: list[Hit]
    windows: list[Window] = Field(description="Best first")

    @model_validator(mode="after")
    def _fits_together(self) -> Self:
        for name in ("beats", "downbeats", "sections"):
            times: list[float] = getattr(self, name)
            if any(b <= a for a, b in pairwise(times)):
                raise ValueError(f"{name} must be strictly increasing")
        if any(b.time_s <= a.time_s for a, b in pairwise(self.hits)):
            raise ValueError("hits must be strictly increasing")
        if not set(self.downbeats) <= set(self.beats):
            raise ValueError("every downbeat must be a beat")
        if not set(self.sections) <= set(self.downbeats):
            raise ValueError("every section must start on a downbeat")
        if not {w.start_s for w in self.windows} <= set(self.beats):
            raise ValueError("every window must start on a beat")
        return self

    @property
    def cut_points(self) -> list[float]:
        """Downbeats, or all beats for a song whose bars are unreliable (ADR-0026)."""
        return cut_points(self.beats, self.downbeats)


def beats_per_bar(beats: list[float], downbeats: list[float]) -> int | None:
    """The usual number, or None if the bars are too uneven to trust."""
    index = {beat: n for n, beat in enumerate(beats)}
    bars = Counter(index[b] - index[a] for a, b in pairwise(downbeats))
    if not bars:
        return None
    usual, count = bars.most_common(1)[0]
    return usual if count >= STEADY_SHARE * bars.total() else None


def cut_points(beats: list[float], downbeats: list[float]) -> list[float]:
    return downbeats if beats_per_bar(beats, downbeats) else beats
