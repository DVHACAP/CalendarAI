from __future__ import annotations

from datetime import datetime
from pathlib import Path

import caldav
from icalendar import Calendar


class RadicaleIcsStore:
    """The only Radicale-specific piece: seed reload and one-occurrence EXDATE."""

    def __init__(self, url: str, username: str, password: str, calendar_name: str, seed_dir: Path) -> None:
        self.url = url
        self.username = username
        self.password = password
        self.calendar_name = calendar_name
        self.seed_dir = seed_dir

    def reset(self) -> None:
        calendar = self._calendar()
        for event in list(calendar.events()):
            event.delete()
        for path in sorted(self.seed_dir.glob("*.ics")):
            for single_ics in split_ics_by_uid(path.read_text(encoding="utf-8")):
                calendar.save_event(single_ics)

    def read(self, uid: str) -> str:
        event = self._calendar().event_by_uid(uid)
        data = event.data
        if isinstance(data, bytes):
            return data.decode("utf-8")
        return str(data)

    def write(self, uid: str, ics: str) -> None:
        calendar = self._calendar()
        try:
            event = calendar.event_by_uid(uid)
        except Exception:
            calendar.save_event(ics)
            return
        event.data = ics
        event.save()

    def exclude(self, uid: str, occurrence: datetime) -> None:
        self.write(uid, add_exdate(self.read(uid), occurrence))

    def _calendar(self):
        client = caldav.DAVClient(url=self.url, username=self.username, password=self.password)
        principal = client.principal()
        for calendar in principal.calendars():
            if calendar.name == self.calendar_name:
                return calendar
        return principal.make_calendar(name=self.calendar_name)


def add_exdate(ics: str, occurrence: datetime) -> str:
    calendar = Calendar.from_ical(ics.encode("utf-8"))
    for component in calendar.walk("VEVENT"):
        if component.get("RRULE") and not component.get("RECURRENCE-ID"):
            component.add("EXDATE", occurrence)
            break
    return calendar.to_ical().decode("utf-8")

def split_ics_by_uid(ics: str) -> list[str]:
    source = Calendar.from_ical(ics.encode("utf-8"))
    timezones = [c for c in source.subcomponents if c.name == "VTIMEZONE"]
    grouped: dict[str, list] = {}
    for component in source.subcomponents:
        if component.name == "VEVENT":
            uid = str(component.get("UID", ""))
            grouped.setdefault(uid, []).append(component)

    result: list[str] = []
    for components in grouped.values():
        single = Calendar()
        single.add("prodid", source.get("prodid", "-//Proxy MCP//EN"))
        single.add("version", source.get("version", "2.0"))
        for tz in timezones:
            single.add_component(tz)
        for comp in components:
            single.add_component(comp)
        result.append(single.to_ical().decode("utf-8"))
    return result
