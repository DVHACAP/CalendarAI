from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.domain import Operation

router = APIRouter()


class ApplyBody(BaseModel):
    operations: list[Operation]
    wait: bool = False


class ModeBody(BaseModel):
    mode: str


def _state(request: Request):
    return request.app.state.runtime


@router.get("/api/health")
def health():
    return {"ok": True}


@router.get("/api/events")
def events(start: str, end: str, request: Request):
    state = _state(request)
    found = state.port.list_events(datetime.fromisoformat(start), datetime.fromisoformat(end))
    return [item.model_dump(mode="json") for item in found]


@router.get("/api/journal")
def journal(request: Request):
    state = _state(request)
    return {"entries": state.journal.list_entries(), "can_undo": state.journal.can_undo()}


@router.get("/api/pending")
def pending(request: Request):
    state = _state(request)
    state.gate.expire_stale()
    rows = state.journal.list_pending()
    for row in rows:
        created = datetime.fromisoformat(row["created_at"])
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        row["expires_at"] = (created + timedelta(seconds=state.gate.timeout)).isoformat()
        row["timeout_seconds"] = state.gate.timeout
        row["suggestion"] = state.gate.conflict_info(row["request_id"])
        row["replace"] = state.gate.replace_preview(row)
    return rows


@router.get("/api/mode")
def get_mode(request: Request):
    return {"mode": _state(request).gate.mode}


@router.post("/api/mode")
def set_mode(body: ModeBody, request: Request):
    try:
        _state(request).gate.set_mode(body.mode)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"mode": body.mode}


@router.post("/api/apply")
def apply_changes(body: ApplyBody, request: Request):
    try:
        result = _state(request).gate.submit(body.operations, wait=body.wait)
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result.model_dump(mode="json")


class AgentApplyBody(BaseModel):
    operations: list[Operation]


class AgentSuggestBody(BaseModel):
    operations: list[Operation]
    reason: str = ""


@router.post("/api/agent/apply")
def agent_apply(body: AgentApplyBody, request: Request):
    """Calea asistentului, fără așteptare; pentru teste și urme scrise de mână."""
    try:
        result = _state(request).gate.submit_agent(body.operations, wait=False)
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result.model_dump(mode="json")


@router.post("/api/conflicts/{conflict_id}/suggest")
def agent_suggest(conflict_id: int, body: AgentSuggestBody, request: Request):
    try:
        result = _state(request).gate.suggest(conflict_id, body.operations, reason=body.reason, wait=False)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result.model_dump(mode="json")


@router.post("/api/conflicts/{conflict_id}/abandon")
def abandon_conflict(conflict_id: int, request: Request):
    """Omul oprește sugestiile: evenimentul cerut nu se adaugă."""
    try:
        conflict = _state(request).gate.abandon(conflict_id)
    except LookupError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"conflict_id": conflict["id"], "status": conflict["status"]}


@router.post("/api/pending/{pending_id}/confirm")
def confirm(pending_id: int, request: Request):
    try:
        result = _state(request).gate.confirm(pending_id)
    except LookupError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return result.model_dump(mode="json")


@router.post("/api/pending/{pending_id}/replace")
def replace(pending_id: int, request: Request):
    """Omul păstrează ora cerută: evenimentele cu care se suprapune se șterg."""
    try:
        result = _state(request).gate.replace(pending_id)
    except LookupError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return result.model_dump(mode="json")


@router.post("/api/pending/{pending_id}/reject")
def reject(pending_id: int, request: Request):
    try:
        result = _state(request).gate.reject(pending_id)
    except LookupError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return result.model_dump(mode="json")


@router.post("/api/undo")
def undo(request: Request):
    try:
        request_id = _state(request).gate.undo()
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"request_id": request_id}


@router.post("/api/reset")
def reset(request: Request):
    state = _state(request)
    state.port.reset()
    state.journal.clear()
    return {"ok": True}


class AssistantBody(BaseModel):
    message: str


@router.get("/api/assistant")
def assistant_status(request: Request):
    state = _state(request)
    settings = state.settings
    configured = bool(settings.gemini_api_key or os.environ.get("GOOGLE_API_KEY"))
    return {"configured": configured, "model": settings.gemini_model, "turns": len(state.assistant_history)}


@router.post("/api/assistant")
async def assistant_send(body: AssistantBody, request: Request):
    """O tura de conversatie. Asistentul ajunge la calendar doar prin /mcp,
    ca orice client MCP; ruta aceasta nu poate confirma nimic."""
    from google.genai import errors as genai_errors

    from app.assistant.gemini import AssistantSession

    state = _state(request)
    text = body.message.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Mesaj gol.")
    async with state.assistant_lock:
        try:
            session = AssistantSession(state.settings, history=state.assistant_history)
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        try:
            async with session:
                turn = await session.send(text)
        except Exception as exc:  # clientul MCP impacheteaza erorile in ExceptionGroup
            leaf: BaseException = exc
            while isinstance(leaf, BaseExceptionGroup) and leaf.exceptions:
                leaf = leaf.exceptions[0]
            if isinstance(leaf, genai_errors.APIError):
                detail = f"Gemini a răspuns cu o eroare: {leaf}"
            else:
                detail = f"Asistentul nu a putut termina: {type(leaf).__name__}: {leaf}"
            raise HTTPException(status_code=502, detail=detail) from exc
    return {
        "text": turn.text,
        "tool_calls": [
            {"name": call.name, "arguments": call.arguments, "result": call.result}
            for call in turn.tool_calls
        ],
    }


@router.post("/api/assistant/reset")
def assistant_reset(request: Request):
    _state(request).assistant_history.clear()
    return {"ok": True}
