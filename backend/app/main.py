from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from mcp.server.mcpserver import MCPServer

from app.api.routes import router
from app.calendar.factory import build_port, seed_remote
from app.db import init_db, make_engine, session_factory
from app.domain import Operation
from app.journal.store import Journal
from app.proxy.gate import ConflictGate
from app.settings import Settings
from zoneinfo import ZoneInfo


class Runtime:
    def __init__(self, settings: Settings, port, journal: Journal, gate: ConflictGate) -> None:
        self.settings = settings
        self.port = port
        self.journal = journal
        self.gate = gate
        # Conversatia cu asistentul din pagina: un singur utilizator local,
        # deci un singur istoric, folosit pe rand.
        self.assistant_history: list = []
        self.assistant_lock = asyncio.Lock()


def build_runtime(settings: Settings | None = None) -> Runtime:
    settings = settings or Settings()
    engine = make_engine(settings.resolved_database_url())
    init_db(engine)
    journal = Journal(session_factory(engine))
    port = build_port(settings)
    seed_remote(settings, port)
    gate = ConflictGate(
        port,
        journal,
        ZoneInfo(settings.timezone),
        travel_enabled=settings.travel_time_enabled,
        timeout=settings.confirm_timeout_seconds,
        max_suggestions=settings.max_suggestions,
    )
    gate.set_mode(settings.default_mode if settings.default_mode in ("proposed", "reference") else "proposed")
    return Runtime(settings, port, journal, gate)


def create_app(settings: Settings | None = None) -> FastAPI:
    runtime = build_runtime(settings)
    mcp = MCPServer("calendar-proxy", instructions="Citeste calendarul si propune modificari prin apply_changes.")

    @mcp.tool(description="Listeaza evenimentele din interval.")
    async def list_events(start: str, end: str) -> str:
        events = await asyncio.to_thread(
            runtime.port.list_events,
            datetime.fromisoformat(start),
            datetime.fromisoformat(end),
        )
        return json.dumps([event.model_dump(mode="json") for event in events], ensure_ascii=False)

    @mcp.tool(description="Citeste un eveniment dupa id.")
    async def get_event(event_id: str) -> str:
        try:
            event = await asyncio.to_thread(runtime.port.get_event, event_id)
        except KeyError:
            return json.dumps({"error": "not_found", "event_id": event_id})
        return event.model_dump_json()

    ops_format = (
        "operations_json este un sir JSON cu o lista de operatii: "
        '{"op": "create"|"update"|"delete", "event_id", "title", "start", "end", "location", '
        '"description", "scope": "single"|"series", "occurrence_start"}. '
        "Datele sunt ISO 8601 cu offset. occurrence_start este inceputul original al aparitiei "
        "cand se modifica o singura aparitie dintr-o serie."
    )

    def parse_ops(operations_json: str) -> list[Operation]:
        items = json.loads(operations_json)
        if isinstance(items, dict):
            items = [items]
        return [Operation.model_validate(item) for item in items]

    def tool_error(exc: Exception) -> str:
        return json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False)

    @mcp.tool(
        description=(
            "Propune un grup de creari, mutari sau stergeri. Pe interval liber se executa singur (status "
            "executed_auto). In modul propus, daca grupul se suprapune cu ceva, nu se scrie nimic: raspunsul are "
            "status conflict si un conflict_id; atunci propui alternative cu suggest_alternative. In modul "
            "referinta, orice scriere asteapta raspunsul utilizatorului. " + ops_format
        )
    )
    async def apply_changes(operations_json: str) -> str:
        try:
            ops = parse_ops(operations_json)
            result = await asyncio.to_thread(lambda: runtime.gate.submit_agent(ops, wait=True))
        except (ValueError, LookupError, KeyError) as exc:
            return tool_error(exc)
        return result.model_dump_json()

    @mcp.tool(
        description=(
            "Dupa un raspuns cu status conflict: propune un grup alternativ care evita suprapunerea, de exemplu "
            "acelasi eveniment, cu aceeasi durata, intr-un interval liber apropiat. Utilizatorul il accepta "
            "(executed) sau il respinge (rejected); la respingere propui alta varianta, diferita. O sugestie care "
            "se suprapune si ea intoarce still_overlaps fara sa ajunga la utilizator. Fiecare sugestie consuma o "
            "incercare; dupa ultima, sau daca utilizatorul opreste bucla, raspunsul este abandoned si evenimentul "
            "nu se adauga. reason este o propozitie scurta, in romana, despre de ce varianta e potrivita. "
            + ops_format
        )
    )
    async def suggest_alternative(conflict_id: int, operations_json: str, reason: str = "") -> str:
        try:
            ops = parse_ops(operations_json)
            result = await asyncio.to_thread(
                lambda: runtime.gate.suggest(conflict_id, ops, reason=reason, wait=True)
            )
        except (ValueError, LookupError, KeyError) as exc:
            return tool_error(exc)
        return result.model_dump_json()

    mcp_app = mcp.streamable_http_app(
        streamable_http_path="/",
        json_response=True,
        stateless_http=True,
        host="0.0.0.0",
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.runtime = runtime
        async with mcp_app.router.lifespan_context(mcp_app):
            yield

    app = FastAPI(title="Calendar proxy", lifespan=lifespan)
    app.state.runtime = runtime
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    app.mount("/mcp", mcp_app)
    return app


app = create_app()
