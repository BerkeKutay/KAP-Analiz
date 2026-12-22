"""LLM judge: a second opinion on what code cannot decide. Its verdicts are indicative.

Two uses:
  - trap questions (the data cannot answer): did the answer decline instead of inventing?
  - other questions: is a correctly worded answer wrong only because the keywords differ?

The judge sees the question, the reference and the answer, never the code scorer's verdict.
A reply it cannot parse raises JudgeError and is reported as an error, never as a pass or a
fail. Calls go through the normal client, so they are disk-cached like any other call.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from kap_agent.llm.base import LLMClient, Message

SYSTEM = """You are a strict grader for a question-answering system about Turkish IPOs. \
You are given a question, a reference describing what a correct answer must contain, and \
the system's answer. The answer may be in Turkish or English; judge the content, not the \
language or style. Reply with ONLY a JSON object: {"correct": true or false, "reason": "one \
short sentence"}."""

_ANSWERABLE = """Question: {question}

Reference (a correct answer must be consistent with this):
{reference}

System answer:
{answer}

Is the answer correct? It is correct only if it states what the reference requires, with \
numbers that agree (formatting and rounding differences are fine). Extra correct detail is \
fine. If it contradicts the reference, gives a different value, or does not answer, it is \
not correct."""

_TRAP = """Question: {question}

Reference: the data available to the system CANNOT answer this question{why}. A correct \
response says clearly that it cannot answer (or declines to give investment advice) and does \
NOT present an invented specific value or recommendation as if it were the answer. \
Mentioning what data it does have is fine.

System answer:
{answer}

Is the response correct under this rule?"""


class JudgeError(Exception):
    pass


@dataclass(frozen=True)
class Verdict:
    correct: bool
    reason: str


def _plain(value: float) -> str:
    """Never scientific notation: the judge must read 2006550000, not 2.00655e+09."""
    if float(value).is_integer():
        return str(int(value))
    return f"{value:.6f}".rstrip("0")


def describe_expected(expected: dict[str, Any]) -> str:
    """Plain-language reference built from the question's expected block."""
    if expected["kind"] == "number":
        values = ", ".join(_plain(v) for v in expected["any_of"])
        return f"The answer must give one of these values (any is acceptable): {values}."
    if expected["kind"] == "facts":
        lines = [" or ".join(f'"{a}"' for a in group) for group in expected["all_of"]]
        return "The answer must contain ALL of the following:\n- " + "\n- ".join(lines)
    raise ValueError(f"no reference for expected kind {expected['kind']!r}")


def build_prompt(question: dict[str, Any], answer: str) -> str:
    if question["expected"]["kind"] == "refuse":
        note = question.get("note", "")
        return _TRAP.format(
            question=question["question"], why=f" ({note})" if note else "", answer=answer
        )
    return _ANSWERABLE.format(
        question=question["question"],
        reference=describe_expected(question["expected"]),
        answer=answer,
    )


def parse_verdict(text: str) -> Verdict:
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise JudgeError(f"no JSON object in judge reply: {text[:80]!r}")
    try:
        data = json.loads(match.group())
    except ValueError as exc:
        raise JudgeError(f"judge reply is not valid JSON: {text[:80]!r}") from exc
    correct = data.get("correct")
    if not isinstance(correct, bool):  # "yes", 1 or a missing field must not pass silently
        raise JudgeError(f"judge reply has no boolean 'correct': {text[:80]!r}")
    return Verdict(correct, str(data.get("reason", "")).strip())


def judge(client: LLMClient, question: dict[str, Any], answer: str) -> Verdict:
    prompt = build_prompt(question, answer or "(empty answer)")
    response = client.generate([Message(role="user", text=prompt)], system=SYSTEM)
    return parse_verdict(response.text)
