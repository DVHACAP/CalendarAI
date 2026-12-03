"""Bucla de sugestii: la suprapunere, asistentul propune alternative.

Sport este miercuri 9 decembrie, 18:00-19:00. Înotul de la 18:30 se suprapune
cu el; 20:00-21:00 este liber, iar 06:00-07:00 este liber și el.
"""

import threading
import time
from datetime import datetime

import pytest

from app.calendar.memory import MemoryCalendar
from app.db import init_db, make_engine, session_factory
from app.domain import Operation
from app.journal.store import Journal
from app.proxy.gate import ConflictGate
from app.settings import REPO_ROOT
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Europe/Bucharest")


def _gate(tmp_path, max_suggestions=10):
    engine = make_engine(f"sqlite:///{(tmp_path / 'gate.db').as_posix()}")
    init_db(engine)
    port = MemoryCalendar(REPO_ROOT / "data" / "seed", ZONE)
    port.reset()
    return ConflictGate(port, Journal(session_factory(engine)), ZONE, timeout=2, max_suggestions=max_suggestions)


@pytest.fixture
def gate(tmp_path):
    return _gate(tmp_path)


def _dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _swim(start: str, end: str) -> list[Operation]:
    return [Operation(op="create", title="Inot", start=_dt(f"2026-12-09T{start}:00+02:00"), end=_dt(f"2026-12-09T{end}:00+02:00"))]


def _titles_on_wednesday(gate) -> list[str]:
    events = gate.port.list_events(_dt("2026-12-09T00:00:00+02:00"), _dt("2026-12-10T00:00:00+02:00"))
    return [event.title for event in events]


def _kinds(gate) -> list[str]:
    return [item["kind"] for item in gate.journal.list_entries()]


def test_agent_overlap_opens_a_conflict_and_writes_nothing(gate):
    result = gate.submit_agent(_swim("18:30", "19:30"), wait=False)
    assert result.status == "conflict"
    assert result.conflict is not None
    assert result.conflict.attempts_left == 10
    assert "sport@demo" in [hit.event_id for hit in result.conflict.original_overlaps]
    assert "Inot" not in _titles_on_wednesday(gate)
    assert gate.journal.list_pending() == []
    assert _kinds(gate) == ["propus", "suprapunere"]


def test_agent_free_slot_still_executes_automatically(gate):
    result = gate.submit_agent(_swim("20:00", "21:00"), wait=False)
    assert result.status == "executed_auto"
    assert "Inot" in _titles_on_wednesday(gate)


def test_reference_mode_keeps_the_generic_question(gate):
    gate.set_mode("reference")
    result = gate.submit_agent(_swim("18:30", "19:30"), wait=False)
    assert result.status == "pending"
    assert result.conflict is None
    assert result.message == "Continui? Da sau nu"


def test_free_suggestion_waits_for_the_human_and_confirm_executes(gate):
    conflict = gate.submit_agent(_swim("18:30", "19:30"), wait=False).conflict
    pending = gate.suggest(conflict.conflict_id, _swim("20:00", "21:00"), reason="Seara e liberă.", wait=False)
    assert pending.status == "pending"
    info = gate.conflict_info(pending.request_id)
    assert info["attempts"] == 1 and info["reason"] == "Seara e liberă."
    assert "Inot" not in _titles_on_wednesday(gate)
    gate.confirm(pending.pending_id)
    assert "Inot" in _titles_on_wednesday(gate)
    assert gate.journal.get_conflict(conflict.conflict_id)["status"] == "resolved"
    assert _kinds(gate)[-3:] == ["sugestie", "confirmat", "executat"]
    gate.undo()
    assert "Inot" not in _titles_on_wednesday(gate)


def test_overlapping_suggestion_never_reaches_the_human(gate):
    conflict = gate.submit_agent(_swim("18:30", "19:30"), wait=False).conflict
    result = gate.suggest(conflict.conflict_id, _swim("18:45", "19:45"), wait=False)
    assert result.status == "still_overlaps"
    assert result.conflict.attempts_left == 9
    assert gate.journal.list_pending() == []
    assert _kinds(gate)[-1] == "sugestie suprapusă"


def test_rejected_suggestion_cannot_be_repeated(gate):
    conflict = gate.submit_agent(_swim("18:30", "19:30"), wait=False).conflict
    pending = gate.suggest(conflict.conflict_id, _swim("20:00", "21:00"), wait=False)
    gate.reject(pending.pending_id)
    with pytest.raises(ValueError, match="a mai fost propusă"):
        gate.suggest(conflict.conflict_id, _swim("20:00", "21:00"), wait=False)
    with pytest.raises(ValueError, match="identică cu cererea originală"):
        gate.suggest(conflict.conflict_id, _swim("18:30", "19:30"), wait=False)
    stored = gate.journal.get_conflict(conflict.conflict_id)
    assert stored["status"] == "open" and stored["attempts"] == 1


def test_one_suggestion_at_a_time(gate):
    conflict = gate.submit_agent(_swim("18:30", "19:30"), wait=False).conflict
    gate.suggest(conflict.conflict_id, _swim("20:00", "21:00"), wait=False)
    with pytest.raises(ValueError, match="așteaptă deja"):
        gate.suggest(conflict.conflict_id, _swim("06:00", "07:00"), wait=False)


