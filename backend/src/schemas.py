from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


class GroundedBox(BaseModel):
    type: Literal["box"] = "box"
    label: str = Field(..., min_length=1)
    box_2d: list[int] = Field(..., min_length=4, max_length=4)
    severity: Literal["LOW", "MED", "HIGH"] = "MED"

    @field_validator("box_2d")
    @classmethod
    def validate_normalized_bounds(cls, coords: list[int]) -> list[int]:
        ymin, xmin, ymax, xmax = coords
        for val in (ymin, xmin, ymax, xmax):
            if val < 0 or val > 1000:
                raise ValueError(f"Coordinate {val} out of [0, 1000] bounds.")
        if ymin >= ymax or xmin >= xmax:
            raise ValueError(f"Invalid bounding box ordering: {coords}")
        return coords


class TextDeltaEvent(BaseModel):
    type: Literal["text"] = "text"
    delta: str


class TranscriptEvent(BaseModel):
    type: Literal["transcript"] = "transcript"
    text: str
    transcription_ms: float


class TelemetryEvent(BaseModel):
    type: Literal["telemetry"] = "telemetry"
    transcription_ms: float
    ttft_ms: float
    total_ms: float
    image_width: int
    image_height: int
