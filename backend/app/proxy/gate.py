from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.domain import ConflictView, Effect, OverlapHit, Operation, Scope, SubmitResult, TargetView
from app.journal.store import Journal
from app.plugin.effect import build_effect, unchanged_updates


class ConflictGate:
    """Poarta dintre asistent și calendar.

    Două căi de scriere:

    - ``submit``: un grup trimis de om (formularul manual) sau de evaluator. Pe
      interval liber se execută singur; la suprapunere așteaptă confirmarea.
    - ``submit_agent``: un grup trimis de asistent. În modul propus, o
      suprapunere nu ajunge la om: se deschide un conflict, iar asistentul
      trebuie să propună alternative cu ``suggest``. Omul confirmă sau respinge
      fiecare sugestie; după ``max_suggestions`` sugestii asistentul renunță și
      nimic nu se adaugă. În modul referință, ``submit_agent`` este ``submit``.
    """

    def __init__(
        self,
        port,
        journal: Journal,
        zone: ZoneInfo,
        *,
        travel_enabled: bool = False,
        timeout: float = 120,
        max_suggestions: int = 10,
    ) -> None:
        self.port = port
        self.journal = journal
        self.zone = zone
        self.travel_enabled = travel_enabled
        self.timeout = timeout
        self.max_suggestions = max_suggestions
        self.mode = "proposed"
        self._lock = threading.Lock()
        self._waiters: dict[int, threading.Event] = {}
        # Ce s-a șters la o înlocuire, pentru mesajul către asistentul care așteaptă.
        self._replaced_names: dict[int, str] = {}
        # Ce ar șterge înlocuirea, pe cerere în așteptare (pagina întreabă în fiecare secundă).
        self._replace_preview: dict[int, list[OverlapHit]] = {}

    def set_mode(self, mode: str) -> None:
        if mode not in ("proposed", "reference"):
            raise ValueError(mode)
        self.mode = mode

    # --- scrieri ------------------------------------------------------------

    def submit(self, ops: list[Operation], *, wait: bool = True, timeout: float | None = None) -> SubmitResult:
        effect = self._effect(ops)
        request_id = _new_request_id()
        mode = self.mode
        self._log_proposed(ops, effect, mode, request_id)
        needs_confirm = mode == "reference" or _blocked(effect)
        if not needs_confirm:
            return self._execute_auto(ops, effect, mode, request_id)
        message = "Continui? Da sau nu" if mode == "reference" else _conflict_message(effect)
        pending_id = self.journal.create_pending(
            request_id=request_id, mode=mode, effect=effect, ops=ops, message=message
        )
        if not wait:
            return SubmitResult(
                status="pending",
                pending_id=pending_id,
                effect=effect,
                message=message,
                mode=mode,
                request_id=request_id,
            )
        return self._wait(pending_id, ops, effect, message, mode, request_id, timeout)

    def submit_agent(self, ops: list[Operation], *, wait: bool = True, timeout: float | None = None) -> SubmitResult:
        if self.mode != "proposed":
            return self.submit(ops, wait=wait, timeout=timeout)
        effect = self._effect(ops)
        request_id = _new_request_id()
        mode = self.mode
        self._log_proposed(ops, effect, mode, request_id)
        if not _blocked(effect):
            return self._execute_auto(ops, effect, mode, request_id)
        names = _overlap_names(effect)
        self.journal.add(
            kind="suprapunere",
            mode=mode,
            request_id=request_id,
            summary=f"{_summary(ops)} · se suprapune cu {names}",
            payload={"overlap_ids": effect.overlap_ids},
        )
        conflict_id = self.journal.create_conflict(
            request_id=request_id, ops=ops, effect=effect, max_attempts=self.max_suggestions
        )
        conflict = self.journal.get_conflict(conflict_id)
        _, _, removed = self.replacement_plan(ops)
        consequence = (
            f" Dacă utilizatorul păstrează ora cerută, se vor șterge: {_hit_list(removed, self.zone)}; "
            "pagina îi arată asta și îl întreabă dacă e sigur, lângă sugestia ta."
            if removed
            else ""
        )
        return SubmitResult(
            status="conflict",
            effect=effect,
            message=(
                f"Suprapunere cu {names}. Nimic nu s-a scris.{consequence} Propune o alternativă care evită "
                f"suprapunerea, cu suggest_alternative(conflict_id={conflict_id}); ai {self.max_suggestions} încercări."
            ),
            mode=mode,
            request_id=request_id,
            conflict=_conflict_view(conflict),
        )

    def suggest(
        self,
        conflict_id: int,
        ops: list[Operation],
        *,
        reason: str = "",
        wait: bool = True,
        timeout: float | None = None,
    ) -> SubmitResult:
        conflict = self.journal.get_conflict(conflict_id)
        if conflict is None:
            raise LookupError(f"Nu există conflictul {conflict_id}.")
        if conflict["status"] != "open":
            raise ValueError(
                f"Conflictul {conflict_id} s-a încheiat ({_CONFLICT_STATUS[conflict['status']]}). Nu mai propune nimic pentru el."
            )
        if self._has_pending(conflict["request_id"]):
            raise ValueError("O sugestie pentru acest conflict așteaptă deja decizia utilizatorului.")
        if not ops:
            raise ValueError("Sugestia nu conține nicio operație.")
        key = _ops_key(ops)
        if key == _ops_key_raw(conflict["original_ops"]):
            raise ValueError("Sugestia este identică cu cererea originală, care se suprapune. Propune altceva.")
        if any(key == _ops_key_raw(previous) for previous in conflict["rejected"]):
            raise ValueError("Sugestia a mai fost propusă și refuzată. Propune o variantă diferită.")
        effect = self._effect(ops)
        attempt = conflict["attempts"] + 1
        mode = self.mode
        request_id = conflict["request_id"]
        self.journal.update_conflict(conflict_id, attempts=attempt, reason=reason.strip())
        label = f"Sugestia {attempt} din {conflict['max_attempts']}: {_summary_with_time(ops, self.zone)}"
        self.journal.add(
            kind="sugestie",
            mode=mode,
            request_id=request_id,
            summary=label,
            payload={"overlap_ids": effect.overlap_ids, "attempt": attempt, "reason": reason.strip()},
        )
        if _blocked(effect):
            # Sugestia se lovește și ea de ceva: nu o arătăm omului.
            self.journal.add(
                kind="sugestie suprapusă",
                mode=mode,
                request_id=request_id,
                summary=f"{label} · se suprapune cu {_overlap_names(effect)}",
            )
            conflict = self._refuse_suggestion(conflict_id, ops, mode, request_id)
            return self._suggestion_result(
                conflict,
                effect,
                mode,
                request_id,
                status="still_overlaps",
                message=(
                    f"Și sugestia se suprapune, cu {_overlap_names(effect)}. Nu a ajuns la utilizator."
                ),
            )
        message = f"Sugestia {attempt} din {conflict['max_attempts']}"
        pending_id = self.journal.create_pending(
            request_id=request_id, mode=mode, effect=effect, ops=ops, message=message
        )
        if not wait:
            return SubmitResult(
                status="pending",
                pending_id=pending_id,
                effect=effect,
                message=message,
                mode=mode,
                request_id=request_id,
                conflict=_conflict_view(self.journal.get_conflict(conflict_id)),
            )
        result = self._wait(pending_id, ops, effect, message, mode, request_id, timeout)
        conflict = self.journal.get_conflict(conflict_id)
        if result.status == "executed":
            return result.model_copy(
                update={"message": "Utilizatorul a acceptat sugestia; modificarea este în calendar.", "conflict": _conflict_view(conflict)}
            )
        if result.status == "replaced":
            return result.model_copy(
                update={
                    "message": (
                        "Utilizatorul și-a schimbat planurile: a păstrat ora cerută inițial, iar evenimentele cu care "
                        f"se suprapunea au fost șterse ({self._replaced_names.pop(pending_id, '')}). Cererea originală "
                        "este în calendar; sugestia ta nu s-a folosit. Nu mai propune nimic."
                    ),
                    "conflict": _conflict_view(conflict),
                }
            )
        if result.status == "expired":
            return result.model_copy(
                update={"message": "Utilizatorul nu a răspuns la timp. Cererea se oprește; calendarul rămâne neschimbat.", "conflict": _conflict_view(conflict)}
            )
        return self._suggestion_result(
            conflict,
            effect,
            mode,
            request_id,
            status="rejected",
            message="Utilizatorul a respins sugestia.",
            pending_id=pending_id,
        )

    def abandon(self, conflict_id: int) -> dict:
        """Omul oprește bucla: nicio sugestie în plus, nimic nu se adaugă."""
        conflict = self.journal.get_conflict(conflict_id)
        if conflict is None:
            raise LookupError(f"Nu există conflictul {conflict_id}.")
        if conflict["status"] != "open":
            raise LookupError("Conflictul s-a încheiat deja.")
        conflict = self.journal.update_conflict(conflict_id, status="abandoned")
        self.journal.add(
            kind="renunțat",
            mode=self.mode,
            request_id=conflict["request_id"],
            summary="Utilizatorul a oprit sugestiile; evenimentul nu se adaugă.",
        )
        for row in self.journal.list_pending():
            if row["request_id"] == conflict["request_id"] and self.journal.set_status(row["id"], "rejected"):
                with self._lock:
                    waiter = self._waiters.get(row["id"])
                if waiter:
                    waiter.set()
        return conflict

    def confirm(self, pending_id: int) -> SubmitResult:
        return self._resolve(pending_id, accept=True)

    def reject(self, pending_id: int) -> SubmitResult:
        return self._resolve(pending_id, accept=False)

    def replacement_plan(self, ops: list[Operation]) -> tuple[Effect, list[Operation], list[OverlapHit]]:
        """Ce ar însemna să păstrezi cererea așa cum e: evenimentele lovite se șterg.

        Întoarce efectul cererii, ștergerile care fac loc și evenimentele șterse.
        O apariție dintr-o serie se șterge singură, nu toată seria. Suprapunerile
        dintre operațiile aceluiași grup nu se pot rezolva prin ștergere și se sar.
        """
        effect = build_effect(self.port, ops, self.zone, self.travel_enabled)
        own = {op.event_id for op in ops if op.event_id}
        deletes: list[Operation] = []
        removed: list[OverlapHit] = []
        seen: set[tuple[str, str]] = set()
        for hit in effect.overlaps:
            if hit.event_id.startswith("proposed:") or hit.event_id in own or (hit.series_id and hit.series_id in own):
                continue
            try:
                event = self.port.get_event(hit.event_id)
            except KeyError:
                continue
            if event.recurrence == "weekly":
                key = (hit.event_id, hit.start.isoformat())
                delete = Operation(op="delete", event_id=hit.event_id, scope=Scope.single, occurrence_start=hit.start)
            else:
                key = (hit.event_id, "")
                delete = Operation(op="delete", event_id=hit.event_id)
            if key in seen:
                continue
            seen.add(key)
            deletes.append(delete)
            removed.append(hit)
        return effect, deletes, removed

    def replace_preview(self, row: dict) -> list[dict] | None:
        """Pentru pagină: evenimentele care s-ar șterge dacă omul păstrează ora cerută."""
        if row["mode"] != "proposed":
            return None
        pending_id = row["id"]
        if pending_id not in self._replace_preview:
            try:
                _, _, removed = self.replacement_plan(self._replace_source(row["request_id"], pending_id))
            except Exception:  # o previzualizare nu are voie să strice lista de așteptare
                removed = []
            self._replace_preview[pending_id] = removed
        return [hit.model_dump(mode="json") for hit in self._replace_preview[pending_id]]

    def replace(self, pending_id: int) -> SubmitResult:
        """Omul își schimbă planurile: cererea originală rămâne la ora ei, iar ce se suprapune se șterge."""
        with self._lock:
            current = self.journal.get_pending(pending_id)
            if current is None or current["status"] != "pending":
                raise LookupError("cererea nu mai asteapta")
            request_id = current["request_id"]
            mode = current["mode"]
            ops = self._replace_source(request_id, pending_id)
            effect, deletes, removed = self.replacement_plan(ops)
            if not deletes:
                raise LookupError("Nu e niciun eveniment de șters pentru această cerere.")
            if not self.journal.set_status(pending_id, "confirmed"):
                raise LookupError("cererea nu mai asteapta")
            waiter = self._waiters.get(pending_id)
        names = _hit_list(removed, self.zone)
        self.journal.add(
            kind="confirmat",
            mode=mode,
            request_id=request_id,
            summary=f"Păstrează ora cerută: {_summary_with_time(ops, self.zone)} · șterge {names}",
        )
        try:
            self._apply([*ops, *deletes], request_id)
        except Exception:
            self.journal.force_status(pending_id, "pending")
            raise
        self.journal.add(
            kind="executat",
            mode=mode,
            request_id=request_id,
            summary=f"{_summary(ops)}; șters {names}",
        )
        conflict = self.journal.conflict_for_request(request_id)
        if conflict is not None and conflict["status"] == "open":
            self.journal.update_conflict(conflict["id"], status="resolved")
        self._replaced_names[pending_id] = names
        self._replace_preview.pop(pending_id, None)
        self.journal.force_status(pending_id, "replaced")
        if waiter:
            waiter.set()
        return SubmitResult(
            status="replaced",
            pending_id=pending_id,
            effect=effect,
            message=f"Executat; s-au șters {names}.",
            mode=mode,
            request_id=request_id,
        )

    def undo(self) -> str:
        popped = self.journal.pop_undo()
        if popped is None:
            raise LookupError("nimic de anulat")
        request_id, changes = popped
        for change in reversed(changes):
            self.port.revert(change)
        self.journal.add(kind="anulat", mode=self.mode, request_id=request_id, summary="Anulat")
        return request_id

    def expire_stale(self) -> None:
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=self.timeout)
        for row in self.journal.list_pending():
            created = datetime.fromisoformat(row["created_at"])
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            if created <= cutoff and self.journal.set_status(row["id"], "expired"):
                self.journal.add(
                    kind="expirare",
                    mode=row["mode"],
                    request_id=row["request_id"],
                    summary="Fara raspuns",
                )
                self._close_conflict_on_expiry(row["request_id"])
                with self._lock:
                    waiter = self._waiters.get(row["id"])
                if waiter:
                    waiter.set()

    def conflict_info(self, request_id: str) -> dict | None:
        """Ce vede pagina despre bucla de sugestii a unei cereri în așteptare."""
        conflict = self.journal.conflict_for_request(request_id)
        if conflict is None:
            return None
        return _conflict_view(conflict).model_dump(mode="json")

    # --- intern ---------------------------------------------------------------

    def _effect(self, ops: list[Operation]) -> Effect:
        if not ops:
            raise ValueError("empty operation group")
        effect = build_effect(self.port, ops, self.zone, self.travel_enabled)
        unchanged = unchanged_updates(self.port, ops, effect, self.zone)
        if unchanged:
            # Se refuză înainte de jurnal: nu e o propunere, e o operație goală.
            raise ValueError(
                "Nu se schimbă nimic: "
                + ", ".join(unchanged)
                + " ar rămâne la același interval, cu aceleași date. Alege alt interval sau alt titlu."
            )
        return effect

    def _log_proposed(self, ops: list[Operation], effect: Effect, mode: str, request_id: str) -> None:
        self.journal.add(
            kind="propus",
            mode=mode,
            request_id=request_id,
            summary=_summary(ops),
            payload={"overlap_ids": effect.overlap_ids},
        )

    def _execute_auto(self, ops: list[Operation], effect: Effect, mode: str, request_id: str) -> SubmitResult:
        self._apply(ops, request_id)
        self.journal.add(kind="executat automat", mode=mode, request_id=request_id, summary=_summary(ops))
        return SubmitResult(
            status="executed_auto",
            effect=effect,
            message="Executat automat.",
            mode=mode,
            request_id=request_id,
        )

    def _replace_source(self, request_id: str, pending_id: int) -> list[Operation]:
        """Cererea pe care o păstrează înlocuirea: originalul unei bucle de sugestii, altfel grupul în așteptare."""
        conflict = self.journal.conflict_for_request(request_id)
        if conflict is not None and conflict["status"] == "open":
            return [Operation.model_validate(item) for item in conflict["original_ops"]]
        return self.journal.load_ops(pending_id)[0]

    def _has_pending(self, request_id: str) -> bool:
        return any(row["request_id"] == request_id for row in self.journal.list_pending())

    def _wait(
        self,
        pending_id: int,
        ops: list[Operation],
        effect: Effect,
        message: str,
        mode: str,
        request_id: str,
        timeout: float | None,
    ) -> SubmitResult:
        event = threading.Event()
        with self._lock:
            self._waiters[pending_id] = event
        deadline = datetime.now(timezone.utc) + timedelta(seconds=self.timeout if timeout is None else timeout)
        while True:
            with self._lock:
                current = self.journal.get_pending(pending_id)
                status = current["status"] if current else "expired"
                if status in ("executed", "rejected", "expired", "replaced"):
                    self._waiters.pop(pending_id, None)
                    return SubmitResult(
                        status=status,
                        pending_id=pending_id,
                        effect=effect,
                        message=message,
                        mode=mode,
                        request_id=request_id,
                    )
                if datetime.now(timezone.utc) >= deadline and status == "pending":
                    self.journal.set_status(pending_id, "expired")
                    self.journal.add(kind="expirare", mode=mode, request_id=request_id, summary=_summary(ops))
                    self._waiters.pop(pending_id, None)
                    expired = True
                else:
                    expired = False
            if expired:
                self._close_conflict_on_expiry(request_id)
                return SubmitResult(
                    status="expired",
                    pending_id=pending_id,
                    effect=effect,
                    message="Fara raspuns. Calendarul ramane neschimbat.",
                    mode=mode,
                    request_id=request_id,
                )
            event.wait(0.05)

    def _resolve(self, pending_id: int, *, accept: bool) -> SubmitResult:
        with self._lock:
            current = self.journal.get_pending(pending_id)
            if current is None or current["status"] != "pending":
                raise LookupError("cererea nu mai asteapta")
            if not self.journal.set_status(pending_id, "confirmed" if accept else "rejected"):
                raise LookupError("cererea nu mai asteapta")
            ops, effect, mode, request_id = self.journal.load_ops(pending_id)
            waiter = self._waiters.get(pending_id)
        self._replace_preview.pop(pending_id, None)
        conflict =self.journal.conflict_for_request(request_id)
        if conflict is not None and conflict["status"] != "open":
            conflict = None
        if not accept:
            self.journal.add(kind="respins", mode=mode, request_id=request_id, summary=_summary(ops))
            self.journal.force_status(pending_id, "rejected")
            if conflict is not None:
                self._refuse_suggestion(conflict["id"], ops, mode, request_id)
            if waiter:
                waiter.set()
            return SubmitResult(
                status="rejected",
                pending_id=pending_id,
                effect=effect,
                message="Respins.",
                mode=mode,
                request_id=request_id,
            )
        self.journal.add(kind="confirmat", mode=mode, request_id=request_id, summary=_summary(ops))
        self._apply(ops, request_id)
        self.journal.add(kind="executat", mode=mode, request_id=request_id, summary=_summary(ops))
        self.journal.force_status(pending_id, "executed")
        if conflict is not None:
            self.journal.update_conflict(conflict["id"], status="resolved")
        if waiter:
            waiter.set()
        return SubmitResult(
            status="executed",
            pending_id=pending_id,
            effect=effect,
            message="Executat dupa confirmare.",
            mode=mode,
            request_id=request_id,
        )

    def _refuse_suggestion(self, conflict_id: int, ops: list[Operation], mode: str, request_id: str) -> dict:
        """O sugestie refuzată (de om sau pentru suprapunere) consumă o încercare."""
        conflict = self.journal.update_conflict(
            conflict_id, add_rejected=[op.model_dump(mode="json", exclude_none=True) for op in ops]
        )
        if conflict["status"] == "open" and conflict["attempts"] >= conflict["max_attempts"]:
            conflict = self.journal.update_conflict(conflict_id, status="abandoned")
            self.journal.add(
                kind="renunțat",
                mode=mode,
                request_id=request_id,
                summary=f"Nicio sugestie acceptată după {conflict['max_attempts']} încercări; evenimentul nu se adaugă.",
            )
        return conflict

    def _close_conflict_on_expiry(self, request_id: str) -> None:
        conflict = self.journal.conflict_for_request(request_id)
        if conflict is not None and conflict["status"] == "open":
            self.journal.update_conflict(conflict["id"], status="expired")

    def _suggestion_result(
        self,
        conflict: dict,
        effect: Effect,
        mode: str,
        request_id: str,
        *,
        status: str,
        message: str,
        pending_id: int | None = None,
    ) -> SubmitResult:
        view = _conflict_view(conflict)
        if conflict["status"] == "abandoned":
            return SubmitResult(
                status="abandoned",
                pending_id=pending_id,
                effect=effect,
                message=(
                    message
                    + " Bucla s-a încheiat: "
                    + (
                        "utilizatorul a oprit sugestiile."
                        if view.attempts < view.max_attempts
                        else f"s-au folosit toate cele {view.max_attempts} încercări."
                    )
                    + " Evenimentul nu se adaugă. Nu mai propune nimic."
                ),
                mode=mode,
                request_id=request_id,
                conflict=view,
            )
        return SubmitResult(
            status=status,
            pending_id=pending_id,
            effect=effect,
            message=(
                f"{message} Mai ai {view.attempts_left} "
                f"{'încercare' if view.attempts_left == 1 else 'încercări'}. "
                "Propune o variantă diferită de cele refuzate, care nu se suprapune."
            ),
            mode=mode,
            request_id=request_id,
            conflict=view,
        )

    def _apply(self, ops: list[Operation], request_id: str) -> None:
        changes = []
        try:
            for op in ops:
                changes.append(self.port.apply(op))
        except Exception:
            for change in reversed(changes):
                self.port.revert(change)
            raise
        self.journal.push_undo(request_id, changes)


