"""Asistentul: un client MCP care foloseste Gemini pentru inferenta.

Asistentul nu vede calendarul direct si nu poate confirma nimic. El are doar
uneltele expuse de proxy la ``/mcp``: ``list_events``, ``get_event`` si
``apply_changes``. Confirmarea la suprapunere ramane pe pagina locala.
"""

from app.assistant.gemini import AssistantSession, TurnResult, ToolCall

__all__ = ["AssistantSession", "TurnResult", "ToolCall"]
