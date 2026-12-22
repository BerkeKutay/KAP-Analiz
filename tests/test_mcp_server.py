"""The MCP server is tested through a real MCP client, in memory and over stdio."""

import sys
from pathlib import Path

import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

from kap_agent.llm.base import ToolSpec
from kap_agent.mcp_server import build_server
from kap_agent.tools.base import Tool, ToolError, ToolRegistry
from kap_agent.tools.calculator import make_calculate_tool

ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


def _registry() -> ToolRegistry:
    def boom(x: str):
        raise ToolError("bad input")

    spec = ToolSpec(
        "boom",
        "always fails",
        {"type": "object", "properties": {"x": {"type": "string"}}, "required": ["x"]},
    )
    return ToolRegistry([make_calculate_tool(), Tool(spec, boom)])


async def test_lists_the_registry_tools_with_their_schemas():
    reg = _registry()
    async with Client(build_server(reg)) as client:
        tools = (await client.list_tools()).tools
    assert [t.name for t in tools] == [s.name for s in reg.specs()]
    assert tools[0].input_schema == reg.specs()[0].parameters
    assert tools[0].description == reg.specs()[0].description


async def test_calls_a_tool():
    async with Client(build_server(_registry())) as client:
        result = await client.call_tool("calculate", {"expression": "2 + 3 * 4"})
    assert not result.is_error
    assert "14" in result.content[0].text


async def test_tool_error_is_a_result_not_a_crash():
    async with Client(build_server(_registry())) as client:
        bad_args = await client.call_tool("calculate", {"wrong": 1})
        failing = await client.call_tool("boom", {"x": "a"})
        unknown = await client.call_tool("nope", {})
        still_ok = await client.call_tool("calculate", {"expression": "1+1"})
    for r in (bad_args, failing, unknown):
        assert r.is_error
    assert "bad input" in failing.content[0].text
    assert not still_ok.is_error  # the server survived the errors


@pytest.mark.skipif(
    not (ROOT / "data" / "processed" / "kap.db").exists(), reason="local database not built"
)
async def test_real_server_process_over_stdio():
    """The acceptance test: start the server as a subprocess, list tools, call two."""
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "kap_agent.mcp_server"], cwd=str(ROOT)
    )
    async with Client(params) as client:
        names = {t.name for t in (await client.list_tools()).tools}
        assert {"run_sql", "get_company_info", "calculate"} <= names
        calc = await client.call_tool("calculate", {"expression": "10 / 4"})
        sql = await client.call_tool("run_sql", {"query": "SELECT COUNT(*) AS n FROM companies"})
    assert "2.5" in calc.content[0].text
    assert not sql.is_error and "9" in sql.content[0].text
