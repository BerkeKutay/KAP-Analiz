"""List the top candidate pages per company for fund use and price (writes a CSV, local only).

Usage: python scripts/find_pages.py [--top 4]
"""

import argparse
import csv
from pathlib import Path

from kap_agent.ingestion.pages import find_candidates

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text-dir", type=Path, default=ROOT / "data/processed/text")
    ap.add_argument("--out", type=Path, default=ROOT / "data/processed/candidate_pages.csv")
    ap.add_argument("--top", type=int, default=4)
    args = ap.parse_args()

    cands = find_candidates(args.text_dir, args.top)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["company", "kind", "page", "score"])
        for c in cands:
            w.writerow([c.company, c.kind, c.page, c.score])

    for kind in ("fund_use", "price"):
        print(f"\n== {kind}")
        for company in sorted({c.company for c in cands}):
            pages = [
                f"p{c.page}({c.score:.0f})"
                for c in cands
                if c.company == company and c.kind == kind
            ]
            print(f"  {company:18} {' '.join(pages) or '-'}")
    print(f"\nwritten: {args.out}")


if __name__ == "__main__":
    main()
