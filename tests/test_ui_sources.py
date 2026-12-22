from kap_agent.agent.loop import Step
from kap_agent.ui.sources import collect_sources, split_source


def step(tool, args, result, is_error=False):
    return Step(1, tool, args, 1.0, is_error, "s", result)


def test_split_source():
    assert split_source("MOPAS_izahname.pdf, p.35") == ("MOPAS_izahname.pdf", 35)
    assert split_source("weird") == ("weird", None)


def test_evidence_becomes_document_cards():
    result = {
        "evidence": [
            {
                "source": "MOPAS_izahname.pdf, p.35",
                "section": "4.1. X",
                "reader": "ocr",
                "quotes": ["127 mağaza"],
            },
        ]
    }
    (card,) = collect_sources([step("search_documents", {}, result)])
    assert card.kind == "document"
    assert (card.company, card.page, card.reader) == ("MOPAS", 35, "ocr")
    assert card.quotes == ("127 mağaza",)


def test_raw_results_use_text_as_quote():
    result = {"results": [{"source": "A_x.pdf, p.2", "company": "A", "text": "hello"}]}
    (card,) = collect_sources([step("search_documents", {}, result)])
    assert card.quotes == ("hello",) and card.company == "A"


def test_sql_and_company_cards_and_errors_skipped():
    cards = collect_sources(
        [
            step("run_sql", {"query": "SELECT 1"}, {"rows": []}),
            step("get_company_info", {"company": "BALSU"}, {}),
            step("run_sql", {"query": "BAD"}, "error", is_error=True),
            step("calculator", {"expression": "1+1"}, 2),
        ]
    )
    assert [c.kind for c in cards] == ["database", "database"]
    assert cards[0].detail == "SELECT 1"


def test_duplicates_removed():
    r = {"evidence": [{"source": "A_x.pdf, p.2", "quotes": ["q"]}]}
    steps = [step("search_documents", {}, r), step("search_documents", {}, r)]
    assert len(collect_sources(steps)) == 1


def test_non_digit_page():
    assert split_source("a.pdf, p.x") == ("a.pdf", None)
