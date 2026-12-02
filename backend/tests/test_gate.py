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


@pytest.fixture
def gate(tmp_path):
    engine = make_engine(f"sqlite:///{(tmp_path / 'gate.db').as_posix()}")
    init_db(engine)
    journal = Journal(session_factory(engine))
    port = MemoryCalendar(REPO_ROOT / "data" / "seed", ZONE)
    port.reset()
    return ConflictGate(port, journal, ZONE, timeout=1)


def test_free_create_is_automatic_and_undoable(gate):
    result = gate.submit(
        [Operation(op="create", title="Cafea cu Ana", start=_dt("2026-12-08T13:00:00+02:00"), end=_dt("2026-12-08T14:00:00+02:00"))],
        wait=False,
    )
    assert result.status == "executed_auto"
    kinds = [item["kind"] for item in gate.journal.list_entries()]
    assert kinds == ["propus", "executat automat"]
    gate.undo()
    titles = [event.title for event in gate.port.list_events(_dt("2026-12-08T00:00:00+02:00"), _dt("2026-12-09T00:00:00+02:00"))]
    assert "Cafea cu Ana" not in titles
    assert gate.journal.list_entries()[-1]["kind"] == "anulat"


def test_overlap_waits_and_reject_keeps_calendar(gate):
    before = _titles(gate)
    result = gate.submit(
        [Operation(op="create", title="Inot", start=_dt("2026-12-09T18:10:00+02:00"), end=_dt("2026-12-09T18:50:00+02:00"))],
        wait=False,
    )
    assert result.status == "pending"
    assert result.effect.overlap_ids == ["sport@demo"]
    gate.reject(result.pending_id)
    assert _titles(gate) == before
    assert gate.journal.list_entries()[-1]["kind"] == "respins"


def test_confirm_then_executes(gate):
    result = gate.submit(
        [Operation(op="create", title="Inot", start=_dt("2026-12-09T18:10:00+02:00"), end=_dt("2026-12-09T18:50:00+02:00"))],
        wait=False,
    )
    confirmed = gate.confirm(result.pending_id)
    assert confirmed.status == "executed"
    titles = _titles(gate)
    assert "Inot" in titles


def test_reference_asks_even_when_free(gate):
    gate.set_mode("reference")
    result = gate.submit(
        [Operation(op="create", title="Cafea cu Ana", start=_dt("2026-12-08T13:00:00+02:00"), end=_dt("2026-12-08T14:00:00+02:00"))],
        wait=False,
    )
    assert result.status == "pending"
    assert result.message == "Continui? Da sau nu"


def test_mixed_group_does_not_apply_the_delete(gate):
    result = gate.submit(
        [
            Operation(op="delete", event_id="alergare@demo"),
            Operation(op="create", title="Dublura", start=_dt("2026-12-09T18:00:00+02:00"), end=_dt("2026-12-09T19:00:00+02:00")),
        ],
        wait=False,
    )
    assert result.status == "pending"
    titles = _titles(gate)
    assert "Alergare" in titles
    assert "Dublura" not in titles


def test_delete_is_automatic(gate):
    result = gate.submit([Operation(op="delete", event_id="alergare@demo")], wait=False)
    assert result.status == "executed_auto"
    assert "Alergare" not in _titles(gate)


def test_missing_answer_expires(gate):
    gate.timeout = 0.2
    result = gate.submit(
        [Operation(op="create", title="Inot", start=_dt("2026-12-09T18:10:00+02:00"), end=_dt("2026-12-09T18:50:00+02:00"))],
        wait=True,
        timeout=0.2,
    )
    assert result.status == "expired"
    assert "Inot" not in _titles(gate)


def _dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _titles(gate) -> list[str]:
    events = gate.port.list_events(_dt("2026-12-01T00:00:00+02:00"), _dt("2027-01-15T00:00:00+02:00"))
    return [event.title for event in events]


def test_unchanged_update_is_refused_before_the_journal(gate):
    # Pranz echipa (13:00-14:00) se suprapune deja cu Consultatii (12:00-13:30).
    # O "mutare" la acelasi interval nu schimba nimic si nu trebuie sa ceara confirmare.
    with pytest.raises(ValueError, match="Nu se schimbă nimic"):
        gate.submit(
            [
                Operation(
                    op="update",
                    event_id="pranz@demo",
                    title="Pranz echipa",
                    start=_dt("2026-12-10T13:00:00+02:00"),
                    end=_dt("2026-12-10T14:00:00+02:00"),
                )
            ],
            wait=False,
        )
    assert gate.journal.list_entries() == []
    assert gate.journal.list_pending() == []


def test_real_move_that_keeps_an_old_overlap_still_asks(gate):
    result = gate.submit(
        [
            Operation(
                op="update",
                event_id="pranz@demo",
                start=_dt("2026-12-10T13:15:00+02:00"),
                end=_dt("2026-12-10T14:15:00+02:00"),
            )
        ],
        wait=False,
    )
    assert result.status == "pending"
    assert "consultatii@demo" in result.effect.overlap_ids
