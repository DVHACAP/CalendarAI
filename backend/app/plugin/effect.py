from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.calendar.memory import normalize
from app.domain import Effect, Event, Operation, OverlapHit, Scope, TargetView
from app.plugin.overlap import intervals_overlap
from app.plugin.travel import travel_warnings


class Slot:
    def __init__(
        self,
        event_id: str,
        title: str,
        start: datetime,
        end: datetime,
        occurrence_start: datetime,
        series_id: str | None,
        group_index: int | None = None,
    ) -> None:
        self.event_id = event_id
        self.title = title
        self.start = start
        self.end = end
        self.occurrence_start = occurrence_start
        self.series_id = series_id
        self.group_index = group_index


def build_effect(port, ops: list[Operation], zone: ZoneInfo, travel_enabled: bool) -> Effect:
    if not ops:
        return Effect()
    window_start, window_end = _horizon(port, ops, zone)
    existing = port.list_events(window_start, window_end)
    busy = [_from_event(event, zone) for event in existing]
    freed_keys: set[tuple[str, datetime]] = set()
    for op in ops:
        if op.op in ("update", "delete") and op.event_id:
            for slot in _affected(busy, op, port, zone):
                freed_keys.add((slot.event_id, normalize(slot.occurrence_start, zone)))
    remaining = [
        slot
        for slot in busy
        if (slot.event_id, normalize(slot.occurrence_start, zone)) not in freed_keys
    ]
    targets: list[TargetView] = []
    proposed: list[Slot] = []
    for index, op in enumerate(ops):
        target, slots = _propose(op, port, busy, index, zone)
        targets.append(target)
        proposed.extend(slots)
    overlaps = _collect_overlaps(proposed, remaining)
    return Effect(targets=targets, overlaps=overlaps, warnings=travel_warnings(travel_enabled))


def _horizon(port, ops: list[Operation], zone: ZoneInfo) -> tuple[datetime, datetime]:
    moments: list[datetime] = []
    for op in ops:
        for value in (op.start, op.end, op.occurrence_start):
            if value is not None:
                moments.append(normalize(value, zone))
        if op.event_id:
            try:
                event = port.get_event(op.event_id)
            except KeyError:
                continue
            moments.append(normalize(event.start, zone))
            moments.append(normalize(event.end, zone))
    if not moments:
        now = datetime.now(zone)
        return now - timedelta(days=1), now + timedelta(weeks=8)
    return min(moments) - timedelta(days=1), max(moments) + timedelta(weeks=8)


def _from_event(event: Event, zone: ZoneInfo) -> Slot:
    start = normalize(event.start, zone)
    occurrence = normalize(event.occurrence_start or event.start, zone)
    return Slot(
        event_id=event.id,
        title=event.title,
        start=start,
        end=normalize(event.end, zone),
        occurrence_start=occurrence,
        series_id=event.series_id,
    )


def _affected(busy: list[Slot], op: Operation, port, zone: ZoneInfo) -> list[Slot]:
    try:
        master = port.get_event(op.event_id)
    except KeyError:
        return []
    recurring = master.recurrence == "weekly"
    if op.scope == Scope.series or not recurring:
        return [
            slot
            for slot in busy
            if slot.event_id == op.event_id or slot.series_id == op.event_id
        ]
    occurrence = normalize(op.occurrence_start or master.start, zone)
    return [
        slot
        for slot in busy
        if slot.event_id == op.event_id and normalize(slot.occurrence_start, zone) == occurrence
    ]


def _propose(op: Operation, port, busy: list[Slot], index: int, zone: ZoneInfo) -> tuple[TargetView, list[Slot]]:
    if op.op == "create":
        return _propose_create(op, index, zone)
    master = _optional_event(port, op.event_id)
    title = op.title or (master.title if master else op.event_id or "")
    scope = op.scope.value
    old_start, old_end = _old_interval(op, master, busy, zone)
    if op.op == "delete":
        target = TargetView(
            op="delete",
            event_id=op.event_id,
            title=title,
            scope=scope,
            old_start=old_start,
            old_end=old_end,
        )
        return target, []
    slots = _update_slots(op, master, index, zone)
    new_start = slots[0].start if slots else op.start
    new_end = slots[0].end if slots else op.end
    if op.scope == Scope.series and slots:
        new_start = slots[0].start
        new_end = slots[0].end
    target = TargetView(
        op="update",
        event_id=op.event_id,
        title=title,
        scope=scope,
        old_start=old_start,
        old_end=old_end,
        new_start=new_start,
        new_end=new_end,
    )
    return target, slots


