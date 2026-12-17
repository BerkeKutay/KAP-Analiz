"""Extract page text from prospectus PDFs (text layer, or tesseract OCR for scanned pages).

Examples:
  uv run python scripts/ocr.py --pdf BALSU_prospectus.pdf --pages 5-8   # quick test
  uv run python scripts/ocr.py --workers 2                              # everything (resumable)
"""

from __future__ import annotations

import argparse
import logging
import os
import time
from collections import Counter
from pathlib import Path

from kap_agent.ingestion.ocr import DEFAULT_DPI, process_pdf

ROOT = Path(__file__).resolve().parents[1]


def parse_pages(spec: str) -> list[int]:
    """'5-8' -> [5, 6, 7, 8]; '3' -> [3]."""
    start, _, end = spec.partition("-")
    return list(range(int(start), int(end or start) + 1))


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--input-dir", type=Path, default=ROOT / "data/raw/prospectuses")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/processed/text")
    parser.add_argument("--pdf", action="append", help="PDF file name to process (repeatable)")
    parser.add_argument("--pages", type=parse_pages, help="1-based page range, e.g. 5-8")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--dpi", type=int, default=DEFAULT_DPI)
    parser.add_argument("--force", action="store_true", help="re-process pages that already exist")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")

    # Local Turkish language data lives in .tessdata/ unless the user set TESSDATA_PREFIX.
    local_tessdata = ROOT / ".tessdata"
    tessdata = (
        Path(os.environ["TESSDATA_PREFIX"]) if "TESSDATA_PREFIX" in os.environ else local_tessdata
    )
    if not (tessdata / "tur.traineddata").exists():
        raise SystemExit(f"Turkish tesseract data not found in {tessdata} (need tur.traineddata)")

    names = args.pdf or sorted(p.name for p in args.input_dir.glob("*.pdf"))
    for name in names:
        pdf = args.input_dir / name
        if not pdf.exists():
            raise SystemExit(f"Not found: {pdf}")
        started = time.perf_counter()
        results = process_pdf(
            pdf, args.output_dir, args.pages, tessdata, args.dpi, args.workers, args.force
        )
        methods = Counter(r.method for r in results)
        empty = sum(1 for r in results if r.method != "skipped" and r.chars < 20)
        elapsed = time.perf_counter() - started
        print(
            f"{name}: {len(results)} pages  text={methods['text']} ocr={methods['ocr']} "
            f"skipped={methods['skipped']} near-empty={empty}  ({elapsed:.0f}s)"
        )


if __name__ == "__main__":
    main()
