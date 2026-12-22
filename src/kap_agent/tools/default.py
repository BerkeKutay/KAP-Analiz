"""The standard set of tools handed to the agent."""

from __future__ import annotations

from pathlib import Path

from kap_agent.grounding import CompanyDirectory
from kap_agent.rag.embedder import E5Embedder, Embedder
from kap_agent.rag.index import count
from kap_agent.rag.rerank import CrossEncoderReranker, Reranker
from kap_agent.tools.base import ToolRegistry
from kap_agent.tools.calculator import make_calculate_tool
from kap_agent.tools.company import make_company_info_tool
from kap_agent.tools.search import make_search_documents_tool
from kap_agent.tools.sql import make_run_sql_tool


def build_registry(
    db_path: Path,
    index_dir: Path | None = None,
    embedder: Embedder | None = None,
    reranker: Reranker | None = None,
    client=None,
) -> ToolRegistry:
    """SQL, company info and calculator; plus document search when an index exists."""
    tools = [make_run_sql_tool(db_path), make_company_info_tool(db_path), make_calculate_tool()]
    if index_dir is not None and index_dir.exists() and count(index_dir) > 0:
        tools.append(
            make_search_documents_tool(
                index_dir, embedder or E5Embedder(), reranker or CrossEncoderReranker(), client
            )
        )
    return ToolRegistry(tools, CompanyDirectory.from_db(db_path))
