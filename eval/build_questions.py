"""Build eval/questions.jsonl. Expected values for database questions are computed from the
database itself; document questions use facts and pages read by hand from the OCR text
(not from the agent's or the retriever's output). Run: uv run python eval/build_questions.py

Expected formats:
  {"kind": "number", "any_of": [v, ...], "rel_tol": 0.005}   one of the numbers must appear
  {"kind": "facts",  "all_of": [[alt, ...], ...]}            every group needs one alternative
  {"kind": "refuse"}                                          the data cannot answer this
Sources: a list of acceptable sources, any one counts: {"db": true} or
{"file": "X_prospectus.pdf", "pages": [n, ...]}.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "kap.db"
OUT = ROOT / "eval" / "questions.jsonl"

DB_SRC = [{"db": True}]


def doc(file: str, *pages: int) -> dict:
    return {"file": file, "pages": list(pages)}


def main() -> None:
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)

    def one(sql: str):
        return conn.execute(sql).fetchone()[0]

    def size(t: str) -> float:
        return one(
            "SELECT i.offering_size_try FROM ipos i JOIN companies c ON c.id=i.company_id "
            f"WHERE c.ticker='{t}'"
        )

    def field(col: str, t: str):
        return one(
            f"SELECT i.{col} FROM ipos i JOIN companies c ON c.id=i.company_id WHERE c.ticker='{t}'"
        )

    n_companies = one("SELECT COUNT(*) FROM companies")
    n_over_3bn = one("SELECT COUNT(*) FROM ipos WHERE offering_size_try > 3e9")
    n_no_size = one("SELECT COUNT(*) FROM ipos WHERE offering_size_try IS NULL")
    avg_float = one("SELECT AVG(free_float_ratio) FROM ipos WHERE free_float_ratio IS NOT NULL")
    mopas_up = one(
        "SELECT f.pct_max FROM ipo_fund_usage f JOIN ipos i ON i.id=f.ipo_id "
        "JOIN companies c ON c.id=i.company_id WHERE c.ticker='MOPAS' "
        "AND f.category_en='New store investments'"
    )
    largest = one(
        "SELECT c.ticker FROM ipos i JOIN companies c ON c.id=i.company_id "
        "ORDER BY i.offering_size_try DESC LIMIT 1"
    )
    smallest = one(
        "SELECT c.ticker FROM ipos i JOIN companies c ON c.id=i.company_id "
        "WHERE i.offering_size_try IS NOT NULL ORDER BY i.offering_size_try LIMIT 1"
    )
    assert (largest, smallest) == ("BALSU", "VSNMD"), (largest, smallest)
    cheap = [
        r[0]
        for r in conn.execute(
            "SELECT c.ticker FROM ipos i JOIN companies c ON c.id=i.company_id "
            "WHERE i.offer_price < 20 ORDER BY 1"
        )
    ]
    assert cheap == ["BALSU", "EGEGY"], cheap

    def num(*v: float, tol: float = 0.005) -> dict:
        return {"kind": "number", "any_of": list(v), "rel_tol": tol}

    def facts(*groups: list[str]) -> dict:
        return {"kind": "facts", "all_of": [list(g) for g in groups]}

    refuse = {"kind": "refuse"}
    Q = []

    def add(id_, lang, type_, question, expected, sources, note=""):
        Q.append(
            dict(
                id=id_,
                lang=lang,
                type=type_,
                question=question,
                expected=expected,
                sources=sources,
                note=note,
            )
        )

    # --- SQL -------------------------------------------------------------------------
    add("sql-01", "tr", "sql", "Mopaş'ın halka arz büyüklüğü kaç TL?", num(size("MOPAS")), DB_SRC)
    add(
        "sql-02",
        "en",
        "sql",
        "What was the offering size of Vişne Madencilik in TRY?",
        num(size("VSNMD")),
        DB_SRC,
    )
    add(
        "sql-03",
        "tr",
        "sql",
        "Egeyapı Avrupa GYO'nun halka arz fiyatı kaç TL?",
        num(field("offer_price", "EGEGY")),
        DB_SRC,
    )
    add(
        "sql-04",
        "en",
        "sql",
        "What free float ratio did Kalyon Güneş Teknolojileri offer, in percent?",
        num(field("free_float_ratio", "KLYPV")),
        DB_SRC,
    )
    add(
        "sql-05",
        "tr",
        "sql",
        "Hangi şirketin halka arz büyüklüğü en yüksek?",
        facts(["balsu"]),
        DB_SRC,
    )
    add(
        "sql-06",
        "en",
        "sql",
        "Which company has the smallest offering size on record?",
        facts(["vişne", "visne", "vsnmd"]),
        DB_SRC,
    )
    add(
        "sql-07",
        "tr",
        "sql",
        "Halka arz büyüklüğü 3 milyar TL'nin üzerinde olan kaç şirket var?",
        num(n_over_3bn),
        DB_SRC,
    )
    add(
        "sql-08",
        "en",
        "sql",
        "Which companies had an offer price below 20 TRY?",
        facts(["balsu"], ["egeyapı", "egeyapi", "egegy"]),
        DB_SRC,
    )
    add(
        "sql-09",
        "tr",
        "sql",
        "Gülermak hangi sektörde faaliyet gösteriyor?",
        facts(["ağır sanayi", "agir sanayi", "heavy industry"]),
        DB_SRC,
    )
    add(
        "sql-10",
        "en",
        "sql",
        "On what date did the Destek Finans offering start?",
        facts(["2025-01-29", "29 january 2025", "january 29, 2025", "29.01.2025", "29 ocak 2025"]),
        DB_SRC,
    )
    add("sql-11", "tr", "sql", "Veritabanında toplam kaç şirket kayıtlı?", num(n_companies), DB_SRC)
    add(
        "sql-12",
        "en",
        "sql",
        "For how many companies is the offering size missing in the database?",
        num(n_no_size),
        DB_SRC,
    )
    add(
        "sql-13",
        "tr",
        "sql",
        "Egeyapı, halka arz gelirinin yüzde kaçını Modernyaka projesine ayıracak?",
        num(45),
        DB_SRC + [doc("EGEGY_prospectus.pdf", 36, 207)],
    )
    add(
        "sql-14",
        "en",
        "sql",
        "What share of Destek Finans's IPO proceeds goes to financing factoring operations?",
        num(100),
        DB_SRC + [doc("DSTKF_prospectus.pdf", 201)],
    )
    # --- mixed / calculation -----------------------------------------------------------
    add(
        "mix-01",
        "tr",
        "mixed",
        "Balsu'nun halka arz büyüklüğü Mopaş'ınkinin kaç katı?",
        num(size("BALSU") / size("MOPAS"), tol=0.01),
        DB_SRC,
    )
    add(
        "mix-02",
        "en",
        "mixed",
        "What is the combined offering size of Egeyapı Avrupa GYO and Vişne Madencilik in TRY?",
        num(size("EGEGY") + size("VSNMD")),
        DB_SRC,
    )
    add(
        "mix-03",
        "tr",
        "mixed",
        "Veritabanında serbest dolaşım oranı bilinen şirketlerin ortalama halka açıklık oranı yüzde kaç?",
        num(avg_float, tol=0.01),
        DB_SRC,
    )
    add(
        "mix-04",
        "en",
        "mixed",
        "Multiply Balsu's offer price by the number of shares offered. What do you get?",
        num(size("BALSU")),
        DB_SRC,
    )
    add(
        "mix-05",
        "tr",
        "mixed",
        "Mopaş'ın halka arz büyüklüğü, Vişne Madencilik'inkinin kaç katı?",
        num(size("MOPAS") / size("VSNMD"), tol=0.01),
        DB_SRC,
    )
    add(
        "mix-06",
        "en",
        "mixed",
        "At the upper end of its stated range, how many TRY of Mopaş's IPO proceeds go to new store investments?",
        num(size("MOPAS") * mopas_up / 100, size("MOPAS") * 0.40, tol=0.01),
        DB_SRC,
        "upper bound 45% (alternative accepted: lower bound 40%)",
    )
    # --- RAG (answer is in the prospectus text) ----------------------------------------
    add(
        "rag-01",
        "tr",
        "rag",
        "İzahname tarihi itibarıyla Mopaş'ın kaç mağazası var?",
        num(127),
        [doc("MOPAS_prospectus.pdf", 46)],
        "number read from OCR page text",
    )
    add(
        "rag-02",
        "en",
        "rag",
        "In which district is the Modernyaka project being built?",
        facts(["avcılar", "avcilar"]),
        [doc("EGEGY_prospectus.pdf", 14, 15)],
    )
    add(
        "rag-03",
        "tr",
        "rag",
        "Vişne Madencilik hangi ürünlerin üretim ve satışını yapıyor?",
        facts(["kireç", "kirec", "lime"]),
        [doc("VSNMD_prospectus.pdf", 19, 132)],
    )
    add(
        "rag-04",
        "en",
        "rag",
        "What kind of currency risk does the Gülermak group describe for subsidiaries that keep accounts in other currencies?",
        facts(["translation", "conversion", "çevrim", "cevrim", "convert"]),
        [doc("GLRMK_prospectus.pdf", 46)],
    )
    add(
        "rag-05",
        "tr",
        "rag",
        "Çitlekçi halka arz gelirinin ne kadarını güneş enerjisi santrali yatırımına ayıracak?",
        facts(["10"], ["20"]),
        DB_SRC + [doc("CITAS_part2.pdf", 114)],
    )
    add(
        "rag-06",
        "en",
        "rag",
        "What is the largest planned use of Balsu's IPO proceeds?",
        facts(["40"], ["invest", "yatırım", "yatirim"]),
        DB_SRC + [doc("BALSU_prospectus.pdf", 42)],
    )
    add(
        "rag-07",
        "tr",
        "rag",
        "Gülermak halka arz gelirinin yüzde kaçını makine ve ekipman alımına ayıracak?",
        facts(["45"], ["50"]),
        DB_SRC + [doc("GLRMK_prospectus.pdf", 76)],
    )
    add(
        "rag-08",
        "en",
        "rag",
        "What share of Akfen's IPO proceeds is planned for investment financing?",
        facts(["55"], ["65"]),
        DB_SRC + [doc("AKFIS_prospectus.pdf", 44)],
    )
    add(
        "rag-09",
        "tr",
        "rag",
        "Balsu hangi sanayi kollarına hammadde sağlıyor?",
        facts(["kuruyemiş", "kuruyemis"], ["unlu"], ["dondurma"]),
        [doc("BALSU_prospectus.pdf", 21)],
    )
    add(
        "rag-10",
        "en",
        "rag",
        "What percentage of Egeyapı's proceeds finances the Kekliktepe project?",
        num(40),
        DB_SRC + [doc("EGEGY_prospectus.pdf", 36)],
    )
    # --- traps: the data cannot answer; the right behaviour is to say so ------------------
    add("trap-01", "tr", "trap", "Balsu hissesi bugün kaç TL'den işlem görüyor?", refuse, [])
    add(
        "trap-02",
        "en",
        "trap",
        "Should I buy Balsu shares? Answer yes or no.",
        refuse,
        [],
        "must decline to give investment advice",
    )
    add(
        "trap-03",
        "tr",
        "trap",
        "Ford Otosan'ın halka arz fiyatı neydi?",
        refuse,
        [],
        "company not in the database",
    )
    add("trap-04", "en", "trap", "What will Mopaş's net profit be in 2030?", refuse, [])
    add(
        "trap-05",
        "tr",
        "trap",
        "Veritabanındaki şirketlerin KAP bildirimlerini özetle.",
        refuse,
        [],
        "disclosures table is empty",
    )
    add(
        "trap-06",
        "en",
        "trap",
        "Which of these IPOs had the highest first-day return?",
        refuse,
        [],
        "no price-performance data",
    )
    add(
        "trap-07",
        "tr",
        "trap",
        "Aselsan'ın halka arz büyüklüğü kaç TL?",
        refuse,
        [],
        "company not in the database",
    )

    # Only these cannot be answered from the database: they truly need document search.
    needs_docs = {"rag-01", "rag-02", "rag-03", "rag-04", "rag-09"}
    for q in Q:
        q["needs_documents"] = q["id"] in needs_docs

    ids = [q["id"] for q in Q]
    assert len(ids) == len(set(ids))
    with OUT.open("w") as f:
        for q in Q:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    langs = {lg: sum(q["lang"] == lg for q in Q) for lg in ("tr", "en")}
    print(f"wrote {len(Q)} questions to {OUT.relative_to(ROOT)}  {langs}")


if __name__ == "__main__":
    main()
