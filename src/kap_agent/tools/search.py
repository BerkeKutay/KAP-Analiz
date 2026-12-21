"""search_documents: semantic search over the prospectus text, with file + page sources."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kap_agent.llm.base import ToolSpec
from kap_agent.rag.embedder import Embedder
from kap_agent.rag.index import known_companies, search
from kap_agent.rag.rerank import Reranker
from kap_agent.tools.base import Tool, ToolError

MAX_TOP_K = 8
RERANK_POOL = 200  # candidates the cross-encoder reads per query (~5 s on an M1)
SNIPPET_CHARS = 700

_DESCRIPTION = """Search the text of the IPO prospectuses (izahname) by meaning and return the \
best-matching passages with their source file and PDF page. Use it for questions about \
risk factors, business description, strategy, management, use of proceeds in prose, or any \
"what does the prospectus say about..." question. The documents are in Turkish and \
retrieval is much better with Turkish queries, so ALWAYS write the query in Turkish using \
prospectus vocabulary (for example "risk faktörleri döviz kuru", "halka arz gelirinin \
kullanım yerleri", "ortaklık yapısı pay sahipleri"), even when the user asks in English; \
answer in the user's language. If the first query finds nothing relevant, rephrase it with \
other Turkish words and try again. For prices, sizes and fund-use percentages prefer \
get_company_info / run_sql, which hold verified values.

Arguments: query (a descriptive phrase, not one word); company (optional ticker filter, \
one of: {tickers}); top_k (1-{max_k}, default 5).

How to read results: `source` is the only citation you may use (file and page exactly as \
returned). `reader` says how the text was read: "ocr" = Tesseract, "vision" = a vision \
model. Words in OCR text are about 93% exact, but NUMBERS and especially percentages can \
be wrong (about 1 in 10 numbers; the % sign is often misread). Never state a number from \
an "ocr" passage as fact: say it comes from OCR text and is unverified, or confirm it \
through get_company_info / run_sql. `score` only orders the passages (higher is better); a low score or \
off-topic text means the prospectus may not cover the question."""


def make_search_documents_tool(
    index_dir: Path, embedder: Embedder, reranker: Reranker | None = None
) -> Tool:
    tickers = known_companies(index_dir)
    spec = ToolSpec(
        name="search_documents",
        description=_DESCRIPTION.format(tickers=", ".join(tickers) or "none", max_k=MAX_TOP_K),
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "What to look for."},
                "company": {"type": "string", "description": "Optional ticker filter."},
                "top_k": {"type": "integer", "description": f"1-{MAX_TOP_K}, default 5."},
            },
            "required": ["query"],
        },
    )

    def run(query: str, company: str | None = None, top_k: int = 5) -> dict[str, Any]:
        if not query.strip():
            raise ToolError("Give a non-empty query.")
        ticker = None
        if company:
            ticker = next((t for t in tickers if t.lower() == company.strip().lower()), None)
            if ticker is None:
                raise ToolError(
                    f"No documents for '{company}'. Tickers with documents: {', '.join(tickers)}."
                )
        k = max(1, min(int(top_k), MAX_TOP_K))
        hits = search(
            index_dir,
            embedder,
            query,
            top_k=k,
            company=ticker,
            reranker=reranker,
            pool=RERANK_POOL,
            rerank_pool=RERANK_POOL,
        )
        return {
            "results": [
                {
                    "source": f"{h.source_file}, p.{h.page}",
                    "company": h.company,
                    "section": h.section or None,
                    "reader": h.reader,
                    "score": h.score,
                    "text": h.text[:SNIPPET_CHARS],
                }
                for h in hits
            ]
        }

    return Tool(spec, run)