def _propose_create(op: Operation, index: int, zone: ZoneInfo) -> tuple[TargetView, list[Slot]]:
    if op.start is None or op.end is None:
        raise ValueError("create needs start and end")
    start = normalize(op.start, zone)
    end = normalize(op.end, zone)
    title = op.title or ""
    slots = _repeat(f"proposed:{index}", title, start, end, op.recurrence, op.recurrence_until, index, zone)
    target = TargetView(
        op="create",
        title=title,
        scope="series" if op.recurrence == "weekly" else "single",
        new_start=start,
        new_end=end,
    )
    return target, slots


def _update_slots(op: Operation, master: Event | None, index: int, zone: ZoneInfo) -> list[Slot]:
    if master is None or op.start is None:
        return []
    duration = master.end - master.start
    start = normalize(op.start, zone)
    end = normalize(op.end, zone) if op.end else start + duration
    title = op.title or master.title
    event_id = master.id
    if op.scope == Scope.single or master.recurrence != "weekly":
        return [
            Slot(event_id, title, start, end, start, master.series_id, index),
        ]
    until = master.recurrence_until
    return _repeat(event_id, title, start, end, "weekly", until, index, zone, series_id=master.id)


def _repeat(
    event_id: str,
    title: str,
    start: datetime,
    end: datetime,
    recurrence: str | None,
    until: datetime | None,
    index: int,
    zone: ZoneInfo,
    series_id: str | None = None,
) -> list[Slot]:
    if recurrence != "weekly":
        return [Slot(event_id, title, start, end, start, series_id, index)]
    duration = end - start
    cursor = start
    limit = normalize(until, zone) if until else None
    slots: list[Slot] = []
    for _ in range(8):
        if limit is not None and cursor > limit:
            break
        slots.append(
            Slot(event_id, title, cursor, cursor + duration, cursor, series_id or event_id, index)
        )
        cursor = cursor + timedelta(days=7)
    return slots


def _old_interval(op: Operation, master: Event | None, busy: list[Slot], zone: ZoneInfo):
    if master is None:
        return None, None
    if op.scope == Scope.single and master.recurrence == "weekly":
        occurrence = normalize(op.occurrence_start or master.start, zone)
        for slot in busy:
            if slot.event_id == master.id and normalize(slot.occurrence_start, zone) == occurrence:
                return slot.start, slot.end
        return occurrence, occurrence + (master.end - master.start)
    return normalize(master.start, zone), normalize(master.end, zone)


def _optional_event(port, event_id: str | None) -> Event | None:
    if not event_id:
        return None
    try:
        return port.get_event(event_id)
    except KeyError:
        return None


def _collect_overlaps(proposed: list[Slot], remaining: list[Slot]) -> list[OverlapHit]:
    hits: list[OverlapHit] = []
    seen: set[tuple[str, datetime]] = set()

    def add(event_id: str, title: str, start: datetime, end: datetime, series_id: str | None) -> None:
        key = (event_id, start)
        if key in seen:
            return
        seen.add(key)
        hits.append(OverlapHit(event_id=event_id, title=title, start=start, end=end, series_id=series_id))

    for slot in proposed:
        for other in remaining:
            if intervals_overlap(slot.start, slot.end, other.start, other.end):
                add(other.event_id, other.title, other.start, other.end, other.series_id)
        for other in proposed:
            if other.group_index == slot.group_index:
                continue
            if slot.group_index is not None and other.group_index is not None and other.group_index < slot.group_index:
                continue
            if intervals_overlap(slot.start, slot.end, other.start, other.end):
                add(other.event_id, other.title, other.start, other.end, other.series_id)
    return hits


def unchanged_updates(port, ops: list[Operation], effect: Effect, zone: ZoneInfo) -> list[str]:
    """Titlurile mutărilor care nu schimbă nimic: același interval și aceleași câmpuri.

    O asemenea operație nu are ce executa, dar ar putea totuși „lovi” o
    suprapunere care exista deja în calendar și ar cere o confirmare fără sens.
    """
    names: list[str] = []
    for op, target in zip(ops, effect.targets):
        if op.op != "update" or target.old_start is None or target.new_start is None:
            continue
        master = _optional_event(port, op.event_id)
        if master is None:
            continue
        same_time = (
            normalize(target.old_start, zone) == normalize(target.new_start, zone)
            and target.old_end is not None
            and target.new_end is not None
            and normalize(target.old_end, zone) == normalize(target.new_end, zone)
        )
        same_fields = all(
            value is None or value == current
            for value, current in (
                (op.title, master.title),
                (op.location, master.location),
                (op.description, master.description),
                (op.attendees, master.attendees),
            )
        )
        if same_time and same_fields:
            names.append(target.title)
    return names
