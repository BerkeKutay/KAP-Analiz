"""Build data/processed/kap.db from the downloaded prospectuses and the extraction results.

Usage: python scripts/ingest.py [--db PATH]
Prerequisites: scripts/ocr.py and scripts/extract_fund_use.py have been run.
"""

import argparse
import logging
from pathlib import Path

from kap_agent.config import load_settings
from kap_agent.db.connection import connect_rw
from kap_agent.ingestion.ingest import ingest

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=None)
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    db_path = args.db or ROOT / load_settings().db_path
    conn = connect_rw(db_path)
    try:
        status = ingest(
            conn,
            raw_dir=ROOT / "data/raw",
            text_dir=ROOT / "data/processed/text",
            vision_dir=ROOT / "data/processed/vision/fund_use",
            manual_path=ROOT / "data/review/fund_use_manual.csv",
        )
    finally:
        conn.close()

    for ticker, line in status.items():
        print(f"{ticker:6} {line}")
    print(f"\ndatabase: {db_path}")


if __name__ == "__main__":
    main()
