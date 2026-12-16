from kap_agent.llm.base import LLMResponse, Message, ToolCall, ToolSpec, Usage
from kap_agent.llm.cache import ResponseCache, make_cache_key

MSGS = [Message(role="user", text="hi")]
TOOL = ToolSpec("t", "a tool", {"type": "object", "properties": {}})
RESP = LLMResponse(
    text="hello",
    tool_calls=(ToolCall("t", {"x": 1}),),
    usage=Usage(input_tokens=5, output_tokens=2),
)


def test_key_is_stable():
    assert make_cache_key("m", MSGS, [TOOL], "sys") == make_cache_key("m", MSGS, [TOOL], "sys")


def test_key_changes_with_each_input():
    base = make_cache_key("m", MSGS, [TOOL], "sys")
    assert make_cache_key("other", MSGS, [TOOL], "sys") != base
    assert make_cache_key("m", [Message(role="user", text="yo")], [TOOL], "sys") != base
    assert make_cache_key("m", MSGS, None, "sys") != base
    assert make_cache_key("m", MSGS, [TOOL], "other") != base


def test_key_ignores_dict_ordering_in_schemas():
    a = ToolSpec("t", "d", {"a": 1, "b": 2})
    b = ToolSpec("t", "d", {"b": 2, "a": 1})
    assert make_cache_key("m", MSGS, [a]) == make_cache_key("m", MSGS, [b])


def test_miss_then_hit(tmp_path):
    cache = ResponseCache(tmp_path)
    assert cache.get("k") is None
    cache.put("k", RESP)
    assert cache.get("k") == RESP


def test_cache_survives_a_new_instance(tmp_path):
    ResponseCache(tmp_path).put("k", RESP)
    assert ResponseCache(tmp_path).get("k") == RESP


def test_corrupt_entry_is_a_miss(tmp_path):
    (tmp_path / "k.json").write_text("{not json")
    assert ResponseCache(tmp_path).get("k") is None


def test_disabled_cache_never_stores_or_returns(tmp_path):
    cache = ResponseCache(tmp_path / "c", enabled=False)
    cache.put("k", RESP)
    assert cache.get("k") is None
    assert not (tmp_path / "c").exists()
