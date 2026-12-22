"""Builds the heavy objects (model clients, indexes) once, for the Streamlit app."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kap_agent.agent.loop import AgentResult, run_agent
from kap_agent.config import load_settings
from kap_agent.tools.base import ToolRegistry
from kap_agent.tools.default import build_registry

ROOT = Path(__file__).resolve().parents[3]
DISCLAIMER = (
    "Portfolio project. Not investment advice. Figures from scanned PDFs may contain OCR errors."
)


class NotConfigured(RuntimeError):
    """The service cannot answer questions because the Gemini key is missing."""


def resolve(path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else ROOT / p


@dataclass
class Runtime:
    registry: ToolRegistry
    client: object

    def ask(self, question: str) -> AgentResult:
        return run_agent(  # type: ignore[arg-type]
            question, self.client, self.registry, grounding_guard=True
        )


def build_runtime() -> Runtime:
    """Needs GEMINI_API_KEY. Loads the embedding and rerank models (takes a few seconds)."""
    from kap_agent.llm.gemini import GeminiClient
    from kap_agent.rag.embedder import E5Embedder
    from kap_agent.rag.rerank import CrossEncoderReranker

    settings = load_settings()
    if not settings.gemini_api_key:
        raise NotConfigured("GEMINI_API_KEY is not set")
    client = GeminiClient(settings)
    registry = build_registry(
        resolve(settings.db_path),
        resolve(settings.index_dir),
        embedder=E5Embedder(),
        reranker=CrossEncoderReranker(),
        client=client,
    )
    return Runtime(registry, client)
