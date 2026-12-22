"""The agent loop: ask the model, run the tools it requests, feed results back, repeat.

This is the whole "agent": plain Python, no framework. The model never executes anything;
it only asks for tool calls, and this loop decides what actually runs.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from kap_agent.agent.prompts import (
    GROUNDING_FALLBACK,
    GROUNDING_NOTICE,
    STEP_LIMIT_NOTICE,
    SYSTEM_PROMPT,
)
from kap_agent.grounding import Evidence, Issues, check_answer
from kap_agent.llm.base import LLMClient, Message, ToolResult
from kap_agent.tools.base import ToolRegistry

logger = logging.getLogger(__name__)

DEFAULT_MAX_STEPS = 8
MAX_RESULT_CHARS = 6000  # a tool result longer than this is cut before the model sees it
SUMMARY_CHARS = 140
EMPTY_ANSWER = "I could not produce an answer."


@dataclass(frozen=True)
class Step:
    """One executed tool call, as recorded in the trace."""

    index: int  # 1-based, over the whole run
    tool: str
    args: dict[str, Any]
    duration_ms: float
    is_error: bool
    result_summary: str
    result: Any = None  # the full structured tool output (for UI source cards and traces)


@dataclass
class AgentResult:
    answer: str
    steps: list[Step] = field(default_factory=list)
    llm_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    finished: bool = True  # False when the step limit forced the answer
    # Runtime grounding guard: "off", "ok" (nothing flagged), "corrected" (one correction turn
    # removed unsupported details) or "blocked" (still unsupported, answer replaced).
    grounding: str = "off"
    flagged_numbers: list[str] = field(default_factory=list)  # figures in no source
    flagged_names: list[str] = field(default_factory=list)  # names in no source
    flagged_attributions: list[str] = field(default_factory=list)  # figure of another company


def _as_text(content: Any) -> str:
    return content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)


def _limit(content: Any, max_chars: int) -> Any:
    """Keep context small: oversized results are replaced by a truncated text preview."""
    text = _as_text(content)
    if len(text) <= max_chars:
        return content
    return f"{text[:max_chars]} ...[truncated: {len(text) - max_chars} more characters]"


def _summary(content: Any) -> str:
    text = _as_text(content)
    return text if len(text) <= SUMMARY_CHARS else text[:SUMMARY_CHARS] + "..."


def run_agent(
    question: str,
    client: LLMClient,
    registry: ToolRegistry,
    *,
    system: str = SYSTEM_PROMPT,
    max_steps: int = DEFAULT_MAX_STEPS,
    max_result_chars: int = MAX_RESULT_CHARS,
    clock: Callable[[], float] = time.perf_counter,
    grounding_guard: bool = False,
) -> AgentResult:
    """Answer one question. LLM errors (quota, network) propagate to the caller.

    With `grounding_guard`, a final answer is accepted only if every figure in it appears in
    the question or in a tool result the model was shown, every name it uses appears there
    too, and no figure is given to a company other than the one the sources tie it to.
    Otherwise the model gets one correction turn (it may call tools); if the answer is still
    unsupported it is
    replaced by a plain "could not verify" message. This is enforced here, in code, because
    asking the model not to invent figures (a prompt rule) was measured to be unreliable.
    """
    messages = [Message(role="user", text=question)]
    evidence = Evidence(question, registry.companies)  # what a figure or name may come from
    corrected = False
    tools = registry.specs()
    result = AgentResult(answer="")

    def ask(with_tools: bool):
        response = client.generate(messages, tools=tools if with_tools else None, system=system)
        result.llm_calls += 1
        result.input_tokens += response.usage.input_tokens
        result.output_tokens += response.usage.output_tokens
        return response

    def check(answer: str) -> Issues:
        return check_answer(answer, evidence) if grounding_guard else Issues()

    def note(issues: Issues) -> None:
        result.flagged_numbers = sorted(set(result.flagged_numbers) | set(issues.numbers))
        result.flagged_names = sorted(set(result.flagged_names) | set(issues.names))
        result.flagged_attributions = sorted(
            set(result.flagged_attributions) | set(issues.attributions)
        )

    if grounding_guard:
        result.grounding = "ok"

    for _ in range(max_steps):
        response = ask(with_tools=True)
        if not response.tool_calls:
            answer = response.text.strip() or EMPTY_ANSWER
            issues = check(answer)
            if not issues:
                result.answer = answer
                return result
            note(issues)
            if corrected:  # the correction did not help: do not show unsupported figures
                result.answer, result.grounding = GROUNDING_FALLBACK, "blocked"
                return result
            corrected, result.grounding = True, "corrected"
            logger.info("Grounding guard: %s", issues.describe())
            messages.append(Message(role="assistant", text=response.text))
            messages.append(
                Message(role="user", text=GROUNDING_NOTICE.format(issues=issues.describe()))
            )
            continue

        # The assistant turn goes into history exactly as received (tool calls carry the
        # provider's opaque data that must be echoed back).
        messages.append(
            Message(role="assistant", text=response.text, tool_calls=response.tool_calls)
        )
        tool_results = []
        for call in response.tool_calls:
            started = clock()
            outcome = registry.execute(call)  # never raises: errors come back as data
            duration_ms = (clock() - started) * 1000
            result.steps.append(
                Step(
                    index=len(result.steps) + 1,
                    tool=call.name,
                    args=dict(call.args),
                    duration_ms=round(duration_ms, 1),
                    is_error=outcome.is_error,
                    result_summary=_summary(outcome.content),
                    result=outcome.content,
                )
            )
            shown = _limit(outcome.content, max_result_chars)
            if not outcome.is_error:
                evidence.add_result(shown)  # only what the model was actually shown counts
            tool_results.append(ToolResult(outcome.name, shown, outcome.is_error))
        # One "tool" message holds the results of every call from that assistant turn.
        messages.append(Message(role="tool", tool_results=tuple(tool_results)))

    # Out of steps: ask once more WITHOUT tools so the user still gets an honest answer.
    logger.warning("Agent hit the step limit (%d); forcing a final answer", max_steps)
    messages.append(Message(role="user", text=STEP_LIMIT_NOTICE))
    result.answer = ask(with_tools=False).text.strip() or EMPTY_ANSWER
    result.finished = False
    if grounding_guard and (issues := check(result.answer)):
        note(issues)
        result.answer, result.grounding = GROUNDING_FALLBACK, "blocked"
    return result
