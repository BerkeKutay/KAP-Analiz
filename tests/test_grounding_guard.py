from kap_agent.agent.loop import run_agent
from kap_agent.agent.prompts import GROUNDING_FALLBACK
from kap_agent.llm.base import LLMClient, LLMResponse, ToolCall, ToolSpec, Usage
from kap_agent.tools.base import Tool, ToolRegistry


class Scripted(LLMClient):
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def generate(self, messages, tools=None, system=None):
        self.calls.append(list(messages))
        return self.responses.pop(0)


def say(text):
    return LLMResponse(text=text, usage=Usage(1, 1))


def call(name, **args):
    return LLMResponse(text="", tool_calls=(ToolCall(name, args),), usage=Usage(1, 1))


def registry(payload):
    spec = ToolSpec("lookup", "d", {"type": "object", "properties": {}})
    return ToolRegistry([Tool(spec, lambda: payload)])


def run(responses, payload=None, guard=True, question="What is the price?", **kw):
    client = Scripted(responses)
    out = run_agent(question, client, registry(payload or {}), grounding_guard=guard, **kw)
    return out, client


def test_grounded_answer_passes_untouched():
    out, client = run([call("lookup"), say("The price is 17.57 TRY.")], {"price": 17.57})
    assert out.answer == "The price is 17.57 TRY." and out.grounding == "ok"
    assert out.flagged_numbers == [] and len(client.calls) == 2


def test_unsupported_figure_gets_one_correction_turn_then_passes():
    out, client = run([say("The price is 19.50 TRY."), say("I cannot give a price from the data.")])
    assert out.grounding == "corrected" and out.flagged_numbers == ["19.50"]
    assert out.answer == "I cannot give a price from the data."
    assert out.llm_calls == 2
    notice = client.calls[1][-1].text
    assert "19.50" in notice and client.calls[1][-1].role == "user"


def test_correction_may_use_a_tool_to_fetch_the_figure():
    out, _ = run(
        [say("It is 19.50 TRY."), call("lookup"), say("It is 17.57 TRY.")], {"price": 17.57}
    )
    assert out.grounding == "corrected" and out.answer == "It is 17.57 TRY."
    assert len(out.steps) == 1


def test_still_unsupported_after_correction_is_blocked():
    out, _ = run([say("It is 19.50 TRY."), say("Sorry, it is 19.60 TRY.")])
    assert out.grounding == "blocked" and out.answer == GROUNDING_FALLBACK
    assert "19.50" in out.flagged_numbers and "19.60" in out.flagged_numbers
    assert "19.60" not in out.answer


def test_guard_off_changes_nothing():
    out, client = run([say("It is 19.50 TRY.")], guard=False)
    assert out.answer == "It is 19.50 TRY." and out.grounding == "off"
    assert len(client.calls) == 1


def test_figures_from_the_question_are_allowed():
    out, _ = run([say("You asked about 2030, I have no data.")], question="What about 2030?")
    assert out.grounding == "ok"


def test_only_what_the_model_was_shown_counts():
    # the tool returned a long result; the figure sits in the part cut before the model saw it
    payload = {"filler": "x" * 200, "price": 17.57}
    out, _ = run(
        [call("lookup"), say("It is 17.57 TRY."), say("I could not see a price.")],
        payload,
        max_result_chars=100,
    )
    assert out.grounding == "corrected" and out.flagged_numbers == ["17.57"]


def test_step_limit_answer_is_checked_too():
    out, _ = run([call("lookup"), say("Final: 19.50 TRY")], {"price": 17.57}, max_steps=1)
    assert out.finished is False and out.grounding == "blocked"
