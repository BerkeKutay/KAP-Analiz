"""MCP server: exposes the agent's tools to any MCP client (Claude Desktop, Claude Code, ...).

No tool logic lives here. The same `ToolRegistry` the agent loop uses does the work; this
module only translates between MCP messages and the registry:

    tools/list  -> registry.specs()
    tools/call  -> registry.execute(...)   (tool errors become `is_error` results)

Run over stdio:  python -m kap_agent.mcp_server
"""

from __future__ import annotations

import asyncio
import json
import logging
import sys
from typing import Any

import mcp_types as types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from kap_agent.config import load_settings
from kap_agent.llm.base import ToolCall
from kap_agent.tools.base import ToolRegistry
from kap_agent.tools.default import build_registry
from kap_agent.ui.runtime import resolve

SERVER_NAME = "kap-analyst"


def build_server(registry: ToolRegistry) -> Server:
    async def on_list_tools(ctx: Any, params: Any) -> types.ListToolsResult:
        return types.ListToolsResult(
            tools=[
                types.Tool(name=s.name, description=s.description, input_schema=s.parameters)
                for s in registry.specs()
            ]
        )

    async def on_call_tool(ctx: Any, params: types.CallToolRequestParams) -> types.CallToolResult:
        call = ToolCall(params.name, dict(params.arguments or {}))
        # Tools are blocking (SQLite, model inference): keep the event loop free.
        outcome = await asyncio.to_thread(registry.execute, call)
        content = outcome.content
        text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
        return types.CallToolResult(
            content=[types.TextContent(text=text)],
            structured_content=content if isinstance(content, dict) else None,
            is_error=outcome.is_error,
        )

    return Server(
        SERVER_NAME,
        instructions=(
            "Questions about Turkish IPOs (halka arz). run_sql and get_company_info read a "
            "database; search_documents searches prospectus text (OCR of scanned PDFs: numbers "
            "are unverified unless stated) and returns file and page for each passage; "
            "calculate does exact arithmetic."
        ),
        on_list_tools=on_list_tools,
        on_call_tool=on_call_tool,
    )


def build_default_registry() -> ToolRegistry:
    """No LLM client: the MCP client has its own model, so search returns raw passages."""
    settings = load_settings()
    return build_registry(resolve(settings.db_path), resolve(settings.index_dir))


async def serve(registry: ToolRegistry) -> None:
    server = build_server(registry)
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


def main() -> int:
    # stdout carries the protocol: all logging must go to stderr.
    logging.basicConfig(level=logging.WARNING, stream=sys.stderr)
    asyncio.run(serve(build_default_registry()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
