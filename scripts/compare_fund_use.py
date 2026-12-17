"""Compare the vision fund-use results with tesseract text and write a review CSV.

Reads data/processed/vision/fund_use/*.json, writes data/processed/review/fund_use.csv.
Nothing is sent over the network.
"""

import csv
import json
from collections import Counter
from pathlib import Path

from kap_agent.ingestion.compare import judge_items
from kap_agent.ingestion.fund_use import FundItem

ROOT = Path(__file__).resolve().parent.parent


def load_items(record: dict) -> tuple[FundItem, ...]:
    return tuple(FundItem(**i) for i in record["items"])


def main() -> None:
    vision_dir = ROOT / "data/processed/vision/fund_use"
    text_dir = ROOT / "data/processed/text"
    out = ROOT / "data/processed/review/fund_use.csv"
    out.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    for f in sorted(vision_dir.glob("*.json")):
        rec = json.loads(f.read_text(encoding="utf-8"))
        ocr = "\n".join(
            (text_dir / rec["stem"] / f"page_{p:04d}.txt").read_text(encoding="utf-8")
            for p in rec["pages_sent"]
        )
        for v in judge_items(load_items(rec), ocr):
            rows.append(
                {
                    "stem": rec["stem"],
                    "category": v.category,
                    "pct_min": v.pct_min,
                    "pct_max": v.pct_max,
                    "ocr_verdict": v.verdict,
                    "sum_check": rec["sum_check"],
                    "verified": int(v.verdict == "agree" and rec["sum_check"] == "ok"),
                    "ocr_evidence": v.evidence,
                }
            )

    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    print(f"{'source':18} items agree conflict silent  sum  verified")
    for stem in sorted({r["stem"] for r in rows}):
        mine = [r for r in rows if r["stem"] == stem]
        c = Counter(r["ocr_verdict"] for r in mine)
        print(
            f"{stem:18} {len(mine):5} {c['agree']:5} {c['conflict']:8} {c['silent']:6}  "
            f"{mine[0]['sum_check']:10} {sum(r['verified'] for r in mine)}/{len(mine)}"
        )
    total = sum(r["verified"] for r in rows)
    print(f"\nverified {total} of {len(rows)} items; the rest need review: {out}")


if __name__ == "__main__":
    main()
