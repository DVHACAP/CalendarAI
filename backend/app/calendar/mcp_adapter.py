from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Callable
from zoneinfo import ZoneInfo

import yaml

from app.calendar.memory import normalize
from app.domain import Change, Event, Operation, Scope

ToolCaller = Callable[[str, dict], str]

_LIST_LINE = re.compile(
    r"^- \[(?P<uid>[^\]]+)\] (?P<summary>.*?) @ (?P<start>\S+) -> (?P<end>\S+)\s*$"
)
_UID_CREATED = re.compile(r"uid=([^\s)]+)")


def load_mapping(path) -> dict:
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def build_arguments(spec: dict, values: dict, constants: dict) -> dict:
    arguments = {}
    for source, target in spec.get("arguments", {}).items():
        if source in constants:
            arguments[target] = constants[source]
            continue
        if source not in values or values[source] in (None, ""):
            continue
        arguments[target] = _encode(source, values[source])
    return arguments


def _encode(source: str, value):
    if source == "attendees" and isinstance(value, list):
        return ",".join(value)
    if source == "recurrence" and value == "weekly":
        return "FREQ=WEEKLY"
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def parse_tool_payload(text: str) -> object:
    stripped = text.strip()
    if not stripped:
        return None
    if stripped[0] in "[{":
        try:
            return json.loads(stripped)
        except json.JSONDecodeError:
            try:
                obj, _ = json.JSONDecoder().raw_decode(stripped)
                return obj
            except json.JSONDecodeError:
                pass
    return stripped


def events_from_payload(payload, zone: ZoneInfo) -> list[Event]:
    data = _unwrap(payload)
    if data is None:
        return []
    if isinstance(data, str):
        if "No events" in data or data.startswith("Free"):
            return []
        return [_parse_line(line, zone) for line in data.splitlines() if _LIST_LINE.match(line.strip())]
    if isinstance(data, dict) and "uid" in data and ("dtstart" in data or "summary" in data or "title" in data):
        return [_event_from_dict(data, zone)]
    if isinstance(data, list):
        events: list[Event] = []
        for item in data:
            if isinstance(item, dict) and "data" in item and isinstance(item["data"], list):
                events.extend(events_from_payload(item["data"], zone))
            elif isinstance(item, dict):
                events.append(_event_from_dict(item, zone))
        return events
    return []


def event_from_payload(payload, zone: ZoneInfo) -> Event:
    data = _unwrap(payload)
    if isinstance(data, str):
        fields = {}
        for line in data.splitlines():
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            fields[key.strip().lower()] = value.strip()
        if "uid" not in fields:
            raise ValueError(data)
        return _event_from_dict(
            {
                "uid": fields.get("uid", ""),
                "summary": fields.get("summary", ""),
                "dtstart": fields.get("start", ""),
                "dtend": fields.get("end", ""),
                "location": fields.get("location", ""),
                "description": fields.get("description", ""),
                "attendees": fields.get("attendees", ""),
            },
            zone,
        )
    events = events_from_payload(data, zone)
    if not events:
        raise ValueError("event missing in tool result")
    return events[0]


def created_uid(payload) -> str:
    data = _unwrap(payload)
    if isinstance(data, dict) and data.get("uid"):
        return str(data["uid"])
    text = payload if isinstance(payload, str) else json.dumps(data)
    match = _UID_CREATED.search(text)
    if not match:
        raise ValueError(f"create did not return a uid: {text}")
    return match.group(1)


def _unwrap(payload):
    if isinstance(payload, str):
        parsed = parse_tool_payload(payload)
        return _unwrap(parsed) if not isinstance(parsed, str) else parsed
    if isinstance(payload, dict) and "data" in payload and "status" in payload:
        return payload["data"]
    return payload


def _parse_line(line: str, zone: ZoneInfo) -> Event:
    match = _LIST_LINE.match(line.strip())
    if match is None:
        raise ValueError(line)
    return _event_from_dict(
        {
            "uid": match.group("uid"),
            "summary": match.group("summary"),
            "dtstart": match.group("start"),
            "dtend": match.group("end"),
        },
        zone,
    )


def _event_from_dict(raw: dict, zone: ZoneInfo) -> Event:
    start = _parse_dt(raw.get("dtstart") or raw.get("start"), zone)
    end = _parse_dt(raw.get("dtend") or raw.get("end"), zone)
    if end is None and start is not None:
        end = start
    attendees = raw.get("attendees") or raw.get("attendee") or []
    if isinstance(attendees, str):
        attendees = [item.strip() for item in attendees.split(",") if item.strip()]
    rule = str(raw.get("rrule") or "")
    recurrence = "weekly" if "WEEKLY" in rule.upper() else None
    return Event(
        id=str(raw.get("uid") or raw.get("id") or ""),
        title=str(raw.get("summary") or raw.get("title") or ""),
        start=start,
        end=end,
        location=str(raw.get("location") or ""),
        description=str(raw.get("description") or ""),
        attendees=list(attendees),
        recurrence=recurrence,
    )


def _parse_dt(value, zone: ZoneInfo) -> datetime:
    if isinstance(value, datetime):
        return normalize(value, zone)
    if not value:
        raise ValueError("missing datetime")
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return normalize(parsed, zone)


