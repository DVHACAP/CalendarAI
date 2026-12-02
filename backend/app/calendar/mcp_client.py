from __future__ import annotations

import asyncio
from datetime import datetime

import httpx2

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


def call_tool(url: str, tool: str, arguments: dict, headers: dict | None = None) -> str:
    return asyncio.run(_call_tool(url, tool, arguments, headers or {}))


async def _call_tool(url: str, tool: str, arguments: dict, headers: dict) -> str:
    client = httpx2.AsyncClient(headers=headers, timeout=60)
    async with client:
        async with streamable_http_client(url, http_client=client) as streams:
            read, write = streams[0], streams[1]
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(tool, arguments)
    parts: list[str] = []
    for block in result.content:
        text = getattr(block, "text", None)
        if text:
            parts.append(text)
    if result.structured_content:
        import json

        parts.append(json.dumps(result.structured_content))
    return "\n".join(parts)


def make_caller(url: str, api_key: str):
    headers = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    def caller(tool: str, arguments: dict) -> str:
        encoded = {}
        for key, value in arguments.items():
            if isinstance(value, datetime):
                encoded[key] = value.isoformat()
            else:
                encoded[key] = value
        return call_tool(url, tool, encoded, headers)

    return caller
