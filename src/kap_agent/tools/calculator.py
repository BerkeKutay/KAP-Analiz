"""Safe arithmetic: expressions are parsed to an AST and only whitelisted nodes are evaluated.

There is deliberately no eval(): names, attributes, imports and unknown calls are rejected.
"""

from __future__ import annotations

import ast
import math
import operator
from typing import Any

from kap_agent.llm.base import ToolSpec
from kap_agent.tools.base import Tool, ToolError

MAX_EXPRESSION_LENGTH = 200
MAX_EXPONENT = 100
MAX_ABS_RESULT = 1e300

_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCTIONS = {"abs": abs, "round": round, "min": min, "max": max}

Number = int | float


def _eval(node: ast.AST) -> Number:
    if isinstance(node, ast.Constant):
        # bool is a subclass of int, so exclude it explicitly (True would become 1).
        if isinstance(node.value, bool) or not isinstance(node.value, int | float):
            raise ToolError("Only numbers are allowed in the expression.")
        if isinstance(node.value, float) and not math.isfinite(node.value):
            raise ToolError("Number is too large.")  # e.g. 1e999 parses to inf
        return node.value

    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        return _UNARY[type(node.op)](_eval(node.operand))

    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise ToolError(f"Exponent too large (max {MAX_EXPONENT}).")
        try:
            result = _BINARY[type(node.op)](left, right)
        except ZeroDivisionError:
            raise ToolError("Division by zero.") from None
        except OverflowError:
            raise ToolError("Result too large.") from None
        if isinstance(result, complex) or abs(result) > MAX_ABS_RESULT:
            raise ToolError("Result is not a normal number or is too large.")
        if isinstance(result, float) and not math.isfinite(result):
            raise ToolError("Result is not a normal number or is too large.")
        return result

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCTIONS or node.keywords:
            raise ToolError(f"Only these functions are allowed: {', '.join(_FUNCTIONS)}.")
        args = [_eval(a) for a in node.args]
        try:
            return _FUNCTIONS[node.func.id](*args)
        except (TypeError, ValueError) as exc:
            raise ToolError(f"Invalid call to {node.func.id}(): {exc}") from None

    if isinstance(node, ast.Tuple):  # "1.234,5" parses as a tuple: a Turkish-style number
        raise ToolError(
            "Commas are not allowed. Use '.' as the decimal separator and no thousands "
            "separators (write 1234.5, not 1.234,5)."
        )

    raise ToolError(f"Unsupported element in expression: {type(node).__name__}.")


def evaluate(expression: str) -> Number:
    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise ToolError(f"Expression too long (max {MAX_EXPRESSION_LENGTH} characters).")
    try:
        tree = ast.parse(expression.strip(), mode="eval")
    except SyntaxError:
        raise ToolError(
            "Not a valid arithmetic expression. Use plain numbers with '.' as the decimal "
            "separator, no thousands separators and no '%' sign (write 25/100 instead)."
        ) from None
    result = _eval(tree.body)
    # Hide float noise such as 0.1 + 0.2 = 0.30000000000000004.
    return round(result, 10) if isinstance(result, float) else result


def _calculate(expression: str) -> dict[str, Any]:
    return {"expression": expression, "result": evaluate(expression)}


def make_calculate_tool() -> Tool:
    spec = ToolSpec(
        name="calculate",
        description=(
            "Evaluate an arithmetic expression exactly. Use this for ALL arithmetic "
            "(sums, ratios, percentages, comparisons of amounts) instead of computing in your "
            "head. Supports + - * / // % **, parentheses and abs, round, min, max. "
            "Write numbers with '.' as the decimal separator, without thousands separators "
            "and without '%' (e.g. 35% of 1200000000 is 35/100*1200000000)."
        ),
        parameters={
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "e.g. (4884460000*25)/100"}
            },
            "required": ["expression"],
        },
    )
    return Tool(spec, _calculate)
