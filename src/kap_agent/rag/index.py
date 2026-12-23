"""ChromaDB index of prospectus chunks: build (idempotent) and search."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, replace
from pathlib import Path

import chromadb

from kap_agent.rag.chunking import (
    CHUNK_CHARS,
    OVERLAP_CHARS,
    Chunk,
    chunk_page,
    clean_vision_text,
)
from kap_agent.rag.embedder import Embedder
from kap_agent.rag.lexical import BM25
from kap_agent.rag.rerank import Reranker

COLLECTION = "prospectus_chunks"


def _collection(index_dir: Path):
    client = chromadb.PersistentClient(path=str(index_dir))
    # cosine distance: the embedder returns normalised vectors
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def iter_chunks(
    text_dir: Path,
    vision_dir: Path | None = None,
    size: int = CHUNK_CHARS,
    overlap: int = OVERLAP_CHARS,
) -> Iterator[Chunk]:
    """Chunks of every page. A vision transcript replaces the OCR text of its page."""
    for company_dir in sorted(p for p in text_dir.iterdir() if p.is_dir()):
        stem = company_dir.name
        ticker = stem.split("_")[0]
        section = ""
        for page_file in sorted(company_dir.glob("page_*.txt")):
            page = int(page_file.stem[5:])
            text, reader = page_file.read_text(encoding="utf-8"), "ocr"
            if vision_dir:
                vf = vision_dir / f"{stem}_p{page:04d}.txt"
                if vf.exists():
                    vtext = vf.read_text(encoding="utf-8").strip()
                    if vtext and vtext != "NO_TABLE":
                        text, reader = clean_vision_text(vtext), "vision"
            chunks, section = chunk_page(
                text,
                company=ticker,
                source_file=f"{stem}.pdf",
                page=page,
                reader=reader,
                section=section,
                size=size,
                overlap=overlap,
            )
            yield from chunks


def build_index(
    index_dir: Path,
    chunks: Iterable[Chunk],
    embedder: Embedder,
    batch_size: int = 32,
    section_in_embedding: bool = True,
) -> int:
    """Embed and store chunks in small batches (8 GB RAM). Re-running updates in place."""
    col = _collection(index_dir)
    total = 0
    batch: list[Chunk] = []

    def flush() -> None:
        nonlocal total
        if not batch:
            return
        # the section title is part of what the embedding "sees"
        texts = [
            f"{c.section}\n{c.text}" if (c.section and section_in_embedding) else c.text
            for c in batch
        ]
        col.upsert(
            ids=[c.id for c in batch],
            documents=[c.text for c in batch],
            embeddings=embedder.embed_passages(texts),
            metadatas=[
                {
                    "company": c.company,
                    "source_file": c.source_file,
                    "page": c.page,
                    "section": c.section,
                    "reader": c.reader,
                }
                for c in batch
            ],
        )
        total += len(batch)
        batch.clear()

    for chunk in chunks:
        batch.append(chunk)
        if len(batch) >= batch_size:
            flush()
    flush()
    return total


@dataclass(frozen=True)
class Hit:
    text: str
    company: str
    source_file: str
    page: int
    section: str
    reader: str
    score: float  # cosine similarity, higher is closer


def count(index_dir: Path) -> int:
    return _collection(index_dir).count()


def known_companies(index_dir: Path) -> list[str]:
    metas = _collection(index_dir).get(include=["metadatas"])["metadatas"] or []
    return sorted({m["company"] for m in metas})


_LEXICAL: dict[tuple[str, str | None], tuple[BM25, list[dict]]] = {}
RRF_K = 60  # reciprocal rank fusion constant: rank 1 -> 1/61, rank 10 -> 1/70


def _lexical(index_dir: Path, company: str | None) -> tuple[BM25, list[dict]]:
    """BM25 over the stored chunks (built once per process and company filter)."""
    key = (str(index_dir), company)
    if key not in _LEXICAL:
        got = _collection(index_dir).get(
            where={"company": company} if company else None,
            include=["documents", "metadatas"],
        )
        rows = [
            {"id": i, "text": d, **m}
            for i, d, m in zip(got["ids"], got["documents"], got["metadatas"], strict=True)
        ]
        _LEXICAL[key] = (BM25([r["text"] for r in rows]), rows)
    return _LEXICAL[key]


def _hit(row: dict, score: float) -> Hit:
    return Hit(
        row["text"],
        row["company"],
        row["source_file"],
        int(row["page"]),
        row["section"],
        row["reader"],
        round(score, 4),
    )


def search(
    index_dir: Path,
    embedder: Embedder,
    query: str,
    *,
    top_k: int = 5,
    company: str | None = None,
    mode: str = "hybrid",
    pool: int = 30,
    reranker: Reranker | None = None,
    rerank_pool: int = 40,
) -> list[Hit]:
    """mode: "dense" (meaning only), "lexical" (keywords only) or "hybrid" (both, fused).

    With a reranker, the first stage returns `rerank_pool` candidates and the cross-encoder
    picks the final `top_k`.
    """
    if reranker is not None:
        candidates = search(
            index_dir, embedder, query, top_k=rerank_pool, company=company, mode=mode, pool=pool
        )
        scores = reranker.score(query, [h.text for h in candidates])
        ranked = sorted(zip(candidates, scores, strict=True), key=lambda t: -t[1])
        return [replace(h, score=round(sc, 4)) for h, sc in ranked[:top_k]]
    if mode == "dense":
        return _dense(index_dir, embedder, query, top_k, company)
    bm25, rows = _lexical(index_dir, company)
    scores = bm25.scores(query)
    order = sorted(range(len(rows)), key=lambda i: -scores[i])
    lex = [i for i in order[:pool] if scores[i] > 0]
    if mode == "lexical":
        return [_hit(rows[i], scores[i]) for i in lex[:top_k]]
    # hybrid: fuse the two rankings by rank (scores live on different scales)
    fused: dict[str, float] = {}
    by_id = {r["id"]: r for r in rows}
    dense = _dense(index_dir, embedder, query, pool, company, with_ids=True)
    for rank, (cid, _) in enumerate(dense, 1):
        fused[cid] = fused.get(cid, 0.0) + 1 / (RRF_K + rank)
    for rank, i in enumerate(lex, 1):
        fused[rows[i]["id"]] = fused.get(rows[i]["id"], 0.0) + 1 / (RRF_K + rank)
    best = sorted(fused, key=lambda c: -fused[c])[:top_k]
    return [_hit(by_id[c], fused[c]) for c in best]


def _dense(index_dir, embedder, query, top_k, company, with_ids=False):
    col = _collection(index_dir)
    where = {"company": company} if company else None
    res = col.query(
        query_embeddings=[embedder.embed_query(query)],
        n_results=top_k,
        where=where,
        include=["documents", "metadatas", "distances"],
    )
    if with_ids:
        return list(zip(res["ids"][0], res["distances"][0], strict=True))
    return [
        _hit({"text": doc, **meta}, 1 - dist)
        for doc, meta, dist in zip(
            res["documents"][0], res["metadatas"][0], res["distances"][0], strict=True
        )
    ]
