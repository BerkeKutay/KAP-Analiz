"""Second-reader pass: send fund-use candidate pages to Gemini and save validated JSON.

Only the pages listed by find_pages (plus the page after each, since tables span pages)
are sent. Results go to data/processed/vision/fund_use/<stem>.json (local, gitignored).

Usage:
  python scripts/extract_fund_use.py --dry-run          # list pages, send nothing
  python scripts/extract_fund_use.py [--stem MOPAS_prospectus ...]
"""

import argparse
import json
import logging
from dataclasses import asdict
from pathlib import Path

import pymupdf

from kap_agent.config import load_settings
from kap_agent.ingestion.fund_use import (
    SYSTEM,
    build_prompt,
    check_sum,
    parse_response,
    render_pages_b64,
)
from kap_agent.ingestion.pages import find_candidates
from kap_agent.llm.base import Message
from kap_agent.llm.gemini import GeminiClient

ROOT = Path(__file__).resolve().parent.parent
MAX_IMAGES = 4


def pages_to_send(candidates, total_pages: int) -> list[int]:
    """Top 2 candidates, each followed by the next page, in page order (max MAX_IMAGES)."""
    chosen: set[int] = set()
    for c in candidates[:2]:
        chosen.add(c.page)
        if c.page + 1 <= total_pages:
            chosen.add(c.page + 1)
    return sorted(chosen)[:MAX_IMAGES]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stem", action="append", help="only these PDF stems")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    cands = [
        c for c in find_candidates(ROOT / "data/processed/text", top=2) if c.kind == "fund_use"
    ]
    stems = sorted({c.company for c in cands})
    if args.stem:
        stems = [s for s in stems if s in args.stem]

    out_dir = ROOT / "data/processed/vision/fund_use"
    out_dir.mkdir(parents=True, exist_ok=True)
    client = None if args.dry_run else GeminiClient(load_settings())

    for stem in stems:
        pdf = ROOT / "data/raw/prospectuses" / f"{stem}.pdf"
        with pymupdf.open(pdf) as doc:
            total = doc.page_count
        pages = pages_to_send([c for c in cands if c.company == stem], total)
        print(f"{stem}: pages {pages}")
        if args.dry_run:
            continue

        message = Message(
            role="user", text=build_prompt(pages), images=tuple(render_pages_b64(pdf, pages))
        )
        try:
            reply = client.generate([message], system=SYSTEM)
        except Exception as exc:  # one failing company must not lose the others
            print(f"  FAILED: {type(exc).__name__}: {exc}")
            continue

        result = parse_response(reply.text)
        status = check_sum(result.items)
        record = {
            "stem": stem,
            "pages_sent": pages,
            "model_reply": reply.text,
            "found": result.found,
            "items": [asdict(i) for i in result.items],
            "notes": result.notes,
            "problems": list(result.problems),
            "sum_check": status,
        }
        (out_dir / f"{stem}.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"  found={result.found} items={len(result.items)} sum_check={status}")


if __name__ == "__main__":
    main()
