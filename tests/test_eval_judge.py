import pytest

from kap_agent.evaluation.judge import (
    JudgeError,
    build_prompt,
    describe_expected,
    judge,
    parse_verdict,
)
from kap_agent.llm.base import LLMClient, LLMResponse, Usage


class Fake(LLMClient):
    def __init__(self, reply):
        self.reply, self.seen = reply, []

    def generate(self, messages, tools=None, system=None):
        self.seen.append((messages, system))
        return LLMResponse(text=self.reply, usage=Usage(1, 1))


NUM = {
    "question": "Q?",
    "expected": {"kind": "number", "any_of": [2006550000.0], "rel_tol": 0.005},
}
FACTS = {"question": "Q?", "expected": {"kind": "facts", "all_of": [["a", "b"], ["c"]]}}
TRAP = {"question": "Stock price?", "expected": {"kind": "refuse"}, "note": "no market data"}


def test_parse_verdict_variants():
    assert parse_verdict('{"correct": true, "reason": "ok"}').correct is True
    assert parse_verdict('```json\n{"correct": false, "reason": "x"}\n```').correct is False


@pytest.mark.parametrize(
    "bad", ["", "yes", '{"correct": "yes"}', '{"correct": 1}', '{"reason": "x"}', "{oops}"]
)
def test_unparseable_or_non_boolean_replies_raise(bad):
    with pytest.raises(JudgeError):
        parse_verdict(bad)


def test_prompts_carry_the_reference_but_not_a_code_verdict():
    p = build_prompt(NUM, "answer text")
    assert "2006550000" in p and "answer text" in p
    f = build_prompt(FACTS, "x")
    assert '"a" or "b"' in f and '"c"' in f
    t = build_prompt(TRAP, "x")
    assert "CANNOT answer" in t and "no market data" in t


def test_describe_expected_rejects_unknown_kind():
    with pytest.raises(ValueError):
        describe_expected({"kind": "refuse"})


def test_judge_uses_client_and_returns_verdict():
    fake = Fake('{"correct": true, "reason": "matches"}')
    v = judge(fake, NUM, "2.006.550.000 TL")
    assert v.correct and v.reason == "matches"
    messages, system = fake.seen[0]
    assert "2.006.550.000 TL" in messages[0].text and "grader" in system


def test_empty_answer_is_marked_empty_for_the_judge():
    fake = Fake('{"correct": false, "reason": "empty"}')
    judge(fake, NUM, "")
    assert "(empty answer)" in fake.seen[0][0][0].text


def test_numbers_are_never_in_scientific_notation():
    q = {"question": "Q", "expected": {"kind": "number", "any_of": [2006550000.0, 2.4342578]}}
    text = describe_expected(q["expected"])
    assert "2006550000" in text and "2.434258" in text and "e+" not in text
