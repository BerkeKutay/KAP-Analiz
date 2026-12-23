"""Name and company-attribution checks (grounding.py), plus their wiring into the agent loop."""

from kap_agent.agent.loop import run_agent
from kap_agent.agent.prompts import GROUNDING_FALLBACK
from kap_agent.grounding import (
    CompanyDirectory,
    Evidence,
    check_answer,
    misattributed_numbers,
    unsupported_names,
)
from kap_agent.llm.base import LLMClient, LLMResponse, ToolCall, ToolSpec, Usage
from kap_agent.numbers import ungrounded_numbers
from kap_agent.tools.base import Tool, ToolRegistry

COMPANIES = [
    ("BALSU", "Balsu Gıda Sanayi ve Ticaret A.Ş."),
    ("MOPAS", "Mopaş Marketcilik Gıda Sanayi ve Ticaret A.Ş."),
    ("DSTKF", "Destek Finans Faktoring A.Ş."),
]
SQL_RESULT = {
    "columns": ["ticker", "offering_size_try"],
    "rows": [["BALSU", 4884460000.0], ["MOPAS", 2006550000.0]],
    "truncated": False,
}


def directory():
    return CompanyDirectory(COMPANIES)


def evidence(question="Compare the IPOs.", *results):
    ev = Evidence(question, directory())
    for r in results:
        ev.add_result(r)
    return ev


# --- directory ---------------------------------------------------------------------------


def test_directory_finds_companies_by_ticker_first_word_and_pair():
    d = directory()
    assert d.mentioned("Balsu'nun halka arzı") == {"BALSU"}
    assert d.mentioned("BALSU and Mopaş") == {"BALSU", "MOPAS"}
    assert d.mentioned("Destek Finans raised money") == {"DSTKF"}


def test_ordinary_word_and_lowercase_are_not_company_mentions():
    d = directory()
    assert d.mentioned("destek finans") == set()  # lower case: prose, not a name
    assert d.mentioned("Destek olmak için") == set()  # "Destek" alone is an ordinary word
    assert d.mentioned("balsu") == set()


def test_empty_directory_is_falsy_and_unreadable_db_gives_empty(tmp_path):
    assert not CompanyDirectory()
    assert not CompanyDirectory.from_db(tmp_path / "missing.db")


# --- invented names ----------------------------------------------------------------------


def test_invented_company_with_a_company_form_word_is_flagged():
    ev = evidence("List IPOs", SQL_RESULT)
    assert unsupported_names("The IPO of Xyzcorp Holding was large.", ev) == ["Xyzcorp"]
    assert unsupported_names("Aracı kurum: Alnus Yatırım Menkul Değerler A.Ş.", ev) == ["Alnus"]


def test_invented_name_after_a_cue_word_is_flagged():
    ev = evidence("List IPOs", SQL_RESULT)
    assert unsupported_names("The underwriter Zetafin led it.", ev) == ["Zetafin"]
    assert unsupported_names("Underwriter was ZETAF.", ev) == ["ZETAF"]


def test_names_from_question_or_results_pass_with_turkish_suffixes():
    ev = evidence("Balsu'nun halka arzı? Alnus Holding'e bak.", SQL_RESULT)
    answer = "Balsu'nun ve MOPAS için; Mopaş'ın payı. Aracı Alnus Holding'dir."
    assert unsupported_names(answer, ev) == []


def test_known_companies_are_never_flagged_even_if_no_source_names_them():
    ev = evidence("What is the Balsu IPO size?", {"ticker": "BALSU"})
    # the model may have seen them in the tool descriptions
    assert unsupported_names("Companies: Mopaş Marketcilik Gıda Sanayi ve Ticaret A.Ş.", ev) == []


def test_ordinary_capitalised_words_labels_and_tables_are_not_flagged():
    ev = evidence("q", {"ticker": "BALSU"})
    answer = (
        "| Halka Arz Fiyatı | Kaynak |\n"
        "The offering closed in March in Türkiye, priced in TL under SPK rules.\n"
        "**Yeşil enerji yatırımları**: 5%. Offering Terms: NULL.\n"
        "- **Company Name:** Mopaş. Şirket Adı: Mopaş."
    )
    assert unsupported_names(answer, ev) == []


def test_known_blind_spot_bare_invented_name_is_not_caught():
    ev = evidence("q", {"ticker": "BALSU"})
    assert unsupported_names("Xyzcorp leads the market.", ev) == []
    assert unsupported_names("The IPO of Xyzcorp was large.", ev) == []


# --- wrong-company figures -----------------------------------------------------------------


def test_figure_given_to_the_wrong_company_is_flagged():
    ev = evidence("sizes?", SQL_RESULT)
    assert misattributed_numbers("Mopaş'ın halka arz büyüklüğü 4.884.460.000 TL.", ev) == [
        "4.884.460.000 (MOPAS)"
    ]


def test_figure_given_to_the_right_company_passes():
    ev = evidence("sizes?", SQL_RESULT)
    assert misattributed_numbers("Mopaş'ın halka arz büyüklüğü 2.006.550.000 TL.", ev) == []
    assert misattributed_numbers("BALSU raised 4,88 billion TRY.", ev) == []


