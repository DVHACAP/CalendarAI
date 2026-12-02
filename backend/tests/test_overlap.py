from datetime import datetime

from app.calendar.mcp_adapter import build_arguments, events_from_payload
from app.calendar.radicale_seed import add_exdate
from app.plugin.overlap import intervals_overlap
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Europe/Bucharest")


def test_touching_edges_are_free():
    start = datetime.fromisoformat("2026-12-11T15:00:00+02:00")
    end = datetime.fromisoformat("2026-12-11T16:00:00+02:00")
    other_start = datetime.fromisoformat("2026-12-11T14:00:00+02:00")
    other_end = datetime.fromisoformat("2026-12-11T15:00:00+02:00")
    assert intervals_overlap(start, end, other_start, other_end) is False


def test_partial_overlap():
    assert intervals_overlap(
        datetime.fromisoformat("2026-12-09T18:30:00+02:00"),
        datetime.fromisoformat("2026-12-09T19:30:00+02:00"),
        datetime.fromisoformat("2026-12-09T18:00:00+02:00"),
        datetime.fromisoformat("2026-12-09T19:00:00+02:00"),
    )


def test_argument_map_renames_fields():
    spec = {
        "arguments": {
            "title": "summary",
            "start": "start",
            "calendar_name": "calendar_name",
            "recurrence": "rrule",
        }
    }
    args = build_arguments(
        spec,
        {
            "title": "Cafea",
            "start": datetime.fromisoformat("2026-12-08T13:00:00+02:00"),
            "recurrence": "weekly",
        },
        {"calendar_name": "calendar"},
    )
    assert args["summary"] == "Cafea"
    assert args["calendar_name"] == "calendar"
    assert args["rrule"] == "FREQ=WEEKLY"
    assert args["start"].endswith("+02:00")


def test_text_list_parses_events():
    text = "- [lab-ia@demo] Laborator IA @ 2026-12-11T10:00:00+02:00 -> 2026-12-11T12:00:00+02:00\n"
    events = events_from_payload(text, ZONE)
    assert events[0].id == "lab-ia@demo"
    assert events[0].title == "Laborator IA"


def test_exdate_is_added_for_one_occurrence():
    ics = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:lab-ia@demo
SUMMARY:Laborator IA
DTSTART;TZID=Europe/Bucharest:20261204T100000
DTEND;TZID=Europe/Bucharest:20261204T120000
RRULE:FREQ=WEEKLY
END:VEVENT
END:VCALENDAR
"""
    updated = add_exdate(ics, datetime.fromisoformat("2026-12-11T10:00:00+02:00"))
    assert "EXDATE" in updated
