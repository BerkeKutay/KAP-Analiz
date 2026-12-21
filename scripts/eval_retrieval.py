"""Retrieval check with known answers (local, no Gemini).

Ground truth: pages where the verified fund-use rows came from (kap.db) and the shareholder
table pages we read by hand. A query passes if one of the expected pages is in the top 5.

Usage: python scripts/eval_retrieval.py [--index-dir data/processed/chroma]
"""

import argparse
import sqlite3
from pathlib import Path

from kap_agent.rag.embedder import E5Embedder
from kap_agent.rag.index import search

ROOT = Path(__file__).resolve().parent.parent

QUERIES = {
    "fund_use_tr": "halka arz gelirinin kullanım yerleri ve yüzdeleri",
    "fund_use_en": "how will the IPO proceeds be used (use of proceeds)",
}
SHAREHOLDERS = {  # ticker -> pages with the ownership table
    "AKFIS": {213},
    "MOPAS": {188, 189},
    "VSNMD": {172},
}
SH_QUERIES = {
    "owners_tr": "ortaklık yapısı ve pay sahiplerinin sermaye payları",
    "owners_en": "who are the shareholders and what share of capital do they own",
}


def fund_use_truth() -> dict[str, set[int]]:
    conn = sqlite3.connect(ROOT / "data/processed/kap.db")
    out: dict[str, set[int]] = {}
    for ticker, page in conn.execute(
        "SELECT c.ticker, f.source_page FROM ipo_fund_usage f JOIN ipos i ON i.id=f.ipo_id "
        "JOIN companies c ON c.id=i.company_id WHERE f.source_page IS NOT NULL"
    ):
        out.setdefault(ticker, set()).add(page)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--index-dir", type=Path, default=ROOT / "data/processed/chroma")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--rerank", choices=["mmarco", "bge"], help="cross-encoder reranking")
    ap.add_argument("--pool", type=int, default=40, help="candidates before reranking")
    ap.add_argument("--mode", default="hybrid", choices=["dense", "lexical", "hybrid"])
    args = ap.parse_args()
    emb = E5Embedder()
    reranker = None
    if args.rerank:
        from kap_agent.rag.rerank import BGE_M3, MMARCO, CrossEncoderReranker

        reranker = CrossEncoderReranker(MMARCO if args.rerank == "mmarco" else BGE_M3)
    cases = []
    for name, q in QUERIES.items():
        cases += [(name, q, t, p) for t, p in fund_use_truth().items()]
    for name, q in SH_QUERIES.items():
        cases += [(name, q, t, p) for t, p in SHAREHOLDERS.items()]
    by_kind: dict[str, list[float]] = {}
    for name, q, ticker, pages in cases:
        slack = 2 if name.startswith("owners") else 1  # tables and sections span pages
        pages = {p + d for p in pages for d in range(-slack, slack + 1)}
        hits = search(
            args.index_dir,
            emb,
            q,
            top_k=args.k,
            company=ticker,
            mode=args.mode,
            reranker=reranker,
            pool=args.pool,
            rerank_pool=args.pool,
        )
        rank = next((i for i, h in enumerate(hits, 1) if h.page in pages), None)
        by_kind.setdefault(name, []).append(1 / rank if rank else 0.0)
        print(f"{name:12} {ticker:6} expected {sorted(pages)[:3]}.. -> rank {rank}")
    print()
    for name, rr in by_kind.items():
        found = sum(r > 0 for r in rr)
        print(f"{name:12} hit@{args.k} {found}/{len(rr)}  MRR {sum(rr) / len(rr):.2f}")
    allr = [r for rr in by_kind.values() for r in rr]
    print(
        f"{'ALL':12} hit@{args.k} {sum(r > 0 for r in allr)}/{len(allr)}  "
        f"MRR {sum(allr) / len(allr):.2f}"
    )


if __name__ == "__main__":
    main()
