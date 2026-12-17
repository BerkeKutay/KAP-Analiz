"""Re-apply strip_stamp to already-extracted page files (no OCR is re-run).

Usage: python scripts/restamp_clean.py [text_dir]
"""

import sys
from pathlib import Path

from kap_agent.ingestion.ocr import _write_atomic, strip_stamp

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    text_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/processed/text"
    changed = total = 0
    for f in sorted(text_dir.glob("*/page_*.txt")):
        total += 1
        old = f.read_text(encoding="utf-8")
        new = strip_stamp(old)
        if new != old.strip():
            _write_atomic(f, new)
            changed += 1
    print(f"{changed} of {total} page files cleaned")


if __name__ == "__main__":
    main()
