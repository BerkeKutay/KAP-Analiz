"""Build the ChromaDB index from the OCR text and vision transcripts (local, no Gemini).

Usage: python scripts/build_index.py [--reset]
First run downloads the embedding model (~470 MB). Re-running is safe (chunks are upserted).
"""

import argparse
import shutil
import time
from pathlib import Path

from kap_agent.rag.chunking import CHUNK_CHARS, OVERLAP_CHARS
from kap_agent.rag.embedder import E5Embedder
from kap_agent.rag.index import build_index, count, iter_chunks

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true", help="delete the index first")
    ap.add_argument("--index-dir", type=Path, default=ROOT / "data/processed/chroma")
    ap.add_argument("--chunk-chars", type=int, default=CHUNK_CHARS)
    args = ap.parse_args()
    if args.reset and args.index_dir.exists():
        shutil.rmtree(args.index_dir)

    overlap = round(args.chunk_chars * OVERLAP_CHARS / CHUNK_CHARS)  # same 15 % overlap
    chunks = iter_chunks(
        ROOT / "data/processed/text",
        ROOT / "data/processed/vision/tables",
        size=args.chunk_chars,
        overlap=overlap,
    )
    start = time.time()
    n = build_index(args.index_dir, chunks, E5Embedder())
    print(
        f"indexed {n} chunks in {time.time() - start:.0f}s; collection now holds "
        f"{count(args.index_dir)}"
    )


if __name__ == "__main__":
    main()
