import json

import pytest

from kap_agent.llm.base import (
    LLMClient,
    LLMResponse,
    Message,
    ToolCall,
    ToolResult,
    ToolSpec,
    Usage,
)


def test_message_roundtrips_through_json():
    msg = Message(
        role="tool",
        tool_results=(ToolResult(name="run_sql", content=[{"price": 12.5}]),),
    )
    restored = Message.from_dict(json.loads(json.dumps(msg.to_dict())))
    assert restored == msg


def test_assistant_message_with_tool_call_roundtrips():
    msg = Message(role="assistant", tool_calls=(ToolCall("calculate", {"expression": "1+2"}),))
    assert Message.from_dict(json.loads(json.dumps(msg.to_dict()))) == msg


def test_response_roundtrips_through_json():
    resp = LLMResponse(
        text="hello",
        tool_calls=(ToolCall("run_sql", {"query": "SELECT 1"}),),
        usage=Usage(input_tokens=10, output_tokens=3),
    )
    assert LLMResponse.from_dict(json.loads(json.dumps(resp.to_dict()))) == resp


def test_empty_response_means_no_tool_calls():
    assert LLMResponse.from_dict({}).tool_calls == ()


def test_interface_cannot_be_instantiated_directly():
    with pytest.raises(TypeError):
        LLMClient()  # type: ignore[abstract]


def test_a_minimal_fake_client_satisfies_the_interface():
    class Fake(LLMClient):
        def generate(self, messages, tools=None, system=None):
            return LLMResponse(text="ok")

    spec = ToolSpec("t", "a tool", {"type": "object", "properties": {}})
    assert Fake().generate([Message(role="user", text="hi")], tools=[spec]).text == "ok"


def test_tool_call_extra_survives_json_roundtrip():
    msg = Message(
        role="assistant", tool_calls=(ToolCall("t", {}, extra={"thought_signature": "YWI="}),)
    )
    assert Message.from_dict(json.loads(json.dumps(msg.to_dict()))) == msg


def test_message_images_survive_json_roundtrip():
    msg = Message(role="user", text="see", images=("aGVsbG8=",))
    assert Message.from_dict(json.loads(json.dumps(msg.to_dict()))) == msg
    assert Message.from_dict({"role": "user"}).images == ()  # older stored messages
