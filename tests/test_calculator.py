import pytest

from kap_agent.llm.base import ToolCall
from kap_agent.tools.base import ToolError, ToolRegistry
from kap_agent.tools.calculator import evaluate, make_calculate_tool


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("2 + 3 * 4", 14),
        ("(2 + 3) * 4", 20),
        ("-5 + 2", -3),
        ("2 ** 10", 1024),
        ("7 // 2", 3),
        ("7 % 4", 3),
        ("10 / 4", 2.5),
        ("35/100*1200000000", 420000000),
        ("round(2.6789, 2)", 2.68),
        ("max(1, 5, 3) - min(4, 2)", 3),
        ("abs(-3.5)", 3.5),
    ],
)
def test_arithmetic(expression, expected):
    assert evaluate(expression) == expected


def test_float_noise_is_hidden():
    assert evaluate("0.1 + 0.2") == 0.3


@pytest.mark.parametrize(
    "expression",
    [
        "__import__('os').system('echo hi')",
        "().__class__",
        "open('secret.txt')",
        "x + 1",
        "lambda: 1",
        "[1, 2][0]",
        "'abc'",
        "True + 1",
        "1 if 1 else 2",
        "abs(x=1)",
        "pow(2, 3)",  # not in the whitelist
    ],
)
def test_anything_that_is_not_plain_arithmetic_is_rejected(expression):
    with pytest.raises(ToolError):
        evaluate(expression)


@pytest.mark.parametrize("expression", ["25%", "2 +", "", "1 2"])
def test_malformed_or_localised_numbers_get_a_helpful_message(expression):
    with pytest.raises(ToolError, match="Not a valid arithmetic expression"):
        evaluate(expression)


def test_turkish_style_number_gets_a_hint_about_commas():
    with pytest.raises(ToolError, match="Commas are not allowed"):
        evaluate("1.234,5 * 2")


def test_division_by_zero():
    with pytest.raises(ToolError, match="Division by zero"):
        evaluate("1 / 0")


@pytest.mark.parametrize("expression", ["9 ** 9 ** 9", "2 ** 101", "(10 ** 100) ** 10"])
def test_resource_exhaustion_is_blocked(expression):
    with pytest.raises(ToolError):
        evaluate(expression)


def test_very_long_expression_is_rejected():
    with pytest.raises(ToolError, match="too long"):
        evaluate("1+" * 150 + "1")


def test_works_through_the_registry():
    registry = ToolRegistry([make_calculate_tool()])
    ok = registry.execute(ToolCall("calculate", {"expression": "4884460000 * 25 / 100"}))
    assert ok.content == {"expression": "4884460000 * 25 / 100", "result": 1221115000}
    bad = registry.execute(ToolCall("calculate", {"expression": "__import__('os')"}))
    assert bad.is_error


@pytest.mark.parametrize("expression", ["1e999", "0*1e999", "1e999 - 1e999", "abs(1e999)"])
def test_non_finite_numbers_are_rejected(expression):
    with pytest.raises(ToolError):
        evaluate(expression)
