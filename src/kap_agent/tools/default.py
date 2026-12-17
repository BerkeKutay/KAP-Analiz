"""The standard set of tools handed to the agent."""

from __future__ import annotations

from pathlib import Path

from kap_agent.tools.base import ToolRegistry
from kap_agent.tools.calculator import make_calculate_tool
from kap_agent.tools.company import make_company_info_tool
from kap_agent.tools.sql import make_run_sql_tool


def build_registry(db_path: Path) -> ToolRegistry:
    return ToolRegistry(
        [make_run_sql_tool(db_path), make_company_info_tool(db_path), make_calculate_tool()]
    )
