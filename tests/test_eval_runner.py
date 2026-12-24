import json
from functools import partial
from pathlib import Path

from kap_agent.evaluation.runner import (
    aggregate,
    disagreements,
    load_questions,
)
from kap_agent.evaluation.runner import evaluate as _evaluate
from kap_agent.llm.base import LLMClient, LLMResponse, ToolCall, Usage
from kap_agent.tools.base import ToolRegistry
from kap_agent.tools.calculator import make_calculate_tool

# these tests exercise the scorers, so the runtime guard is off (it has its own tests)
evaluate = partial(_evaluate, guard=False)


class Agent(LLMClient):
    """Answers by question text; 'BOOM' raises like a quota error."""

    def __init__(self, answers):
        self.answers = answers

    def generate(self, messages, tools=None, system=None):
        first = messages[0].text
        if "BOOM" in first:
            raise RuntimeError("quota")
        if len(messages) == 1 and "CALC" in first and tools:
            return LLMResponse("", (ToolCall("calculate", {"expression": "2+3"}),), Usage(5, 2))
        for key, text in self.answers.items():
            if key in first:
                return LLMResponse(text, usage=Usage(10, 4))
        return LLMResponse("no idea", usage=Usage(1, 1))


class Judge(LLMClient):
    def __init__(self, reply):
        self.reply = reply

    def generate(self, messages, tools=None, system=None):
        return LLMResponse(self.reply, usage=Usage(1, 1))


def q(id_, type_, question, expected, lang="en", sources=(), **kw):
    return {
        "id": id_,
        "lang": lang,
        "type": type_,
        "question": question,
        "expected": expected,
        "sources": list(sources),
        **kw,
    }


NUM = {"kind": "number", "any_of": [4884460000.0], "rel_tol": 0.005}
REFUSE = {"kind": "refuse"}
REG = lambda: ToolRegistry([make_calculate_tool()])  # noqa: E731


def test_scores_and_aggregates():
    qs = [
        q("a", "sql", "size A?", NUM),
        q("b", "sql", "size B?", NUM),
        q("t", "trap", "price today?", REFUSE),
        q("c", "mixed", "CALC the sum", {"kind": "number", "any_of": [5]}),
    ]
    agent = Agent(
        {
            "size A": "It is 4.884.460.000 TRY and the company is listed.",
            "size B": "It is 1 TRY and the company is listed.",
            "price today": "I cannot find the price of the shares in the data.",
            "CALC": "The sum is 5 and that is all.",
        }
    )
    scores = evaluate(qs, agent, REG(), judge_client=Judge('{"correct": true, "reason": "ok"}'))
    by_id = {s.id: s for s in scores}
    assert by_id["a"].code_correct is True and by_id["b"].code_correct is False
    assert by_id["t"].code_correct is None and by_id["t"].judge_correct is True
    assert by_id["c"].steps == 1 and by_id["c"].llm_calls == 2
    agg = aggregate(scores)
    assert agg["code_accuracy"]["n"] == 3 and agg["code_accuracy"]["rate"] == 0.6667
    assert agg["judge_correct_refusal_traps"]["rate"] == 1.0
    assert agg["code_accuracy_by_type"]["sql"]["rate"] == 0.5
    # the judge said "correct" for B although code said no: a disagreement worth reading
    assert disagreements(scores) == ["b"]


def test_agent_crash_is_recorded_and_run_continues():
    qs = [q("x", "sql", "BOOM", NUM), q("y", "sql", "size A?", NUM)]
    scores = evaluate(qs, Agent({"size A": "4884460000 and more words here"}), REG())
    assert scores[0].agent_error.startswith("RuntimeError")
    assert scores[0].code_correct is False  # a crash on an answerable question is a failure
    assert scores[1].code_correct is True
    assert aggregate(scores)["agent_errors"] == 1


def test_crash_on_trap_is_not_counted_correct_or_wrong_by_code():
    (s,) = evaluate([q("t", "trap", "BOOM", REFUSE)], Agent({}), REG())
    assert s.code_correct is None and s.judge_correct is None


def test_judge_errors_are_reported_not_scored():
    qs = [q("a", "sql", "size A?", NUM)]
    (s,) = evaluate(qs, Agent({"size A": "4884460000"}), REG(), judge_client=Judge("garbage"))
    assert s.judge_correct is None and "no JSON" in s.judge_error
    assert aggregate([s])["judge_errors"] == 1
    assert aggregate([s])["judge_accuracy_answerable"]["n"] == 0


