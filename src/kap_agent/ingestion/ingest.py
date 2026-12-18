"""Load companies, documents and fund-use items into SQLite.

Fund-use items come from the vision pass and are only marked verified when tesseract's
text independently agrees AND the percentages add up (see compare.py). Companies whose
percentages cannot add up are not stored at all: missing data is better than a partial list
that reads like a complete one.
"""

from __future__ import annotations

import json
import logging
import sqlite3
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from kap_agent.ingestion.broker import parse_summary, read_summary_text
from kap_agent.ingestion.compare import category_stems, judge_items
from kap_agent.ingestion.fund_use import FundItem, check_sum
from kap_agent.ingestion.manual import StoredItem, apply_manual, load_manual
from kap_agent.ingestion.pages import fold

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CompanySpec:
    ticker: str
    name: str  # as printed on the prospectus cover
    sector: str
    stems: tuple[str, ...]  # prospectus PDF stems belonging to this company (may be empty)


COMPANIES = (
    CompanySpec(
        "AKFIS", "Akfen İnşaat Turizm ve Ticaret A.Ş.", "construction", ("AKFIS_prospectus",)
    ),
    CompanySpec("BALSU", "Balsu Gıda Sanayi ve Ticaret A.Ş.", "food", ("BALSU_prospectus",)),
    CompanySpec(
        "CITAS", "Çitlekçi Mağazacılık Gıda A.Ş.", "retail", ("CITAS_part1", "CITAS_part2")
    ),
    CompanySpec("DSTKF", "Destek Finans Faktoring A.Ş.", "finance", ("DSTKF_prospectus",)),
    CompanySpec(
        "EGEGY",
        "Egeyapı Avrupa Gayrimenkul Yatırım Ortaklığı A.Ş.",
        "real estate (REIT)",
        ("EGEGY_prospectus",),
    ),
    CompanySpec(
        "GLRMK",
        "Gülermak Ağır Sanayi İnşaat ve Taahhüt A.Ş.",
        "heavy industry / construction",
        ("GLRMK_prospectus",),
    ),
    CompanySpec(
        "MOPAS", "Mopaş Marketcilik Gıda Sanayi ve Ticaret A.Ş.", "retail", ("MOPAS_prospectus",)
    ),
    CompanySpec(
        "VSNMD", "Vişne Madencilik Üretim Sanayi ve Ticaret A.Ş.", "mining", ("VSNMD_prospectus",)
    ),
    # Only a broker summary was found for Kalyon (no prospectus), so its fund use is unknown.
    CompanySpec("KLYPV", "Kalyon Güneş Teknolojileri Üretim A.Ş.", "energy", ()),
)


def locate_page(item: FundItem, page_texts: dict[int, str]) -> int | None:
    """PDF page whose OCR text shares the most category words with the item (None if none)."""
    stems = category_stems(item.category)
    best_page, best = None, 0
    for page, text in sorted(page_texts.items()):
        folded = fold(text)
        score = sum(stem in folded for stem in stems)
        if score > best:
            best_page, best = page, score
    return best_page


def choose_record(records: list[dict], verified_counts: list[int]) -> dict | None:
    """Among several PDF parts of one company keep the best-supported extraction."""
    usable = [(n, r) for n, r in zip(verified_counts, records, strict=True) if r["found"]]
    if not usable:
        return None
    return max(usable, key=lambda t: (t[0], t[1]["sum_check"] == "ok"))[1]


def evaluate_record(record: dict, text_dir: Path) -> list[StoredItem]:
    """Judge one vision record against tesseract text; returns items ready to store."""
    items = tuple(FundItem(**i) for i in record["items"])
    pages = {
        p: (text_dir / record["stem"] / f"page_{p:04d}.txt").read_text(encoding="utf-8")
        for p in record["pages_sent"]
    }
    verdicts = judge_items(items, "\n".join(pages.values()))
    sum_ok = record["sum_check"] == "ok"
    return [
        StoredItem(item, sum_ok and v.verdict == "agree", locate_page(item, pages))
        for item, v in zip(items, verdicts, strict=True)
    ]


def _read_broker_summary(conn, company_id: int, spec: CompanySpec, raw_dir: Path):
    """Register the broker summary as a document and parse it. None if there is no file."""
    path = raw_dir / "disclosures" / f"{spec.ticker}_broker_summary.pdf"
    if not path.exists():
        logger.warning("%s: no broker summary, IPO price/size fields stay NULL", spec.ticker)
        return None
    with pymupdf.open(path) as doc:
        pages = doc.page_count
    conn.execute(
        "INSERT INTO documents (company_id, source_type, file_path, page_count) "
        "VALUES (?, 'broker_summary', ?, ?) ON CONFLICT(file_path) DO UPDATE SET "
        "page_count=excluded.page_count",
        (company_id, f"disclosures/{path.name}", pages),
    )
    summary = parse_summary(read_summary_text(path))
    for msg in summary.problems + summary.warnings:
        logger.warning("%s broker summary: %s", spec.ticker, msg)
    return summary


