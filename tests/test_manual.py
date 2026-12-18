import json
import sqlite3

import pymupdf
import pytest

from kap_agent.db.connection import connect_rw
from kap_agent.ingestion import ingest as ing
from kap_agent.ingestion.fund_use import FundItem
from kap_agent.ingestion.manual import (
    ManualEntry,
    StoredItem,
    apply_manual,
    load_manual,
)

HEADER = "ticker,category,decision,pct_min,pct_max,source_file,source_page,note\n"


def stored(category, lo, hi, verified=False):
    return StoredItem(FundItem(category, None, lo, hi, None), verified, 7)


def entry(decision, category="A", lo=None, hi=None, page=None, file=None):
    return ManualEntry("ACME", category, decision, lo, hi, file, page, "")


def test_confirmed_marks_verified_with_manual_method():
    [out] = apply_manual("ACME", [stored("A", 40, 40)], [entry("confirmed")])
    assert out.verified and out.read_method == "manual" and out.item.pct_min == 40


def test_corrected_replaces_the_figure():
    [out] = apply_manual("ACME", [stored("A", 15, 15)], [entry("corrected", lo=5, hi=5)])
    assert (out.item.pct_min, out.item.pct_max, out.verified) == (5, 5, True)


def test_rejected_drops_the_row():
    assert apply_manual("ACME", [stored("A", 40, 40)], [entry("rejected")]) == []


def test_added_row_needs_no_machine_row():
    [out] = apply_manual(
        "ACME", [], [entry("added", "Yeni", 10, 20, page=12, file="prospectuses/X.pdf")]
    )
    assert out.item.category == "Yeni" and out.source_page == 12
    assert out.source_file == "prospectuses/X.pdf" and out.verified


def test_untouched_rows_stay_as_they_were():
    rows = [stored("A", 40, 40), stored("B", 60, 60)]
    out = apply_manual("ACME", rows, [entry("confirmed", "A")])
    assert [o.verified for o in out] == [True, False]


def test_unmatched_decision_is_logged_not_applied(caplog):
    apply_manual("ACME", [stored("A", 40, 40)], [entry("confirmed", "Typo")])
    assert "matches no row" in caplog.text


def test_load_manual_reads_rows_and_accepts_decimal_comma(tmp_path):
    f = tmp_path / "m.csv"
    f.write_text(HEADER + 'acme,A,corrected,"12,5",15,,,checked\n', encoding="utf-8")
    [e] = load_manual(f)["ACME"]
    assert (e.decision, e.pct_min, e.pct_max, e.note) == ("corrected", 12.5, 15.0, "checked")


@pytest.mark.parametrize(
    "row",
    [
        "ACME,A,maybe,,,,,\n",  # unknown decision
        "ACME,A,corrected,,,,,\n",  # corrected without figures
        "ACME,A,corrected,50,40,,,\n",  # inverted range
        "ACME,A,corrected,5,150,,,\n",  # out of range
        "ACME,A,added,10,10,,,\n",  # added without page
        "ACME,A,corrected,abc,10,,,\n",  # not a number
    ],
)
def test_load_manual_rejects_bad_rows(tmp_path, row):
    f = tmp_path / "m.csv"
    f.write_text(HEADER + row, encoding="utf-8")
    with pytest.raises(ValueError, match="line 2"):
        load_manual(f)


def test_missing_file_means_no_decisions(tmp_path):
    assert load_manual(tmp_path / "nope.csv") == {}
    assert load_manual(None) == {}


# --- through ingest ----------------------------------------------------------------------


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(ing, "COMPANIES", (ing.CompanySpec("ACME", "Acme", "food", ("ACME_p",)),))
    (tmp_path / "raw/prospectuses").mkdir(parents=True)
    doc = pymupdf.open()
    doc.new_page()
    doc.save(tmp_path / "raw/prospectuses/ACME_p.pdf")
    doc.close()
    (tmp_path / "text/ACME_p").mkdir(parents=True)
    (tmp_path / "text/ACME_p/page_0001.txt").write_text("alakasiz", encoding="utf-8")
    (tmp_path / "vision").mkdir()
    conn = connect_rw(tmp_path / "t.db")
    conn.row_factory = sqlite3.Row
    yield tmp_path, conn
    conn.close()


def vision(tmp_path, items, sum_check="ok"):
    rec = {
        "stem": "ACME_p",
        "pages_sent": [1],
        "found": True,
        "items": [
            {"category": c, "category_en": None, "pct_min": lo, "pct_max": hi, "page": 1}
            for c, lo, hi in items
        ],
        "sum_check": sum_check,
    }
    (tmp_path / "vision/ACME_p.json").write_text(json.dumps(rec), encoding="utf-8")


def run(tmp_path, conn, manual_text):
    path = tmp_path / "manual.csv"
    path.write_text(HEADER + manual_text, encoding="utf-8")
    return ing.ingest(conn, tmp_path / "raw", tmp_path / "text", tmp_path / "vision", path)


def rows(conn):
    return conn.execute(
        "SELECT category, pct_min, pct_max, verified, read_method, source_file, source_page "
        "FROM ipo_fund_usage ORDER BY id"
    ).fetchall()


def test_manual_confirmation_verifies_rows_through_ingest(env):
    tmp_path, conn = env
    vision(tmp_path, [("A", 60, 60), ("B", 40, 40)])
    run(tmp_path, conn, "ACME,A,confirmed,,,,,ok\nACME,B,confirmed,,,,,ok\n")
    assert [(r["verified"], r["read_method"]) for r in rows(conn)] == [(1, "manual")] * 2


def test_correction_that_breaks_the_sum_stops_storing(env):
    tmp_path, conn = env
    vision(tmp_path, [("A", 60, 60), ("B", 40, 40)])
    status = run(tmp_path, conn, "ACME,A,corrected,10,10,,,\n")
    assert "NOT stored" in status["ACME"] and rows(conn) == []


def test_manual_rows_can_fill_a_company_the_machine_could_not_read(env):
    tmp_path, conn = env
    vision(tmp_path, [("A", 20, 25)], sum_check="mismatch")  # machine result is unusable
    status = run(
        tmp_path,
        conn,
        "ACME,Kredi,added,60,60,prospectuses/ACME_p.pdf,1,\nACME,Yatırım,added,40,40,,2,\n",
    )
    assert status["ACME"] == "2 items, 2 verified"
    got = rows(conn)
    assert got[0]["category"] == "Kredi" and got[1]["source_file"] == "prospectuses/ACME_p.pdf"
    assert all(r["category"] != "A" for r in got)  # the unusable machine row is not stored
