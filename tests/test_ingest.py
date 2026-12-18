import json

import pymupdf
import pytest

from kap_agent.db.connection import connect_rw
from kap_agent.ingestion import ingest as ing
from kap_agent.ingestion.fund_use import FundItem

SPEC = ing.CompanySpec("ACME", "Acme A.Ş.", "food", ("ACME_prospectus",))


def make_pdf(path, n=3):
    doc = pymupdf.open()
    for _ in range(n):
        doc.new_page()
    doc.save(path)
    doc.close()


def record(stem, items, sum_check="ok", pages=(2,), found=True):
    return {
        "stem": stem,
        "pages_sent": list(pages),
        "found": found,
        "items": items,
        "sum_check": sum_check,
    }


def item(category, lo, hi, en=None):
    return {"category": category, "category_en": en, "pct_min": lo, "pct_max": hi, "page": 99}


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(ing, "COMPANIES", (SPEC,))
    (tmp_path / "raw/prospectuses").mkdir(parents=True)
    make_pdf(tmp_path / "raw/prospectuses/ACME_prospectus.pdf")
    (tmp_path / "text/ACME_prospectus").mkdir(parents=True)
    (tmp_path / "text/ACME_prospectus/page_0002.txt").write_text(
        "Kullanım Alanı\nYatırım harcamaları %60\nBorç ödemesi %40\n", encoding="utf-8"
    )
    (tmp_path / "vision").mkdir()
    conn = connect_rw(tmp_path / "t.db")
    yield tmp_path, conn
    conn.close()


def run(tmp_path, conn):
    return ing.ingest(conn, tmp_path / "raw", tmp_path / "text", tmp_path / "vision")


def write_vision(tmp_path, rec):
    (tmp_path / "vision" / f"{rec['stem']}.json").write_text(json.dumps(rec), encoding="utf-8")


def test_verified_items_are_stored_with_provenance(env):
    tmp_path, conn = env
    write_vision(
        tmp_path,
        record(
            "ACME_prospectus",
            [item("Yatırım harcamaları", 60, 60, "Investment"), item("Borç ödemesi", 40, 40)],
        ),
    )
    status = run(tmp_path, conn)
    assert status["ACME"] == "2 items, 2 verified"
    row = conn.execute(
        "SELECT category, category_en, pct_min, source_file, source_page, read_method, verified "
        "FROM ipo_fund_usage ORDER BY id"
    ).fetchone()
    assert tuple(row) == (
        "Yatırım harcamaları", "Investment", 60, "prospectuses/ACME_prospectus.pdf", 2,
        "ocr+vision", 1,
    )  # fmt: skip
    # the model's own page number (99) is never used
    assert (
        conn.execute("SELECT count(*) FROM ipo_fund_usage WHERE source_page=99").fetchone()[0] == 0
    )


def test_item_without_tesseract_support_is_stored_unverified(env):
    tmp_path, conn = env
    write_vision(tmp_path, record("ACME_prospectus", [item("Pazarlama giderleri", 100, 100)]))
    run(tmp_path, conn)
    row = conn.execute("SELECT read_method, verified, source_page FROM ipo_fund_usage").fetchone()
    assert tuple(row) == ("vision", 0, None)


def test_sum_mismatch_stores_nothing(env):
    tmp_path, conn = env
    write_vision(
        tmp_path, record("ACME_prospectus", [item("Yatırım harcamaları", 20, 25)], "mismatch")
    )
    status = run(tmp_path, conn)
    assert "NOT stored" in status["ACME"]
    assert conn.execute("SELECT count(*) FROM ipo_fund_usage").fetchone()[0] == 0
    assert conn.execute("SELECT count(*) FROM companies").fetchone()[0] == 1


def test_incomplete_sum_check_stores_nothing(env):
    tmp_path, conn = env
    write_vision(
        tmp_path,
        record(
            "ACME_prospectus", [item("Yatırım harcamaları", None, None)], sum_check="incomplete"
        ),
    )
    assert "NOT stored" in run(tmp_path, conn)["ACME"]
    assert conn.execute("SELECT count(*) FROM ipo_fund_usage").fetchone()[0] == 0


