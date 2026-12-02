"""Linia de comanda pentru asistent.

Din ``backend``, cu proxy-ul pornit:

    uv run python -m app.assistant "Muta dentistul pe 8 decembrie la 10:00."
    uv run python -m app.assistant            # conversatie interactiva
"""

from __future__ import annotations

import asyncio
import sys

import httpx2
from google.genai import errors as genai_errors

from app.assistant.gemini import AssistantSession, ToolCall


def _short(text: str, limit: int = 400) -> str:
    text = text.replace("\n", " ")
    return text if len(text) <= limit else text[:limit] + "..."


def _print_call(call: ToolCall) -> None:
    print(f"  -> {call.name}({_short(str(call.arguments), 300)})")
    print(f"  <- {_short(call.result)}")


async def _main(argv: list[str]) -> int:
    try:
        assistant = AssistantSession(on_tool_call=_print_call)
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 2
    print(f"Model: {assistant.settings.gemini_model} | proxy: {assistant.settings.assistant_mcp_url}")
    try:
        async with assistant:
            if argv:
                turn = await assistant.send(" ".join(argv))
                print(f"Asistent: {turn.text}")
                return 0
            print("Scrie o cerere. Linie goala sau Ctrl+C pentru iesire.")
            while True:
                try:
                    line = (await asyncio.to_thread(input, "Tu: ")).strip()
                except (EOFError, KeyboardInterrupt):
                    break
                if not line:
                    break
                turn = await assistant.send(line)
                print(f"Asistent: {turn.text}")
    except Exception as exc:  # clientul MCP poate impacheta erorile intr-un ExceptionGroup
        cause = _first_leaf(exc)
        if isinstance(cause, genai_errors.APIError):
            print(f"Eroare Gemini: {cause}", file=sys.stderr)
        elif isinstance(cause, (OSError, httpx2.HTTPError)):
            print(f"Nu ma pot lega de proxy la {assistant.settings.assistant_mcp_url}: {cause!r}", file=sys.stderr)
            print("Porneste intai proxy-ul: uv run uvicorn app.main:app --host 127.0.0.1 --port 8000", file=sys.stderr)
        else:
            raise
        return 1
    return 0


def _first_leaf(exc: BaseException) -> BaseException:
    while isinstance(exc, BaseExceptionGroup) and exc.exceptions:
        exc = exc.exceptions[0]
    return exc


def main() -> None:
    sys.exit(asyncio.run(_main(sys.argv[1:])))


if __name__ == "__main__":
    main()