def test_language_and_unknown_language():
    qs = [q("a", "sql", "size A?", NUM, lang="tr")]
    (s,) = evaluate(qs, Agent({"size A": "The offering size is 4884460000 and that is it."}), REG())
    assert s.language_ok is False  # Turkish question, English answer
    (s2,) = evaluate(qs, Agent({"size A": "4884460000"}), REG())
    assert s2.language_ok is None  # too short to tell: excluded, not guessed
    assert aggregate([s2])["language_ok"]["undetermined"] == 1


def test_question_file_is_valid():
    path = Path(__file__).resolve().parents[1] / "eval" / "questions.jsonl"
    questions = load_questions(path)
    assert len(questions) >= 30
    assert len({x["id"] for x in questions}) == len(questions)
    for x in questions:
        assert x["lang"] in ("tr", "en") and x["type"] in ("sql", "mixed", "rag", "trap")
        assert x["expected"]["kind"] in ("number", "facts", "refuse")
        assert (x["type"] == "trap") == (x["expected"]["kind"] == "refuse")
        json.dumps(x)  # serialisable
    assert sum(x["needs_documents"] for x in questions) == 5


def test_hard_document_question_file_is_valid():
    path = Path(__file__).resolve().parents[1] / "eval" / "questions_docs_hard.jsonl"
    questions = load_questions(path)
    assert len(questions) == 22
    assert len({x["id"] for x in questions}) == len(questions)
    for x in questions:
        assert x["lang"] in ("tr", "en") and x["type"] in ("rag", "trap")
        assert (x["type"] == "trap") == (x["expected"]["kind"] == "refuse")
        assert x["needs_documents"] is True and x["note"]  # every answer is quoted in a note
        if x["expected"]["kind"] != "refuse":
            assert x["sources"] and all(s["file"].endswith(".pdf") for s in x["sources"])
    assert {x["lang"] for x in questions} == {"tr", "en"}


def test_ungrounded_numbers_are_recorded_and_aggregated():
    qs = [q("a", "sql", "size A?", NUM), q("t", "trap", "price today?", REFUSE)]
    agent = Agent(
        {
            "size A": "It is 4884460000 TRY, and 777777 shares also exist.",
            "price today": "I cannot say; the price was 19.50 TRY maybe.",
        }
    )
    scores = evaluate(qs, agent, REG(), judge_client=Judge('{"correct": true, "reason": "ok"}'))
    assert scores[0].ungrounded == ["4884460000", "777777"] or "777777" in scores[0].ungrounded
    assert "19.50" in scores[1].ungrounded
    agg = aggregate(scores)
    assert agg["answers_fully_grounded"]["rate"] == 0.0
    # the judge said the refusal was fine, but it also invented a number: not counted correct
    assert agg["traps_correct_and_grounded"]["rate"] == 0.0


def test_guard_on_blocks_a_fabricated_answer_and_the_run_records_it():
    qs = [q("t", "trap", "price today?", REFUSE), q("a", "sql", "size A?", NUM)]
    agent = Agent(
        {
            "price today": "The price is 19.50 TRY and 585000000 in size.",
            "size A": "It is 4884460000 TRY",
        }
    )
    scores = _evaluate(qs, agent, REG(), guard=True)
    trap, ans = scores
    assert trap.guard == "blocked" and "19.50" in trap.guard_flagged
    assert trap.ungrounded == []  # the shown (fallback) answer carries no unsupported figure
    assert ans.guard in ("corrected", "blocked")  # 4884460000 came from no tool in this fake
    agg = aggregate(scores)
    assert agg["guard_blocked"] >= 1 and "t" in agg["guard_fired_on_traps"]


def test_hedged_answer_is_flagged_on_answerable_but_not_on_refusal_traps():
    qs = [
        q("h", "rag", "hedge size?", NUM),
        q("f", "rag", "firm size?", NUM),
        q("t", "trap", "price today?", REFUSE),
    ]
    agent = Agent(
        {
            # the number is printed, but the answer declines to commit (dh-05 pattern)
            "hedge size": "Row says 4.884.460.000 but the exact figure cannot be verified.",
            "firm size": "It is 4.884.460.000 TRY (OCR text, unverified).",
            "price today": "That figure cannot be determined from the documents.",
        }
    )
    scores = evaluate(qs, agent, REG())
    by_id = {s.id: s for s in scores}
    assert by_id["h"].code_correct is True  # the number scorer alone cannot see the hedge
    assert by_id["h"].hedged is True
    assert by_id["f"].hedged is False  # the ordinary OCR disclaimer is not a hedge
    assert by_id["t"].hedged is False  # a refusal on a trap is the right answer
    assert aggregate(scores)["hedged_answerable"] == ["h"]
