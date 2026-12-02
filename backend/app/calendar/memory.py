from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

from app.calendar.ics_loader import load_events
from app.domain import Change, Event, Operation, Scope


def normalize(value: datetime, zone: ZoneInfo) -> datetime:
    if value.tzinfo is None:
        value = value.replace(tzinfo=zone)
    return value.astimezone(zone).replace(microsecond=0)


class MemoryCalendar:
    """Test double that speaks CalendarPort. The running app uses the MCP calendar."""

    def __init__(self, seed_dir: Path, zone: ZoneInfo) -> None:
        self.seed_dir = seed_dir
        self.zone = zone
        self._events: dict[str, Event] = {}

    def reset(self) -> None:
        self._events = {event.id: event for event in load_events(self.seed_dir, self.zone)}

    def list_events(self, start: datetime, end: datetime) -> list[Event]:
        start = normalize(start, self.zone)
        end = normalize(end, self.zone)
        found: list[Event] = []
        for event in self._events.values():
            found.extend(self._expand(event, start, end))
        found.sort(key=lambda item: (item.start, item.title))
        return found

    def get_event(self, event_id: str) -> Event:
        try:
            return self._events[event_id].model_copy(deep=True)
        except KeyError as exc:
            raise KeyError(event_id) from exc

    def apply(self, op: Operation) -> Change:
        if op.op == "create":
            return self._create(op)
        if op.op == "update":
            return self._update(op)
        if op.op == "delete":
            return self._delete(op)
        raise ValueError(op.op)

    def revert(self, change: Change) -> None:
        for created_id in change.created_ids:
            self._events.pop(created_id, None)
        for event in change.restore:
            self._events[event.id] = event.model_copy(deep=True)

    def _create(self, op: Operation) -> Change:
        if op.title is None or op.start is None or op.end is None:
            raise ValueError("create needs title, start and end")
        event = Event(
            id=uuid4().hex[:12],
            title=op.title,
            start=normalize(op.start, self.zone),
            end=normalize(op.end, self.zone),
            location=op.location or "",
            description=op.description or "",
            attendees=list(op.attendees or []),
            recurrence=op.recurrence,
            recurrence_until=normalize(op.recurrence_until, self.zone) if op.recurrence_until else None,
        )
        self._events[event.id] = event
        return Change(created_ids=[event.id])

    def _update(self, op: Operation) -> Change:
        master = self._require(op.event_id)
        if op.scope == Scope.single and master.recurrence == "weekly":
            return self._update_one(op, master)
        before = master.model_copy(deep=True)
        self._write_fields(master, op, series=True)
        return Change(restore=[before])

    def _update_one(self, op: Operation, master: Event) -> Change:
        before = master.model_copy(deep=True)
        occurrence = normalize(op.occurrence_start or master.start, self.zone)
        duration = master.end - master.start
        new_start = normalize(op.start, self.zone) if op.start else occurrence
        new_end = normalize(op.end, self.zone) if op.end else new_start + duration
        master.exdates = [*master.exdates, occurrence]
        created = Event(
            id=f"{master.id}-{uuid4().hex[:6]}",
            title=op.title or master.title,
            start=new_start,
            end=new_end,
            location=op.location if op.location is not None else master.location,
            description=op.description if op.description is not None else master.description,
            attendees=list(op.attendees if op.attendees is not None else master.attendees),
            series_id=master.id,
        )
        self._events[created.id] = created
        return Change(created_ids=[created.id], restore=[before])

    def _delete(self, op: Operation) -> Change:
        master = self._require(op.event_id)
        if op.scope == Scope.single and master.recurrence == "weekly":
            before = master.model_copy(deep=True)
            occurrence = normalize(op.occurrence_start or master.start, self.zone)
            master.exdates = [*master.exdates, occurrence]
            return Change(restore=[before])
        related = [
            event.model_copy(deep=True)
            for event in self._events.values()
            if event.id == master.id or event.series_id == master.id
        ]
        for event in related:
            self._events.pop(event.id, None)
        return Change(restore=related)

    def _write_fields(self, master: Event, op: Operation, *, series: bool) -> None:
        before_start = master.start
        if op.title is not None:
            master.title = op.title
        if op.location is not None:
            master.location = op.location
        if op.description is not None:
            master.description = op.description
        if op.attendees is not None:
            master.attendees = list(op.attendees)
        if op.start is not None:
            duration = master.end - master.start
            master.start = normalize(op.start, self.zone)
            master.end = normalize(op.end, self.zone) if op.end is not None else master.start + duration
            if series and master.recurrence == "weekly":
                delta = master.start - before_start
                master.exdates = [item + delta for item in master.exdates]
        elif op.end is not None:
            master.end = normalize(op.end, self.zone)

    def _require(self, event_id: str | None) -> Event:
        if not event_id or event_id not in self._events:
            raise KeyError(event_id or "")
        return self._events[event_id]

    def _expand(self, event: Event, start: datetime, end: datetime) -> list[Event]:
        if event.recurrence != "weekly":
            if event.start < end and event.end > start:
                return [event.model_copy(deep=True, update={"occurrence_start": event.start})]
            return []
        excluded = {normalize(item, self.zone) for item in event.exdates}
        duration = event.end - event.start
        cursor = normalize(event.start, self.zone)
        until = normalize(event.recurrence_until, self.zone) if event.recurrence_until else None
        occurrences: list[Event] = []
        for _ in range(60):
            if until is not None and cursor > until:
                break
            if cursor >= end:
                break
            occ_end = cursor + duration
            if cursor not in excluded and occ_end > start and cursor < end:
                occurrences.append(
                    event.model_copy(
                        deep=True,
                        update={
                            "start": cursor,
                            "end": occ_end,
                            "occurrence_start": cursor,
                            "series_id": event.id,
                            "exdates": [],
                        },
                    )
                )
            cursor = cursor + timedelta(days=7)
        return occurrences
