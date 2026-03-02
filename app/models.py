from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class EventIn(BaseModel):
    stream: str = Field(min_length=1, max_length=100)
    source: str = Field(min_length=1, max_length=100)
    level: str = Field(min_length=1, max_length=20)
    message: str = Field(min_length=1, max_length=1000)
    tags: list[str] = Field(default_factory=list)
    payload: dict[str, Any] = Field(default_factory=dict)


class VerifyRequest(BaseModel):
    event_hash: str = Field(min_length=66, max_length=66)
    leaf_index: int = Field(ge=0)
    proof: list[str] = Field(default_factory=list)
    merkle_root: str = Field(min_length=66, max_length=66)
