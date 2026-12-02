from __future__ import annotations

from typing import Protocol

from app.domain import Change, Event, Operation


class CalendarPort(Protocol):
    def list_events(self, start, end) -> list[Event]: ...

    def get_event(self, event_id: str) -> Event: ...

    def apply(self, op: Operation) -> Change: ...

    def revert(self, change: Change) -> None: ...

    def reset(self) -> None: ...