def test_rerun_replaces_rows_instead_of_duplicating(env):
    tmp_path, conn = env
    write_vision(tmp_path, record("ACME_prospectus", [item("Yatırım harcamaları", 100, 100)]))
    run(tmp_path, conn)
    run(tmp_path, conn)
    for table in ("companies", "documents", "ipos", "ipo_fund_usage"):
        assert conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 1


def test_company_without_vision_result_still_gets_document_and_ipo(env):
    tmp_path, conn = env
    status = run(tmp_path, conn)
    assert "no fund-use data" in status["ACME"]
    assert conn.execute("SELECT page_count FROM documents").fetchone()[0] == 3
    assert (
        conn.execute("SELECT prospectus_file FROM ipos")
        .fetchone()[0]
        .endswith("ACME_prospectus.pdf")
    )


def test_choose_record_prefers_more_verified_items():
    a = {"found": True, "sum_check": "ok", "stem": "a"}
    b = {"found": True, "sum_check": "ok", "stem": "b"}
    assert ing.choose_record([a, b], [1, 3]) is b
    assert ing.choose_record([{"found": False, "sum_check": "ok"}], [0]) is None


def test_locate_page_picks_page_with_most_category_words():
    item_ = FundItem("Yatırım harcamaları", None, 1, 1, None)
    pages = {5: "alakasız", 6: "yatırım harcamaları tablosu", 7: "yalnızca harcamaları"}
    assert ing.locate_page(item_, pages) == 6
    assert ing.locate_page(item_, {5: "hiçbiri"}) is None


SUMMARY_LINES = [
    "Talep Toplama Tarihleri : 12-13-14 Şubat 2025",
    "Halka Arz Fiyatı: 10,00 TL",
    "Halka Arz Miktarı",
    "5.000.000 TL (Sermaye Artırımı: 5.000.000 TL)",
    "Halka Arz Büyüklüğü",
    "50.000.000 TL",
    "Halka Açıklık Oranı",
    "%25,00",
]


def add_summary(tmp_path, monkeypatch, ticker="ACME"):
    """A blank one-page PDF stands in for the file; its text is faked (the built-in PDF font
    cannot draw Turkish letters). Parsing itself is covered in test_broker.py."""
    (tmp_path / "raw/disclosures").mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    doc.new_page()
    doc.save(tmp_path / f"raw/disclosures/{ticker}_broker_summary.pdf")
    doc.close()
    monkeypatch.setattr(ing, "read_summary_text", lambda path: "\n".join(SUMMARY_LINES))


def test_broker_summary_fills_ipo_fields_and_is_registered_as_document(env, monkeypatch):
    tmp_path, conn = env
    add_summary(tmp_path, monkeypatch)
    run(tmp_path, conn)
    row = conn.execute(
        "SELECT offer_price, total_shares_offered, offering_size_try, free_float_ratio, "
        "offering_start, offering_end, intermediary FROM ipos"
    ).fetchone()
    assert tuple(row) == (10.0, 5_000_000, 50_000_000, 25.0, "2025-02-12", "2025-02-14", None)
    source = conn.execute("SELECT terms_source FROM ipos").fetchone()[0]
    assert source == "disclosures/ACME_broker_summary.pdf"
    types = [r[0] for r in conn.execute("SELECT source_type FROM documents ORDER BY id")]
    assert types == ["prospectus", "broker_summary"]


def test_company_without_summary_keeps_null_ipo_fields(env):
    tmp_path, conn = env
    run(tmp_path, conn)
    row = conn.execute("SELECT offer_price, offering_size_try, terms_source FROM ipos").fetchone()
    assert tuple(row) == (None, None, None)  # no summary, so no source is claimed


def test_company_without_prospectus_is_still_ingested(env, monkeypatch):
    tmp_path, conn = env
    monkeypatch.setattr(ing, "COMPANIES", (ing.CompanySpec("KLY", "Kly A.Ş.", "energy", ()),))
    add_summary(tmp_path, monkeypatch, "KLY")
    status = run(tmp_path, conn)
    assert status["KLY"] == "no prospectus, fund use unknown"
    row = conn.execute("SELECT prospectus_file, offer_price FROM ipos").fetchone()
    assert tuple(row) == (None, 10.0)
