import pytest

from kap_agent.agent.loop import AgentResult, run_agent
from kap_agent.agent.prompts import STEP_LIMIT_NOTICE
from kap_agent.llm.base import LLMClient, LLMResponse, ToolCall, ToolSpec, Usage
from kap_agent.tools.base import Tool, ToolError, ToolRegistry


class ScriptedClient(LLMClient):
    """Returns pre-written responses in order and records what it was asked."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []  # (messages snapshot, tools, system)

    def generate(self, messages, tools=None, system=None):
        self.calls.append((list(messages), tools, system))
        return self.responses.pop(0)


def say(text, tokens=(1, 1)):
    return LLMResponse(text=text, usage=Usage(*tokens))


def ask_for(*calls, text=""):
    return LLMResponse(text=text, tool_calls=tuple(ToolCall(n, a) for n, a in calls))


def registry():
    def echo(value: str):
        return {"echo": value}

    def fail(value: str):
        raise ToolError("bad input, try 'ok'")

    def big(value: str):
        return {"data": "x" * 500}

    def tool(name, func):
        spec = ToolSpec(
            name,
            name,
            {"type": "object", "properties": {"value": {"type": "string"}}, "required": ["value"]},
        )
        return Tool(spec, func)

    return ToolRegistry([tool("echo", echo), tool("fail", fail), tool("big", big)])


def test_answers_directly_when_no_tool_is_needed():
    client = ScriptedClient([say("Merhaba")])
    r = run_agent("selam", client, registry())
    assert r.answer == "Merhaba" and r.finished and r.steps == [] and r.llm_calls == 1


def test_tool_result_is_fed_back_and_logged():
    client = ScriptedClient([ask_for(("echo", {"value": "a"})), say("done")])
    r = run_agent("q", client, registry())
    assert r.answer == "done"
    [step] = r.steps
    assert (step.index, step.tool, step.args, step.is_error) == (1, "echo", {"value": "a"}, False)
    assert "echo" in step.result_summary
    # second request: user question, assistant tool call, tool result
    history = client.calls[1][0]
    assert [m.role for m in history] == ["user", "assistant", "tool"]
    assert history[2].tool_results[0].content == {"echo": "a"}


def test_tools_and_system_prompt_are_sent_every_turn():
    client = ScriptedClient([ask_for(("echo", {"value": "a"})), say("ok")])
    run_agent("q", client, registry(), system="SYS")
    for _, tools, system in client.calls:
        assert {t.name for t in tools} == {"echo", "fail", "big"} and system == "SYS"


def test_tool_error_goes_back_to_the_model_which_can_retry():
    client = ScriptedClient(
        [ask_for(("fail", {"value": "x"})), ask_for(("echo", {"value": "ok"})), say("fixed")]
    )
    r = run_agent("q", client, registry())
    assert r.answer == "fixed"
    assert [s.is_error for s in r.steps] == [True, False]
    result = client.calls[1][0][-1].tool_results[0]
    assert result.is_error and "try 'ok'" in result.content


def test_unknown_tool_does_not_crash_the_loop():
    client = ScriptedClient([ask_for(("nope", {})), say("sorry")])
    r = run_agent("q", client, registry())
    assert r.answer == "sorry" and r.steps[0].is_error


def test_several_calls_in_one_turn_share_one_tool_message_in_order():
    client = ScriptedClient(
        [ask_for(("echo", {"value": "1"}), ("echo", {"value": "2"})), say("both")]
    )
    r = run_agent("q", client, registry())
    assert [s.index for s in r.steps] == [1, 2]
    tool_msg = client.calls[1][0][-1]
    assert [x.content["echo"] for x in tool_msg.tool_results] == ["1", "2"]
    assert len(client.calls[1][0][-2].tool_calls) == 2


def test_oversized_tool_result_is_truncated_for_the_model_only():
    client = ScriptedClient([ask_for(("big", {"value": "x"})), say("ok")])
    r = run_agent("q", client, registry(), max_result_chars=100)
    sent = client.calls[1][0][-1].tool_results[0].content
    assert isinstance(sent, str) and "truncated" in sent and len(sent) < 200
    assert len(r.steps[0].result_summary) < 200


def test_step_limit_forces_a_final_answer_without_tools():
    looping = [ask_for(("echo", {"value": "a"}))] * 3
    client = ScriptedClient([*looping, say("best effort")])
    r = run_agent("q", client, registry(), max_steps=3)
    assert r.answer == "best effort" and r.finished is False
    assert len(r.steps) == 3 and r.llm_calls == 4
    _, tools, _ = client.calls[-1]
    assert tools is None  # the model can no longer ask for tools
    assert client.calls[-1][0][-1].text == STEP_LIMIT_NOTICE


def test_usage_is_summed_over_all_calls():
    client = ScriptedClient(
        [
            LLMResponse(tool_calls=(ToolCall("echo", {"value": "a"}),), usage=Usage(10, 2)),
            say("done", tokens=(30, 5)),
        ]
    )
    r = run_agent("q", client, registry())
    assert (r.llm_calls, r.input_tokens, r.output_tokens) == (2, 40, 7)


def test_empty_model_answer_gets_a_fallback_text():
    assert run_agent("q", ScriptedClient([say("  ")]), registry()).answer


def test_llm_errors_propagate_to_the_caller():
    class Broken(LLMClient):
        def generate(self, messages, tools=None, system=None):
            raise RuntimeError("quota")

    with pytest.raises(RuntimeError):
        run_agent("q", Broken(), registry())


def test_step_durations_use_the_injected_clock():
    ticks = iter([0.0, 0.25])
    client = ScriptedClient([ask_for(("echo", {"value": "a"})), say("ok")])
    r = run_agent("q", client, registry(), clock=lambda: next(ticks))
    assert r.steps[0].duration_ms == 250.0


def test_result_type():
    assert isinstance(run_agent("q", ScriptedClient([say("a")]), registry()), AgentResult)
