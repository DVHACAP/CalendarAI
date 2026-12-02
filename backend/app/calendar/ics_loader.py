from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from icalendar import Calendar

from app.domain import Event


def load_events(directory: Path, zone: ZoneInfo) -> list[Event]:
    events: list[Event] = []
    if not directory.exists():
        return events
    for path in sorted(directory.glob("*.ics")):
        calendar = Calendar.from_ical(path.read_bytes())
        for component in calendar.walk("VEVENT"):
            events.append(_event_from_component(component, zone))
    return events


def _as_datetime(value, zone: ZoneInfo) -> datetime:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=zone)
        return value.astimezone(zone)
    return datetime(value.year, value.month, value.day, tzinfo=zone)


def _first(value):
    if isinstance(value, list):
        return value[0] if value else None
    return value


def _event_from_component(component, zone: ZoneInfo) -> Event:
    start = _as_datetime(component.decoded("DTSTART"), zone)
    if component.get("DTEND") is not None:
        end = _as_datetime(component.decoded("DTEND"), zone)
    else:
        end = start
    recurrence = None
    recurrence_until = None
    rule = component.get("RRULE")
    if rule is not None:
        freq = _first(rule.get("FREQ"))
        if freq is not None and str(freq).upper() == "WEEKLY":
            recurrence = "weekly"
        until = _first(rule.get("UNTIL"))
        if until is not None:
            recurrence_until = _as_datetime(until, zone)
    attendees: list[str] = []
    raw_attendees = component.get("ATTENDEE")
    if raw_attendees is not None:
        items = raw_attendees if isinstance(raw_attendees, list) else [raw_attendees]
        for item in items:
            text = str(item)
            attendees.append(text.removeprefix("mailto:"))
    return Event(
        id=str(component.get("UID")),
        title=str(component.get("SUMMARY") or ""),
        start=start,
        end=end,
        location=str(component.get("LOCATION") or ""),
        description=str(component.get("DESCRIPTION") or ""),
        attendees=attendees,
        recurrence=recurrence,
        recurrence_until=recurrence_until,
    )