def ingest(
    conn: sqlite3.Connection,
    raw_dir: Path,
    text_dir: Path,
    vision_dir: Path,
    manual_path: Path | None = None,
) -> dict[str, str]:
    """Fill the database. Safe to re-run: each company's rows are replaced. Returns a status
    line per ticker for the caller to print."""
    status: dict[str, str] = {}
    manual = load_manual(manual_path)
    for spec in COMPANIES:
        conn.execute(
            "INSERT INTO companies (ticker, name, sector) VALUES (?, ?, ?) "
            "ON CONFLICT(ticker) DO UPDATE SET name=excluded.name, sector=excluded.sector",
            (spec.ticker, spec.name, spec.sector),
        )
        company_id = conn.execute(
            "SELECT id FROM companies WHERE ticker=?", (spec.ticker,)
        ).fetchone()[0]

        for stem in spec.stems:
            pdf = raw_dir / "prospectuses" / f"{stem}.pdf"
            if not pdf.exists():
                logger.warning("%s: missing %s", spec.ticker, pdf.name)
                continue
            with pymupdf.open(pdf) as doc:
                pages = doc.page_count
            conn.execute(
                "INSERT INTO documents (company_id, source_type, file_path, page_count) "
                "VALUES (?, 'prospectus', ?, ?) ON CONFLICT(file_path) DO UPDATE SET "
                "page_count=excluded.page_count",
                (company_id, f"prospectuses/{pdf.name}", pages),
            )

        first_pdf = f"prospectuses/{spec.stems[0]}.pdf" if spec.stems else None
        summary = _read_broker_summary(conn, company_id, spec, raw_dir)
        conn.execute(
            "INSERT INTO ipos (company_id, prospectus_file, offer_price, total_shares_offered, "
            "free_float_ratio, offering_start, offering_end, offering_size_try, terms_source) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(company_id) DO UPDATE SET "
            "prospectus_file=excluded.prospectus_file, offer_price=excluded.offer_price, "
            "total_shares_offered=excluded.total_shares_offered, "
            "free_float_ratio=excluded.free_float_ratio, offering_start=excluded.offering_start, "
            "offering_end=excluded.offering_end, offering_size_try=excluded.offering_size_try, "
            "terms_source=excluded.terms_source",
            (
                company_id,
                first_pdf,
                summary.offer_price if summary else None,
                summary.total_shares_offered if summary else None,
                summary.free_float_ratio if summary else None,
                summary.offering_start if summary else None,
                summary.offering_end if summary else None,
                summary.offering_size_try if summary else None,
                f"disclosures/{spec.ticker}_broker_summary.pdf" if summary else None,
            ),
        )
        ipo_id = conn.execute("SELECT id FROM ipos WHERE company_id=?", (company_id,)).fetchone()[0]
        conn.execute("DELETE FROM ipo_fund_usage WHERE ipo_id=?", (ipo_id,))

        records, evaluated = [], []
        for stem in spec.stems:
            path = vision_dir / f"{stem}.json"
            if path.exists():
                rec = json.loads(path.read_text(encoding="utf-8"))
                records.append(rec)
                evaluated.append(evaluate_record(rec, text_dir))
        counts = [sum(s.verified for s in ev) for ev in evaluated]
        chosen = choose_record(records, counts)
        sum_ok = chosen is not None and chosen["sum_check"] == "ok"
        machine = evaluated[records.index(chosen)] if sum_ok else []
        default_file = f"prospectuses/{chosen['stem']}.pdf" if chosen else first_pdf
        stored = apply_manual(spec.ticker, machine, manual.get(spec.ticker, []))

        if not stored:
            if chosen is None:
                status[spec.ticker] = (
                    "no prospectus, fund use unknown"
                    if not spec.stems
                    else "no fund-use data (not found by the vision pass)"
                )
            else:
                status[spec.ticker] = (
                    f"fund use NOT stored: percentages do not add up ({chosen['sum_check']})"
                )
                logger.warning(
                    "%s: fund use skipped, sum check %s", spec.ticker, chosen["sum_check"]
                )
            continue
        final_check = check_sum(tuple(s.item for s in stored))
        if final_check != "ok":
            status[spec.ticker] = f"fund use NOT stored: percentages do not add up ({final_check})"
            logger.warning(
                "%s: fund use skipped after manual review, sum %s", spec.ticker, final_check
            )
            continue

        for s in stored:
            if s.source_page is None:
                logger.warning("%s: no source page found for %r", spec.ticker, s.item.category)
            conn.execute(
                "INSERT INTO ipo_fund_usage (ipo_id, category, category_en, pct_min, pct_max, "
                "source_file, source_page, read_method, verified) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    ipo_id,
                    s.item.category,
                    s.item.category_en,
                    s.item.pct_min,
                    s.item.pct_max,
                    s.source_file or default_file,
                    s.source_page,
                    s.read_method or ("ocr+vision" if s.verified else "vision"),
                    int(s.verified),
                ),
            )
        status[spec.ticker] = f"{len(stored)} items, {sum(s.verified for s in stored)} verified"
    conn.commit()
    return status
