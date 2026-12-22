"""Tool abstraction: a JSON schema for the model plus the Python function that runs it.

The registry is the single place that looks tools up, validates arguments and turns every
failure into a ToolResult, so a bad tool call never crashes the agent. The agent loop and
the MCP server both use it.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from kap_agent.llm.base import ToolCall, ToolResult, ToolSpec

if TYPE_CHECKING:
    from kap_agent.grounding import CompanyDirectory

logger = logging.getLogger(__name__)

_JSON_TYPES: dict[str, type | tuple[type, ...]] = {
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "array": list,
    "object": dict,
}


class ToolError(Exception):
    """An expected failure whose message is meant for the model (it can often fix and retry)."""


@dataclass(frozen=True)
class Tool:
    spec: ToolSpec
    func: Callable[..., Any]  # called with the validated arguments as keyword arguments


def validate_args(schema: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    """Check args against a (flat) JSON schema and return a cleaned copy."""
    props: dict[str, Any] = schema.get("properties", {})
    args = {k: v for k, v in args.items() if v is not None}  # null means "not given"

    missing = [k for k in schema.get("required", []) if k not in args]
    if missing:
        raise ToolError(f"Missing required argument(s): {', '.join(missing)}")
    unknown = [k for k in args if k not in props]
    if unknown:
        raise ToolError(f"Unexpected argument(s): {', '.join(unknown)}")

    for name, value in args.items():
        json_type = props[name].get("type")
        # Protobuf-style structs turn every JSON number into a float: accept 5.0 as an integer.
        if json_type == "integer" and isinstance(value, float) and value.is_integer():
            value = args[name] = int(value)
        expected = _JSON_TYPES.get(json_type)
        is_bool_as_number = json_type in ("integer", "number") and isinstance(value, bool)
        if expected and (not isinstance(value, expected) or is_bool_as_number):
            raise ToolError(f"Argument '{name}' must be of type {json_type}")
    return args


class ToolRegistry:
    def __init__(self, tools: list[Tool], companies: CompanyDirectory | None = None) -> None:
        self._tools = {t.spec.name: t for t in tools}
        # Known companies, so the agent's grounding guard can tell whose figure is whose.
        self.companies = companies

    def specs(self) -> list[ToolSpec]:
        return [t.spec for t in self._tools.values()]

    def execute(self, call: ToolCall) -> ToolResult:
        """Run one model-requested tool call. Never raises."""
        tool = self._tools.get(call.name)
        if tool is None:
            known = ", ".join(self._tools)
            return ToolResult(call.name, f"Unknown tool '{call.name}'. Available: {known}", True)
        try:
            args = validate_args(tool.spec.parameters, call.args)
            return ToolResult(call.name, tool.func(**args))
        except ToolError as exc:
            return ToolResult(call.name, str(exc), True)
        except Exception as exc:  # a bug in a tool must not take the agent down
            logger.exception("Tool %s failed unexpectedly", call.name)
            return ToolResult(call.name, f"Tool '{call.name}' failed ({type(exc).__name__}).", True)
