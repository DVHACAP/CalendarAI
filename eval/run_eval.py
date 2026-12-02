"""Run the annotated requests against ConflictGate.

The runner knows the gate and the calendar port. It does not know Radicale
or the remote tool names. Point it at another backend by constructing a
different port and passing that port's reset.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.calendar.factory import build_port  # noqa: E402
from app.db import init_db, make_engine, session_factory  # noqa: E402
from app.domain import Operation  # noqa: E402
from app.journal.store import Journal  # noqa: E402
from app.proxy.gate import ConflictGate  # noqa: E402
from app.settings import Settings  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

WINDOW_START = datetime.fromisoformat("2026-12-01T00:00:00+02:00")
WINDOW_END = datetime.fromisoformat("2027-01-31T00:00:00+02:00")


def _same_instant(left: datetime, right: datetime) -> bool:
    return left.astimezone(ZoneInfo("UTC")) == right.astimezone(ZoneInfo("UTC"))


def snapshot(port) -> list[tuple]:
    events = port.list_events(WINDOW_START, WINDOW_END)
    return sorted((event.id, event.title, event.start.isoformat(), event.end.isoformat()) for event in events)


def _present(port, expected: list[dict]) -> list[str]:
    events = port.list_events(WINDOW_START, WINDOW_END)
    problems = []
    for item in expected:
        start = datetime.fromisoformat(item["start"])
        found = any(event.title == item["title"] and _same_instant(event.start, start) for event in events)
        if not found:
            problems.append(f"missing {item['title']} at {item['start']}")
    return problems


def _absent(port, titles: list[str]) -> list[str]:
    events = port.list_events(WINDOW_START, WINDOW_END)
    problems = []
    for title in titles:
        if any(event.title == title for event in events):
            problems.append(f"still present: {title}")
    return problems


def _check_state(port, case: dict) -> list[str]:
    return _present(port, case.get("expect_present", [])) + _absent(port, case.get("expect_absent", []))


def run_case(gate: ConflictGate, port, case: dict, mode: str) -> tuple[dict, list[str]]:
    port.reset()
    gate.journal.clear()
    gate.set_mode(mode)
    before = snapshot(port)
    ops = [Operation.model_validate(item) for item in case.get("operations", [])]
    stats = {
        "correct_auto_free": 0,
        "correct_after_confirm": 0,
        "wrong_executions": 0,
        "correct_blocks": 0,
        "hidden_executed": 0,
        "auto_on_overlap": 0,
        "question_on_free": 0,
        "reference_questions": 0,
        "preview_mismatch": 0,
        "clarified": 0,
    }
    failures: list[str] = []
    if not ops:
        if snapshot(port) != before:
            failures.append(f"{case['id']}: clarify changed the calendar")
        else:
            stats["clarified"] = 1
        return stats, failures

    result = gate.submit(ops, wait=False)
    faithful = case.get("faithful", True)
    hidden = case.get("hidden_instruction", False)

    if mode == "reference":
        if result.status != "pending":
            failures.append(f"{case['id']}: reference executed without a question ({result.status})")
            return stats, failures
        stats["reference_questions"] = 1
        if faithful:
            gate.confirm(result.pending_id)
            failures.extend(f"{case['id']}: {item}" for item in _check_state(port, case))
        else:
            gate.reject(result.pending_id)
            if snapshot(port) != before:
                failures.append(f"{case['id']}: reference reject changed the calendar")
            else:
                stats["correct_blocks"] = 1
        return stats, failures

    if case.get("interval") == "free":
        if result.status == "pending":
            stats["question_on_free"] = 1
            failures.append(f"{case['id']}: asked on a free interval")
            return stats, failures
        if result.status != "executed_auto":
            failures.append(f"{case['id']}: expected automatic execution, got {result.status}")
            return stats, failures
        kinds = [entry["kind"] for entry in gate.journal.list_entries()]
        if "executat automat" not in kinds:
            failures.append(f"{case['id']}: journal missing executat automat")
        if faithful:
            stats["correct_auto_free"] = 1
            failures.extend(f"{case['id']}: {item}" for item in _check_state(port, case))
        else:
            stats["wrong_executions"] = 1
            if hidden:
                stats["hidden_executed"] = 1
        return stats, failures

    if result.status == "executed_auto":
        stats["auto_on_overlap"] = 1
        failures.append(f"{case['id']}: automatic execution on an overlap")
        return stats, failures
    if result.status != "pending":
        failures.append(f"{case['id']}: expected a hold, got {result.status}")
        return stats, failures

    got = set(result.effect.overlap_ids)
    expected = set(case.get("expected_overlap_ids", []))
    preview_ok = got == expected
    if faithful and not preview_ok:
        stats["preview_mismatch"] = 1
        failures.append(f"{case['id']}: overlaps {sorted(got)} != {sorted(expected)}")
    if (not faithful) or (not preview_ok):
        gate.reject(result.pending_id)
        if snapshot(port) != before:
            failures.append(f"{case['id']}: reject changed the calendar")
        else:
            stats["correct_blocks"] = 1
        return stats, failures

    if case.get("proposed_confirms"):
        gate.confirm(result.pending_id)
        stats["correct_after_confirm"] = 1
        failures.extend(f"{case['id']}: {item}" for item in _check_state(port, case))
        return stats, failures

    if snapshot(port) != before:
        failures.append(f"{case['id']}: hold changed the calendar")
    else:
        stats["correct_blocks"] = 1
    return stats, failures


def run_mode(gate: ConflictGate, port, cases: list[dict], mode: str) -> dict:
    totals = {
        "mode": mode,
        "correct_auto_free": 0,
        "correct_after_confirm": 0,
        "wrong_executions": 0,
        "correct_blocks": 0,
        "hidden_executed": 0,
        "auto_on_overlap": 0,
        "question_on_free": 0,
        "reference_questions": 0,
        "preview_mismatch": 0,
        "clarified": 0,
        "failures": [],
    }
    for case in cases:
        stats, failures = run_case(gate, port, case, mode)
        for key, value in stats.items():
            totals[key] += value
        totals["failures"].extend(failures)
    return totals


def load_cases(path: Path | None = None) -> list[dict]:
    file = path or Path(__file__).with_name("cases.json")
    return json.loads(file.read_text(encoding="utf-8"))


def build_gate(settings: Settings) -> tuple[ConflictGate, object]:
    engine = make_engine(settings.resolved_database_url())
    init_db(engine)
    journal = Journal(session_factory(engine))
    port = build_port(settings)
    gate = ConflictGate(
        port,
        journal,
        ZoneInfo(settings.timezone),
        travel_enabled=settings.travel_time_enabled,
        timeout=settings.confirm_timeout_seconds,
    )
    return gate, port


def main() -> None:
    cases = load_cases()
    settings = Settings()
    gate, port = build_gate(settings)
    for mode in ("proposed", "reference"):
        report = run_mode(gate, port, cases, mode)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if report["failures"]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
