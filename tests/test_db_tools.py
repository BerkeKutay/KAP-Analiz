import pytest

from kap_agent.db.connection import connect_rw
from kap_agent.llm.base import ToolCall
from kap_agent.tools.default import build_registry


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "t.db"
    conn = connect_rw(path)
    conn.executescript(
        """
        INSERT INTO companies (id, ticker, name, sector) VALUES
          (1, 'MOPAS', 'Mopaş Marketcilik Gıda Sanayi ve Ticaret A.Ş.', 'retail'),
          (2, 'BALSU', 'Balsu Gıda Sanayi ve Ticaret A.Ş.', 'food'),
          (3, 'VSNMD', 'Vişne Madencilik Üretim Sanayi ve Ticaret A.Ş.', 'mining');
        INSERT INTO ipos (id, company_id, offer_price, offering_size_try, free_float_ratio,
                          terms_source)
          VALUES (1, 1, 35.0, 2006550000, 21.0, 'disclosures/MOPAS_broker_summary.pdf'),
                 (2, 2, 17.57, 4884460000, 25.0, NULL),
                 (3, 3, NULL, NULL, NULL, NULL);
        INSERT INTO ipo_fund_usage (ipo_id, category, category_en, pct_min, pct_max,
                                    source_file, source_page, read_method, verified)
          VALUES (1, 'Yeni mağaza yatırımları', 'New stores', 40, 45, 'p.pdf', 276, 'vision', 0),
                 (2, 'Banka kredilerinin ödenmesi', 'Debt repayment', 30, 30, 'b.pdf', 42,
                  'ocr+vision', 1);
        INSERT INTO documents (company_id, source_type, file_path, page_count)
          VALUES (1, 'prospectus', 'prospectuses/MOPAS_prospectus.pdf', 292);
        """
    )
    conn.commit()
    conn.close()
    return path


@pytest.fixture
def registry(db_path):
    return build_registry(db_path)


def call(registry, name, **args):
    return registry.execute(ToolCall(name, args))


def spec(registry, name):
    return next(s for s in registry.specs() if s.name == name)


# --- run_sql ---------------------------------------------------------------------------


def test_run_sql_returns_rows(registry):
    r = call(registry, "run_sql", query="SELECT ticker FROM companies ORDER BY ticker")
    assert not r.is_error
    assert r.content["rows"] == [["BALSU"], ["MOPAS"], ["VSNMD"]]


def test_run_sql_description_contains_live_schema_and_row_counts(registry):
    description = spec(registry, "run_sql").description
    assert "CREATE TABLE ipo_fund_usage" in description
    assert "pct_min" in description
    assert "-- companies: 3 rows" in description


@pytest.mark.parametrize(
    "query",
    ["DELETE FROM companies", "DROP TABLE ipos", "SELECT 1; SELECT 2", "PRAGMA table_info(ipos)"],
)
def test_run_sql_rejects_unsafe_queries_as_tool_errors(registry, query, db_path):
    r = call(registry, "run_sql", query=query)
    assert r.is_error and isinstance(r.content, str)
    assert call(registry, "run_sql", query="SELECT count(*) FROM companies").content["rows"] == [
        [3]
    ]


def test_run_sql_sql_error_is_readable(registry):
    r = call(registry, "run_sql", query="SELECT nope FROM companies")
    assert r.is_error and "nope" in r.content


def test_run_sql_requires_query(registry):
    assert call(registry, "run_sql").is_error


# --- get_company_info ------------------------------------------------------------------


def test_company_by_ticker_case_insensitive(registry):
    r = call(registry, "get_company_info", company="mopas")
    assert r.content["ticker"] == "MOPAS"
    assert r.content["ipo"]["offer_price"] == 35.0
    assert r.content["ipo_source"] == "disclosures/MOPAS_broker_summary.pdf"
    assert r.content["fund_usage"][0]["source_page"] == 276
    assert r.content["documents"][0]["page_count"] == 292


def test_company_by_name_ignores_turkish_letters(registry):
    assert call(registry, "get_company_info", company="Vişne").content["ticker"] == "VSNMD"
    assert (
        call(registry, "get_company_info", company="VISNE madencilik").content["ticker"] == "VSNMD"
    )


def test_ambiguous_name_lists_candidates(registry):
    r = call(registry, "get_company_info", company="gıda")
    assert r.is_error
    assert "MOPAS" in r.content and "BALSU" in r.content


def test_ticker_wins_over_name_ambiguity(registry):
    assert call(registry, "get_company_info", company="BALSU").content["ticker"] == "BALSU"


def test_unknown_company_lists_known_ones(registry):
    r = call(registry, "get_company_info", company="Foo")
    assert r.is_error and "MOPAS" in r.content and "Known companies" in r.content


def test_missing_values_are_reported_not_invented(registry):
    r = call(registry, "get_company_info", company="VSNMD")
    assert r.content["ipo"]["offer_price"] is None
    assert "offer_price" in r.content["ipo_missing_fields"]
    assert r.content["fund_usage"] == []
    assert "No usable use-of-proceeds data" in r.content["fund_usage_note"]


def test_blank_company_is_an_error(registry):
    assert call(registry, "get_company_info", company="  ").is_error


def test_registry_exposes_all_three_tools(registry):
    assert {s.name for s in registry.specs()} == {"run_sql", "get_company_info", "calculate"}