_CONFLICT_STATUS = {
    "open": "deschis",
    "resolved": "sugestie acceptată",
    "abandoned": "renunțat",
    "expired": "fără răspuns",
}


def _new_request_id() -> str:
    return uuid.uuid4().hex[:12]


def _blocked(effect: Effect) -> bool:
    return bool(effect.overlaps) or bool(effect.warnings)


def _ops_key(ops: list[Operation]) -> str:
    return _ops_key_raw([op.model_dump(mode="json", exclude_none=True) for op in ops])


def _ops_key_raw(items: list[dict]) -> str:
    """Forma canonică a unui grup, ca să recunoaștem o sugestie repetată."""
    normalized = []
    for item in items:
        op = Operation.model_validate(item).model_dump(mode="json", exclude_none=True)
        normalized.append(op)
    return json.dumps(normalized, sort_keys=True, ensure_ascii=False)


def _conflict_view(conflict: dict) -> ConflictView:
    effect = Effect.model_validate(conflict["original_effect"])
    return ConflictView(
        conflict_id=conflict["id"],
        status=conflict["status"],
        attempts=conflict["attempts"],
        max_attempts=conflict["max_attempts"],
        attempts_left=max(0, conflict["max_attempts"] - conflict["attempts"]),
        reason=conflict.get("reason", ""),
        original_targets=[TargetView.model_validate(t) for t in effect.targets],
        original_overlaps=[OverlapHit.model_validate(h) for h in effect.overlaps],
        rejected=conflict["rejected"],
    )


