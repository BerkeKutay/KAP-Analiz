from kap_agent.llm.base import ToolCall, ToolSpec
from kap_agent.tools.base import Tool, ToolError, ToolRegistry

SCHEMA = {
    "type": "object",
    "properties": {
        "text": {"type": "string"},
        "count": {"type": "integer"},
        "ratio": {"type": "number"},
    },
    "required": ["text"],
}


def make_registry(func):
    return ToolRegistry([Tool(ToolSpec("echo", "echo tool", SCHEMA), func)])


def run(registry, **args):
    return registry.execute(ToolCall("echo", args))


def test_specs_are_exposed_for_the_model():
    assert [s.name for s in make_registry(lambda **kw: kw).specs()] == ["echo"]


def test_valid_call_runs_the_function():
    result = run(make_registry(lambda text, count=1: text * count), text="ab", count=2)
    assert (result.content, result.is_error) == ("abab", False)


def test_unknown_tool_is_an_error_result_that_lists_alternatives():
    result = make_registry(lambda **kw: kw).execute(ToolCall("nope", {}))
    assert result.is_error and "echo" in result.content


def test_missing_required_argument():
    result = run(make_registry(lambda **kw: kw))
    assert result.is_error and "text" in result.content


def test_unexpected_argument():
    result = run(make_registry(lambda **kw: kw), text="a", bogus=1)
    assert result.is_error and "bogus" in result.content


def test_wrong_type():
    result = run(make_registry(lambda **kw: kw), text=123)
    assert result.is_error and "'text' must be of type string" in result.content


def test_bool_is_not_accepted_as_a_number():
    assert run(make_registry(lambda **kw: kw), text="a", count=True).is_error


def test_float_that_is_whole_is_accepted_as_integer():
    result = run(make_registry(lambda text, count: count), text="a", count=5.0)
    assert result.content == 5 and isinstance(result.content, int)


def test_fractional_float_is_rejected_as_integer():
    assert run(make_registry(lambda **kw: kw), text="a", count=5.5).is_error


def test_null_optional_argument_counts_as_not_given():
    result = run(make_registry(lambda text, count=7: count), text="a", count=None)
    assert result.content == 7


def test_tool_error_message_goes_back_to_the_model():
    def boom(text):
        raise ToolError("try a different company name")

    result = run(make_registry(boom), text="a")
    assert result.is_error and result.content == "try a different company name"


def test_unexpected_exception_does_not_crash_and_does_not_leak_details():
    def boom(text):
        raise ZeroDivisionError("secret internal detail")

    result = run(make_registry(boom), text="a")
    assert result.is_error
    assert "ZeroDivisionError" in result.content and "secret" not in result.content