def test_gives_up_after_the_last_attempt(tmp_path):
    gate = _gate(tmp_path, max_suggestions=3)
    conflict = gate.submit_agent(_swim("18:30", "19:30"), wait=False).conflict
    for start, end in (("20:00", "21:00"), ("06:00", "07:00")):
        pending = gate.suggest(conflict.conflict_id, _swim(start, end), wait=False)
        gate.reject(pending.pending_id)
    last = gate.suggest(conflict.conflict_id, _swim("18:15", "19:15"), wait=False)
    assert last.status == "abandoned"
    assert gate.journal.get_conflict(conflict.conflict_id)["status"] == "abandoned"
    assert _kinds(gate)[-1] == "renunțat"
    assert "Inot" not in _titles_on_wednesday(gate)
    with pytest.raises(ValueError, match="s-a încheiat"):
        gate.suggest(conflict.conflict_id, _swim("21:00", "22:00"), wait=False)


def test_human_can_stop_the_loop(gate):
    conflict = gate.submit_agent(_swim("18:30", "19:30"), wait=False).conflict
    gate.suggest(conflict.conflict_id, _swim("20:00", "21:00"), wait=False)
    gate.abandon(conflict.conflict_id)
    assert gate.journal.list_pending() == []
    assert gate.journal.get_conflict(conflict.conflict_id)["status"] == "abandoned"
    assert "Inot" not in _titles_on_wednesday(gate)


def test_waiting_suggestion_reports_rejection_and_attempts_left(gate):
    conflict = gate.submit_agent(_swim("18:30", "19:30"), wait=False).conflict
    out = {}

    def run():
        out["result"] = gate.suggest(conflict.conflict_id, _swim("20:00", "21:00"), wait=True)

    worker = threading.Thread(target=run)
    worker.start()
    for _ in range(100):
        rows = gate.journal.list_pending()
        if rows:
            break
        time.sleep(0.02)
    gate.reject(rows[0]["id"])
    worker.join(timeout=5)
    result = out["result"]
    assert result.status == "rejected"
    assert result.conflict.attempts_left == 9
    assert "diferită" in result.message


def test_silence_expires_the_whole_conflict(gate):
    conflict = gate.submit_agent(_swim("18:30", "19:30"), wait=False).conflict
    result = gate.suggest(conflict.conflict_id, _swim("20:00", "21:00"), wait=True, timeout=0.2)
    assert result.status == "expired"
    assert gate.journal.get_conflict(conflict.conflict_id)["status"] == "expired"
    assert "Inot" not in _titles_on_wednesday(gate)


def _next_wednesday_titles(gate) -> list[str]:
    events = gate.port.list_events(_dt("2026-12-16T00:00:00+02:00"), _dt("2026-12-17T00:00:00+02:00"))
    return [event.title for event in events]


def test_conflict_tells_the_assistant_what_would_be_deleted(gate):
    result = gate.submit_agent(_swim("18:30", "19:30"), wait=False)
    assert "se vor șterge: Sport 09.12 18:00–19:00, Intalnire parteneri 09.12 19:00–20:00" in result.message


def test_pending_suggestion_previews_the_replacement(gate):
    conflict = gate.submit_agent(_swim("18:30", "19:30"), wait=False).conflict
    gate.suggest(conflict.conflict_id, _swim("20:00", "21:00"), wait=False)
    row = gate.journal.list_pending()[0]
    preview = gate.replace_preview(row)
    assert [hit["event_id"] for hit in preview] == ["sport@demo", "parteneri@demo"]


def test_human_keeps_the_requested_time_and_overlaps_are_deleted(gate):
    conflict = gate.submit_agent(_swim("18:30", "19:30"), wait=False).conflict
    out = {}

    def run():
        out["result"] = gate.suggest(conflict.conflict_id, _swim("20:00", "21:00"), wait=True)

    worker = threading.Thread(target=run)
    worker.start()
    for _ in range(100):
        rows = gate.journal.list_pending()
        if rows:
            break
        time.sleep(0.02)
    replaced = gate.replace(rows[0]["id"])
    worker.join(timeout=5)
    assert replaced.status == "replaced"
    titles = _titles_on_wednesday(gate)
    assert "Inot" in titles
    assert "Sport" not in titles and "Intalnire parteneri" not in titles
    # Doar apariția de miercuri 9 se șterge; seria continuă.
    assert "Sport" in _next_wednesday_titles(gate)
    events = gate.port.list_events(_dt("2026-12-09T00:00:00+02:00"), _dt("2026-12-10T00:00:00+02:00"))
    swim = next(event for event in events if event.title == "Inot")
    assert swim.start == _dt("2026-12-09T18:30:00+02:00")
    result = out["result"]
    assert result.status == "replaced"
    assert "Sport" in result.message and "Nu mai propune" in result.message
    assert gate.journal.get_conflict(conflict.conflict_id)["status"] == "resolved"
    gate.undo()
    titles = _titles_on_wednesday(gate)
    assert "Inot" not in titles and "Sport" in titles and "Intalnire parteneri" in titles


def test_manual_overlap_can_be_replaced(gate):
    result = gate.submit(_swim("18:10", "18:50"), wait=False)
    assert result.status == "pending"
    row = gate.journal.list_pending()[0]
    assert [hit["event_id"] for hit in gate.replace_preview(row)] == ["sport@demo"]
    gate.replace(result.pending_id)
    titles = _titles_on_wednesday(gate)
    assert "Inot" in titles and "Sport" not in titles
    with pytest.raises(LookupError):
        gate.replace(result.pending_id)


def test_reference_mode_has_no_replacement(gate):
    gate.set_mode("reference")
    gate.submit(_swim("18:10", "18:50"), wait=False)
    assert gate.replace_preview(gate.journal.list_pending()[0]) is None
