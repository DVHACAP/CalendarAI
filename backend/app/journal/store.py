from __future__ import annotations

import json
from contextlib import contextmanager
from datetime import datetime, timezone

from app.db import ConflictRow, PendingRow, UndoRow, JournalRow
from app.domain import Change, Effect, Operation


class Journal:
    def __init__(self, sessions) -> None:
        self._sessions = sessions

    @contextmanager
    def _session(self):
        session = self._sessions()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def add(self, *, kind: str, mode: str, request_id: str, summary: str, payload: dict | None = None) -> int:
        with self._session() as session:
            row = JournalRow(
                ts=datetime.now(timezone.utc).isoformat(),
                kind=kind,
                mode=mode,
                request_id=request_id,
                summary=summary,
                payload=json.dumps(payload or {}, ensure_ascii=False),
            )
            session.add(row)
            session.flush()
            return row.id

    def list_entries(self) -> list[dict]:
        with self._session() as session:
            rows = session.query(JournalRow).order_by(JournalRow.id.asc()).all()
            return [
                {
                    "id": row.id,
                    "ts": row.ts,
                    "kind": row.kind,
                    "mode": row.mode,
                    "request_id": row.request_id,
                    "summary": row.summary,
                }
                for row in rows
            ]

    def create_pending(
        self,
        *,
        request_id: str,
        mode: str,
        effect: Effect,
        ops: list[Operation],
        message: str,
    ) -> int:
        with self._session() as session:
            row = PendingRow(
                request_id=request_id,
                mode=mode,
                status="pending",
                effect_json=effect.model_dump_json(),
                ops_json=json.dumps([op.model_dump(mode="json") for op in ops], ensure_ascii=False),
                message=message,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            session.add(row)
            session.flush()
            return row.id

    def get_pending(self, pending_id: int) -> dict | None:
        with self._session() as session:
            row = session.get(PendingRow, pending_id)
            if row is None:
                return None
            return _pending_dict(row)

    def list_pending(self) -> list[dict]:
        with self._session() as session:
            rows = (
                session.query(PendingRow)
                .filter(PendingRow.status == "pending")
                .order_by(PendingRow.id.asc())
                .all()
            )
            return [_pending_dict(row) for row in rows]

    def set_status(self, pending_id: int, status: str) -> bool:
        with self._session() as session:
            row = session.get(PendingRow, pending_id)
            if row is None or row.status != "pending":
                return False
            row.status = status
            return True

    def force_status(self, pending_id: int, status: str) -> None:
        with self._session() as session:
            row = session.get(PendingRow, pending_id)
            if row is not None:
                row.status = status

    def load_ops(self, pending_id: int) -> tuple[list[Operation], Effect, str, str]:
        with self._session() as session:
            row = session.get(PendingRow, pending_id)
            if row is None:
                raise KeyError(pending_id)
            ops = [Operation.model_validate(item) for item in json.loads(row.ops_json)]
            effect = Effect.model_validate_json(row.effect_json)
            return ops, effect, row.mode, row.request_id

    def push_undo(self, request_id: str, changes: list[Change]) -> None:
        with self._session() as session:
            session.add(
                UndoRow(
                    request_id=request_id,
                    changes_json=json.dumps([change.model_dump(mode="json") for change in changes], ensure_ascii=False),
                    undone=0,
                    created_at=datetime.now(timezone.utc).isoformat(),
                )
            )

    def pop_undo(self) -> tuple[str, list[Change]] | None:
        with self._session() as session:
            row = (
                session.query(UndoRow)
                .filter(UndoRow.undone == 0)
                .order_by(UndoRow.id.desc())
                .first()
            )
            if row is None:
                return None
            row.undone = 1
            changes = [Change.model_validate(item) for item in json.loads(row.changes_json)]
            return row.request_id, changes

    def can_undo(self) -> bool:
        with self._session() as session:
            row = session.query(UndoRow).filter(UndoRow.undone == 0).first()
            return row is not None

    def clear(self) -> None:
        with self._session() as session:
            session.query(JournalRow).delete()
            session.query(PendingRow).delete()
            session.query(UndoRow).delete()
            session.query(ConflictRow).delete()

    # --- bucla de sugestii -------------------------------------------------

    def create_conflict(self, *, request_id: str, ops: list[Operation], effect: Effect, max_attempts: int) -> int:
        with self._session() as session:
            row = ConflictRow(
                request_id=request_id,
                status="open",
                original_ops_json=json.dumps([op.model_dump(mode="json") for op in ops], ensure_ascii=False),
                original_effect_json=effect.model_dump_json(),
                attempts=0,
                max_attempts=max_attempts,
                rejected_json="[]",
                reason="",
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            session.add(row)
            session.flush()
            return row.id

    def get_conflict(self, conflict_id: int) -> dict | None:
        with self._session() as session:
            row = session.get(ConflictRow, conflict_id)
            return _conflict_dict(row) if row else None

    def conflict_for_request(self, request_id: str) -> dict | None:
        with self._session() as session:
            row = (
                session.query(ConflictRow)
                .filter(ConflictRow.request_id == request_id)
                .order_by(ConflictRow.id.desc())
                .first()
            )
            return _conflict_dict(row) if row else None

    def update_conflict(
        self,
        conflict_id: int,
        *,
        status: str | None = None,
        attempts: int | None = None,
        reason: str | None = None,
        add_rejected: list[dict] | None = None,
    ) -> dict:
        with self._session() as session:
            row = session.get(ConflictRow, conflict_id)
            if row is None:
                raise KeyError(conflict_id)
            if status is not None:
                row.status = status
            if attempts is not None:
                row.attempts = attempts
            if reason is not None:
                row.reason = reason
            if add_rejected is not None:
                rejected = json.loads(row.rejected_json or "[]")
                rejected.append(add_rejected)
                row.rejected_json = json.dumps(rejected, ensure_ascii=False)
            session.flush()
            return _conflict_dict(row)


def _pending_dict(row: PendingRow) -> dict:
    return {
        "id": row.id,
        "request_id": row.request_id,
        "mode": row.mode,
        "status": row.status,
        "message": row.message,
        "created_at": row.created_at,
        "effect": json.loads(row.effect_json),
    }


def _conflict_dict(row: ConflictRow) -> dict:
    return {
        "id": row.id,
        "request_id": row.request_id,
        "status": row.status,
        "original_ops": json.loads(row.original_ops_json),
        "original_effect": json.loads(row.original_effect_json),
        "attempts": row.attempts,
        "max_attempts": row.max_attempts,
        "rejected": json.loads(row.rejected_json or "[]"),
        "reason": row.reason or "",
    }
