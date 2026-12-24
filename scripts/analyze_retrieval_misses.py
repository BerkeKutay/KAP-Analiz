"""Where do retrieval misses happen: in the candidate pool, or in the ranking? (local, no Gemini)

For the 20 page-level cases of scripts/eval_retrieval.py, take the production search (hybrid,
reranker, pool 200). For every case report:
  * rank of the first expected page among the 200 first-stage candidates (before reranking),
  * rank of the first expected page after reranking,
so a miss can be told apart: "never a candidate" (first-stage problem: OCR, wording, chunking)
versus "candidate but ranked low" (reranker problem).

Usage: python scripts/analyze_retrieval_misses.py
"""

from pathlib import Path

from eval_retrieval import QUERIES, SH_QUERIES, SHAREHOLDERS, fund_use_truth

from kap_agent.rag.embedder import E5Embedder
from kap_agent.rag.index import search
from kap_agent.rag.rerank import CrossEncoderReranker

ROOT = Path(__file__).resolve().parent.parent
POOL = 200


def first_rank(hits, pages):
    return next((i for i, h in enumerate(hits, 1) if h.page in pages), None)


def main() -> None:
    emb, rer = E5Embedder(), CrossEncoderReranker()
    cases = []
    for name, q in QUERIES.items():
        cases += [(name, q, t, p) for t, p in fund_use_truth().items()]
    for name, q in SH_QUERIES.items():
        cases += [(name, q, t, p) for t, p in SHAREHOLDERS.items()]
    counts = {"top5": 0, "in pool, ranked 6-200": 0, "not in pool": 0}
    for name, q, ticker, pages in cases:
        slack = 2 if name.startswith("owners") else 1
        pages = {p + d for p in pages for d in range(-slack, slack + 1)}
        pool = search(ROOT / "data/processed/chroma", emb, q, top_k=POOL, company=ticker, pool=POOL)
        before = first_rank(pool, pages)
        after = first_rank(
            search(
                ROOT / "data/processed/chroma",
                emb,
                q,
                top_k=POOL,
                company=ticker,
                reranker=rer,
                pool=POOL,
                rerank_pool=POOL,
            ),
            pages,
        )
        kind = (
            "top5" if after and after <= 5 else "in pool, ranked 6-200" if after else "not in pool"
        )
        counts[kind] += 1
        print(f"{name:12} {ticker:6} first-stage rank {before}  after rerank {after}  -> {kind}")
    print("\n" + "\n".join(f"{k}: {v}/{len(cases)}" for k, v in counts.items()))


if __name__ == "__main__":
    main()
