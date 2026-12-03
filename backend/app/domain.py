from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class Scope(str, Enum):
    single = "single"
    series = "series"


class Event(BaseModel):
    id: str
    title: str
    start: datetime
    end: datetime
    location: str = ""
    description: str = ""
    attendees: list[str] = Field(default_factory=list)
    recurrence: Literal["weekly"] | None = None
    recurrence_until: datetime | None = None
    series_id: str | None = None
    occurrence_start: datetime | None = None
    exdates: list[datetime] = Field(default_factory=list)


class Operation(BaseModel):
    op: Literal["create", "update", "delete"]
    title: str | None = None
    start: datetime | None = None
    end: datetime | None = None
    location: str | None = None
    description: str | None = None
    attendees: list[str] | None = None
    recurrence: Literal["weekly"] | None = None
    recurrence_until: datetime | None = None
    event_id: str | None = None
    scope: Scope = Scope.single
    occurrence_start: datetime | None = None


class OverlapHit(BaseModel):
    event_id: str
    title: str
    start: datetime
    end: datetime
    series_id: str | None = None


class TargetView(BaseModel):
    op: str
    event_id: str | None = None
    title: str
    scope: str
    old_start: datetime | None = None
    old_end: datetime | None = None
    new_start: datetime | None = None
    new_end: datetime | None = None


class Effect(BaseModel):
    targets: list[TargetView] = Field(default_factory=list)
    overlaps: list[OverlapHit] = Field(default_factory=list)
    warnings: list[dict] = Field(default_factory=list)

    @property
    def overlap_ids(self) -> list[str]:
        seen: list[str] = []
        for hit in self.overlaps:
            if hit.event_id not in seen:
                seen.append(hit.event_id)
        return seen


class Change(BaseModel):
    """What one applied operation must undo.

    ``created_ids`` are deleted on undo. ``restore`` is written back.
    ``raw_ics`` is the previous iCalendar payload for servers that can
    put the original resource back (one occurrence of a series).
    """

    created_ids: list[str] = Field(default_factory=list)
    restore: list[Event] = Field(default_factory=list)
    raw_ics: dict[str, str] = Field(default_factory=dict)


class ConflictView(BaseModel):
    """Bucla de sugestii pornită de o cerere a asistentului care s-a suprapus.

    ``rejected`` ține grupurile deja refuzate (de om sau pentru că se suprapuneau
    și ele), ca asistentul să nu le propună din nou.
    """

    conflict_id: int
    status: Literal["open", "resolved", "abandoned", "expired"]
    attempts: int
    max_attempts: int
    attempts_left: int
    reason: str = ""
    original_targets: list[TargetView] = Field(default_factory=list)
    original_overlaps: list[OverlapHit] = Field(default_factory=list)
    rejected: list[list[dict]] = Field(default_factory=list)


class SubmitResult(BaseModel):
    status: Literal[
        "executed_auto",
        "pending",
        "executed",
        "rejected",
        "expired",
        "conflict",
        "still_overlaps",
        "abandoned",
        "replaced",
    ]
    pending_id: int | None = None
    effect: Effect
    message: str
    mode: str
    request_id: str
    conflict: ConflictView | None = None
