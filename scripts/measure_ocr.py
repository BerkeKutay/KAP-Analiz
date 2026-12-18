"""Measure tesseract accuracy on pages that have a real text layer (local, no network).

The text layer is the reference; the page is rendered to an image and OCRed exactly like
scripts/ocr.py does. Native pages are cleaner than scans, so this is a lower bound.

Usage: python scripts/measure_ocr.py [--pdf STEM ...] [--every N] [--dpi N ...]
"""

import argparse
import os
from pathlib import Path

import pymupdf

from kap_agent.ingestion.ocr import strip_stamp, tesseract_ocr
from kap_agent.ingestion.ocr_eval import aggregate, score_page

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="append", help="stems under data/raw/prospectuses")
    ap.add_argument("--every", type=int, default=12, help="take every Nth eligible page")
    ap.add_argument("--dpi", action="append", type=int)
    args = ap.parse_args()
    stems = args.pdf or ["CITAS_part1", "CITAS_part2"]
    dpis = args.dpi or [120, 200, 300]
    tessdata = Path(os.environ.get("TESSDATA_PREFIX") or ROOT / ".tessdata")

    # (pdf, page, reference text) for eligible pages: real text layer with enough content
    sample = []
    for stem in stems:
        with pymupdf.open(ROOT / "data/raw/prospectuses" / f"{stem}.pdf") as doc:
            eligible = [
                (stem, i + 1, strip_stamp(p.get_text()))
                for i, p in enumerate(doc)
                if len(strip_stamp(p.get_text())) >= 1000
            ]
        sample += eligible[:: args.every]
    print(f"{len(sample)} pages sampled from {', '.join(stems)}\n")

    for dpi in dpis:
        scores, per_page = [], []
        for stem, page_no, reference in sample:
            with pymupdf.open(ROOT / "data/raw/prospectuses" / f"{stem}.pdf") as doc:
                png = doc[page_no - 1].get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY).tobytes("png")
            score = score_page(reference, strip_stamp(tesseract_ocr(png, tessdata)))
            if score:
                scores.append(score)
                per_page.append((score.wer, stem, page_no, score))
        a = aggregate(scores)
        print(
            f"dpi {dpi:3}: {a['pages']} pages, {a['tokens']} words | "
            f"WER {a['wer']:.1%} | exact words {a['word_recall']:.1%} "
            f"(no accents {a['word_recall_no_diacritics']:.1%}) | "
            f"numbers exact {a['numeric_recall']:.1%} of {a['numeric_tokens']} | "
            f"%-figures exact {a['percent_recall']:.1%} of {a['percent_tokens']}"
        )
        worst = sorted(per_page, key=lambda t: -t[0])[:2]
        for wer, stem, page_no, s in worst:
            print(f"    worst: {stem} p.{page_no} WER {wer:.1%}, numbers {s.numeric_recall}")


if __name__ == "__main__":
    main()
