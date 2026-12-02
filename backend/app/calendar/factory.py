from __future__ import annotations

from zoneinfo import ZoneInfo

from app.calendar.mcp_adapter import McpCalendarPort, load_mapping
from app.calendar.mcp_client import make_caller
from app.calendar.memory import MemoryCalendar
from app.calendar.radicale_seed import RadicaleIcsStore
from app.settings import Settings


def build_port(settings: Settings):
    zone = ZoneInfo(settings.timezone)
    if settings.calendar_backend == "memory":
        port = MemoryCalendar(settings.resolved_seed_dir(), zone)
        port.reset()
        return port
    if settings.calendar_backend == "mcp":
        mapping = load_mapping(settings.resolved_mcp_config())
        url = settings.calendar_mcp_url or mapping.get("url", "")
        store = RadicaleIcsStore(
            url=settings.radicale_url,
            username=settings.radicale_username,
            password=settings.radicale_password,
            calendar_name=settings.radicale_calendar,
            seed_dir=settings.resolved_seed_dir(),
        )
        return McpCalendarPort(
            mapping,
            make_caller(url, settings.calendar_mcp_api_key),
            zone,
            ics_store=store,
        )
    raise ValueError(f"unknown calendar backend: {settings.calendar_backend}")


def seed_remote(settings: Settings, port) -> None:
    if settings.calendar_backend != "mcp":
        return
    import time

    last: Exception | None = None
    for _ in range(30):
        try:
            port.reset()
            return
        except Exception as exc:
            last = exc
            time.sleep(1)
    raise RuntimeError("calendar seed failed") from last