def test_sentence_with_two_companies_or_none_is_skipped():
    ev = evidence("sizes?", SQL_RESULT)
    assert misattributed_numbers("Balsu ve Mopaş: 4.884.460.000 TL.", ev) == []
    assert misattributed_numbers("The size was 4.884.460.000 TL.", ev) == []


def test_each_sentence_is_judged_on_its_own():
    ev = evidence("sizes?", SQL_RESULT)
    answer = "Balsu raised 4.884.460.000 TRY.\nMopaş raised 4.884.460.000 TRY."
    assert misattributed_numbers(answer, ev) == ["4.884.460.000 (MOPAS)"]


def test_figure_not_tied_to_any_company_is_not_blamed():
    ev = evidence("sizes?", {"result": 6890000000.0}, SQL_RESULT)  # e.g. a calculator sum
    assert misattributed_numbers("Mopaş and Balsu sum: Balsu 6.890.000.000.", ev) == []


def test_figures_inherit_the_company_of_the_enclosing_object():
    info = {
        "ticker": "MOPAS",
        "ipo": {"offering_size_try": 2006550000},
        "fund_usage": [{"pct": 40}],
    }
    ev = evidence("q", SQL_RESULT, info)
    assert misattributed_numbers("Mopaş'ın payı 40%. Balsu 40%.", ev) == ["40 (BALSU)"]


def test_long_passage_text_is_not_scanned_for_company_names():
    passage = {"company": "BALSU", "text": "In the Mopaş sector, sales reached 33.333 units. " * 3}
    ev = evidence("q", passage)
    # the passage is filed under BALSU even though its text names Mopaş
    assert misattributed_numbers("Balsu sold 33.333 units.", ev) == []


def test_check_answer_reports_all_three_kinds():
    ev = evidence("sizes?", SQL_RESULT)
    issues = check_answer(
        "Mopaş'ın büyüklüğü 4.884.460.000, fiyat 17,5. Aracı Xyzcorp Holding'dir.", ev
    )
    assert issues.numbers == ["17,5"]
    assert issues.names == ["Xyzcorp"]
    assert issues.attributions == ["4.884.460.000 (MOPAS)"]
    assert "wrong company" in issues.describe() and issues


# --- inside the agent loop ----------------------------------------------------------------


class Scripted(LLMClient):
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    def generate(self, messages, tools=None, system=None):
        self.calls.append(list(messages))
        return self.responses.pop(0)


def say(text):
    return LLMResponse(text=text, usage=Usage(1, 1))


def call_tool():
    return LLMResponse(text="", tool_calls=(ToolCall("lookup", {}),), usage=Usage(1, 1))


def agent_run(responses):
    spec = ToolSpec("lookup", "d", {"type": "object", "properties": {}})
    registry = ToolRegistry([Tool(spec, lambda: SQL_RESULT)], directory())
    client = Scripted(responses)
    return run_agent("Balsu ve Mopaş?", client, registry, grounding_guard=True), client


def test_loop_corrects_a_wrong_company_figure():
    out, client = agent_run(
        [call_tool(), say("Mopaş: 4.884.460.000 TL."), say("Mopaş: 2.006.550.000 TL.")]
    )
    assert out.grounding == "corrected" and out.answer == "Mopaş: 2.006.550.000 TL."
    assert out.flagged_attributions == ["4.884.460.000 (MOPAS)"]
    notice = client.calls[2][-1].text
    assert "wrong company" in notice and "4.884.460.000 (MOPAS)" in notice


def test_loop_blocks_when_an_invented_name_persists():
    out, _ = agent_run([call_tool(), say("Led by Xyzcorp Holding."), say("Still Xyzcorp Holding.")])
    assert out.grounding == "blocked" and out.answer == GROUNDING_FALLBACK
    assert out.flagged_names == ["Xyzcorp"]


def test_loop_without_a_directory_still_checks_numbers_and_names():
    spec = ToolSpec("lookup", "d", {"type": "object", "properties": {}})
    registry = ToolRegistry([Tool(spec, lambda: SQL_RESULT)])  # no directory
    client = Scripted([call_tool(), say("It was 4.884.460.000 TL.")])
    out = run_agent("sizes?", client, registry, grounding_guard=True)
    assert out.grounding == "ok"


def test_date_written_in_words_is_backed_by_numeric_date_in_source():
    # dh-18: the source says 31.12.2021, the answer says "December 31, 2021" (live run: blocked)
    source = "Toplam 2.972 (31.12.2021) 3.319 (30.09.2024)"
    answer = "It grew from 2,972 on December 31, 2021 to 3,319 on September 30, 2024."
    assert ungrounded_numbers(answer, [source]) == []
    ev = Evidence("Mopaş headcount growth?")
    ev.add_result({"text": source})
    assert not check_answer(answer, ev)


def test_date_parts_do_not_back_a_date_that_is_not_in_the_source():
    source = "Toplam 2.972 (31.12.2021)"
    assert ungrounded_numbers("Reported on 15 March 2021.", [source]) == ["15"]


def test_date_parts_ignore_impossible_dates():
    from kap_agent.numbers import date_parts

    assert date_parts("1.234.2021") == set()
    assert date_parts("31.12.2021 and 2024-09-30") == {31.0, 12.0, 2021.0, 2024.0, 9.0, 30.0}
