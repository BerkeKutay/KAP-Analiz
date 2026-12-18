"""Count table-page candidates per company and kind (local only, sends nothing anywhere).

Usage: python scripts/find_tables.py   -> data/processed/table_candidates.csv + summary
"""

import csv
from collections import Counter
from pathlib import Path

from kap_agent.ingestion.tables import TABLE_KINDS, build_send_list, find_table_pages

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    cands = find_table_pages(ROOT / "data/processed/text")
    out = ROOT / "data/processed/table_candidates.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["company", "kind", "page", "score", "numbers"])
        for c in cands:
            w.writerow([c.company, c.kind, c.page, f"{c.score:.1f}", c.numbers])
    count = Counter((c.company, c.kind) for c in cands)
    kinds = list(TABLE_KINDS)
    print(f"{'':18}" + "".join(f"{k:>14}" for k in kinds))
    for company in sorted({c.company for c in cands}):
        print(f"{company:18}" + "".join(f"{count[(company, k)]:>14}" for k in kinds))
    pages = {(c.company, c.page) for c in cands}
    send = build_send_list(cands)
    send_out = ROOT / "data/processed/send_list.csv"
    with send_out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["company", "page", "kind"])
        for c in send:
            w.writerow([c.company, c.page, c.kind])
    print("\nproposed vision list (nothing sent):")
    for company in sorted({c.company for c in send}):
        pg = [f"{c.page}" for c in send if c.company == company]
        print(f"  {company:18}{len(pg):3} pages: {' '.join(pg)}")
    print(f"  TOTAL {len(send)} pages -> {send_out}")
    print(f"\ndistinct pages: {len(pages)} (a page can match several kinds)\nwritten: {out}")


if __name__ == "__main__":
    main()