class McpCalendarPort:
    """CalendarPort over a configured MCP server. Tool names live in YAML."""

    def __init__(self, mapping: dict, caller: ToolCaller, zone: ZoneInfo, *, ics_store=None) -> None:
        self.mapping = mapping
        self.caller = caller
        self.zone = zone
        self.ics_store = ics_store
        self.occurrence_scope = mapping.get("occurrence_scope", "exdate")
        self.constants = {"calendar_name": mapping.get("calendar_name", "")}

    def list_events(self, start: datetime, end: datetime) -> list[Event]:
        payload = self._call(
            "list_events",
            {"start": normalize(start, self.zone), "end": normalize(end, self.zone)},
        )
        events = events_from_payload(payload, self.zone)
        return _mark_series(events, self.zone)

    def get_event(self, event_id: str) -> Event:
        payload = self._call("get_event", {"event_id": event_id})
        event = event_from_payload(payload, self.zone)
        if event.recurrence != "weekly":
            window_end = event.start + __import__("datetime").timedelta(days=21)
            siblings = [item for item in self.list_events(event.start, window_end) if item.id == event.id]
            if len(siblings) >= 2:
                event.recurrence = "weekly"
                event.series_id = event.id
        return event

    def apply(self, op: Operation) -> Change:
        if op.op == "create":
            uid = created_uid(self._call("create_event", _create_values(op, self.zone)))
            return Change(created_ids=[uid])
        if op.event_id is None:
            raise ValueError("update and delete need event_id")
        master = self.get_event(op.event_id)
        if (
            self.occurrence_scope == "exdate"
            and op.scope == Scope.single
            and master.recurrence == "weekly"
            and self.ics_store is not None
        ):
            return self._apply_one_occurrence(op, master)
        if op.op == "delete":
            raw = self._read_raw(op.event_id)
            self._call("delete_event", {"event_id": op.event_id})
            return Change(raw_ics={op.event_id: raw} if raw else {}, restore=[] if raw else [master])
        self._call("update_event", _update_values(op, self.zone))
        return Change(restore=[master])

    def revert(self, change: Change) -> None:
        for created_id in change.created_ids:
            self._call("delete_event", {"event_id": created_id})
        for uid, ics in change.raw_ics.items():
            if self.ics_store is not None:
                self.ics_store.write(uid, ics)
        for event in change.restore:
            self._call(
                "update_event",
                {
                    "event_id": event.id,
                    "title": event.title,
                    "start": event.start,
                    "end": event.end,
                    "location": event.location,
                    "description": event.description,
                },
            )

    def reset(self) -> None:
        if self.ics_store is None:
            raise RuntimeError("this calendar binding has no reset hook")
        self.ics_store.reset()

    def _apply_one_occurrence(self, op: Operation, master: Event) -> Change:
        occurrence = normalize(op.occurrence_start or master.start, self.zone)
        raw = self.ics_store.read(master.id)
        self.ics_store.exclude(master.id, occurrence)
        created: list[str] = []
        if op.op == "update":
            duration = master.end - master.start
            start = normalize(op.start, self.zone) if op.start else occurrence
            end = normalize(op.end, self.zone) if op.end else start + duration
            uid = created_uid(
                self._call(
                    "create_event",
                    {
                        "title": op.title or master.title,
                        "start": start,
                        "end": end,
                        "location": op.location if op.location is not None else master.location,
                        "description": op.description if op.description is not None else master.description,
                        "attendees": op.attendees if op.attendees is not None else master.attendees,
                    },
                )
            )
            created.append(uid)
        return Change(created_ids=created, raw_ics={master.id: raw})

    def _read_raw(self, uid: str) -> str:
        if self.ics_store is None:
            return ""
        try:
            return self.ics_store.read(uid)
        except Exception:
            return ""

    def _call(self, logical_name: str, values: dict):
        spec = self.mapping["tools"][logical_name]
        arguments = build_arguments(spec, values, self.constants)
        text = self.caller(spec["name"], arguments)
        return parse_tool_payload(text)


def _create_values(op: Operation, zone: ZoneInfo) -> dict:
    return {
        "title": op.title or "",
        "start": normalize(op.start, zone),
        "end": normalize(op.end, zone),
        "location": op.location or "",
        "description": op.description or "",
        "attendees": op.attendees or [],
        "recurrence": op.recurrence,
    }


def _update_values(op: Operation, zone: ZoneInfo) -> dict:
    values = {"event_id": op.event_id}
    if op.title:
        values["title"] = op.title
    if op.start:
        values["start"] = normalize(op.start, zone)
    if op.end:
        values["end"] = normalize(op.end, zone)
    if op.location:
        values["location"] = op.location
    if op.description:
        values["description"] = op.description
    if op.scope:
        values["scope"] = op.scope.value
    if op.occurrence_start:
        values["occurrence_start"] = normalize(op.occurrence_start, zone)
    return values


def _mark_series(events: list[Event], zone: ZoneInfo) -> list[Event]:
    grouped: dict[str, list[Event]] = {}
    for event in events:
        grouped.setdefault(event.id, []).append(event)
    marked: list[Event] = []
    for items in grouped.values():
        series = len(items) >= 2 or any(item.recurrence == "weekly" for item in items)
        for item in items:
            if series:
                item.recurrence = "weekly"
                item.series_id = item.id
            item.occurrence_start = normalize(item.occurrence_start or item.start, zone)
            marked.append(item)
    marked.sort(key=lambda item: (item.start, item.title))
    return marked