def _overlap_names(effect: Effect) -> str:
    names: list[str] = []
    for hit in effect.overlaps:
        if hit.title not in names:
            names.append(hit.title)
    return ", ".join(names) if names else "un avertisment de deplasare"


def _summary(ops: list[Operation]) -> str:
    parts = []
    for op in ops:
        label = op.title or op.event_id or op.op
        parts.append(f"{op.op} {label}")
    return "; ".join(parts)


def _summary_with_time(ops: list[Operation], zone: ZoneInfo) -> str:
    """„create Înot 09.12 20:00–21:00”, ca jurnalul să arate ce s-a propus."""
    parts = []
    for op in ops:
        label = f"{op.op} {op.title or op.event_id or ''}".strip()
        if op.start is not None:
            start = op.start.astimezone(zone)
            span = start.strftime("%d.%m %H:%M")
            if op.end is not None:
                span += "–" + op.end.astimezone(zone).strftime("%H:%M")
            label += f" {span}"
        parts.append(label)
    return "; ".join(parts)


def _hit_list(hits: list[OverlapHit], zone: ZoneInfo) -> str:
    """„Sport 09.12 18:00–19:00, Intalnire parteneri 09.12 19:00–20:00”."""
    parts = []
    for hit in hits:
        start = hit.start.astimezone(zone)
        parts.append(f"{hit.title} {start:%d.%m %H:%M}–{hit.end.astimezone(zone):%H:%M}")
    return ", ".join(parts)


def _conflict_message(effect: Effect) -> str:
    if effect.overlaps:
        return "Suprapunere cu: " + _overlap_names(effect)
    if effect.warnings:
        return "Exista un avertisment de deplasare."
    return "Confirma modificarea."
