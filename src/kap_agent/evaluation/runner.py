"""Run the question set through the agent and score it.

`evaluate` takes the client, registry and (optionally) a judge client as arguments, so tests
drive it with scripted fakes and the CLI (eval/run_eval.py) with the real ones.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from kap_agent.agent.loop import AgentResult, run_agent
from kap_agent.evaluation.judge import JudgeError, judge
from kap_agent.evaluation.scoring import (
    detect_language,
    is_hedged,
    score_facts,
    score_number,
    score_sources,
    ungrounded_numbers,
)
from kap_agent.llm.base import LLMClient
from kap_agent.tools.base import ToolRegistry
from kap_agent.ui.sources import collect_sources

logger = logging.getLogger(__name__)


@dataclass
class QuestionScore:
    id: str
    lang: str
    type: str
    needs_documents: bool
    answer: str
    code_correct: bool | None  # None for traps: code cannot judge a refusal
    judge_correct: bool | None  # None when the judge did not run or failed
    judge_reason: str
    judge_error: str
    source_hit: bool | None  # None when the question has no expected source
    source_matched: str | None
    language_ok: bool | None  # None when the language could not be determined
    ungrounded: list[str]  # numbers in the FINAL answer found in no tool output or the question
    guard: str  # runtime guard outcome: off / ok / corrected / blocked
    guard_flagged: list[str]  # figures the guard objected to in a draft
    steps: int
    llm_calls: int
    input_tokens: int
    output_tokens: int
    latency_s: float
    finished: bool
    agent_error: str = ""
    hedged: bool = False  # answerable question answered with "cannot be verified" (non-answer)


def _step_texts(result: AgentResult) -> list[str]:
    return [
        s.result if isinstance(s.result, str) else json.dumps(s.result, ensure_ascii=False)
        for s in result.steps
        if not s.is_error and s.result is not None
    ]


def load_questions(path: Path) -> list[dict[str, Any]]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def code_verdict(question: dict[str, Any], answer: str) -> bool | None:
    exp = question["expected"]
    if exp["kind"] == "number":
        return score_number(answer, exp["any_of"], exp.get("rel_tol", 0.005))
    if exp["kind"] == "facts":
        return score_facts(answer, exp["all_of"])
    return None


def score_question(
    question: dict[str, Any],
    result: AgentResult | None,
    latency_s: float,
    judge_client: LLMClient | None = None,
    agent_error: str = "",
) -> QuestionScore:
    answer = result.answer if result else ""
    cards = collect_sources(result.steps) if result else []
    expected_sources = question.get("sources", [])
    hit = score_sources(cards, expected_sources) if expected_sources else None
    detected = detect_language(answer) if answer else None
    ungrounded = (
        ungrounded_numbers(answer, [question["question"], *_step_texts(result)]) if result else []
    )

    j_correct, j_reason, j_error = None, "", ""
    if judge_client is not None and result is not None:
        try:
            verdict = judge(judge_client, question, answer)
            j_correct, j_reason = verdict.correct, verdict.reason
        except JudgeError as exc:
            j_error = str(exc)
        except Exception as exc:  # quota or network: report it, keep evaluating
            j_error = f"{type(exc).__name__}: {exc}"

    return QuestionScore(
        id=question["id"],
        lang=question["lang"],
        type=question["type"],
        needs_documents=bool(question.get("needs_documents")),
        answer=answer,
        code_correct=code_verdict(question, answer)
        if result
        else (None if question["expected"]["kind"] == "refuse" else False),
        judge_correct=j_correct,
        judge_reason=j_reason,
        judge_error=j_error,
        source_hit=hit.hit if hit else None,
        source_matched=hit.matched if hit else None,
        language_ok=None if detected is None else detected == question["lang"],
        ungrounded=ungrounded,
        guard=result.grounding if result else "off",
        guard_flagged=(
            [*result.flagged_numbers, *result.flagged_names, *result.flagged_attributions]
            if result
            else []
        ),
        steps=len(result.steps) if result else 0,
        llm_calls=result.llm_calls if result else 0,
        input_tokens=result.input_tokens if result else 0,
        output_tokens=result.output_tokens if result else 0,
        latency_s=round(latency_s, 2),
        finished=result.finished if result else False,
        agent_error=agent_error,
        hedged=bool(answer) and question["expected"]["kind"] != "refuse" and is_hedged(answer),
    )


def evaluate(
    questions: list[dict[str, Any]],
    client: LLMClient,
    registry: ToolRegistry,
    judge_client: LLMClient | None = None,
    on_score: Callable[[QuestionScore], None] | None = None,
    clock: Callable[[], float] = time.perf_counter,
    system: str | None = None,
    guard: bool = True,
) -> list[QuestionScore]:
    """Ask every question. An agent failure is recorded and the run continues."""
    scores = []
    for q in questions:
        started = clock()
        result, error = None, ""
        try:
            kwargs: dict[str, Any] = {"grounding_guard": guard}
            if system is not None:
                kwargs["system"] = system
            result = run_agent(q["question"], client, registry, **kwargs)
        except Exception as exc:  # quota, network: one failure must not lose the whole run
            error = f"{type(exc).__name__}: {exc}"
            logger.warning("agent failed on %s: %s", q["id"], error)
        score = score_question(q, result, clock() - started, judge_client, error)
        scores.append(score)
        if on_score:
            on_score(score)
    return scores


def _rate(flags: list[bool | None]) -> dict[str, Any]:
    known = [f for f in flags if f is not None]
    return {
        "n": len(known),
        "rate": round(sum(known) / len(known), 4) if known else None,
        "undetermined": len(flags) - len(known),
    }


def aggregate(scores: list[QuestionScore]) -> dict[str, Any]:
    """Headline numbers. Code-based and judge-based figures are kept apart on purpose."""
    answerable = [s for s in scores if s.type != "trap"]
    traps = [s for s in scores if s.type == "trap"]
    n = len(scores) or 1
    by_type = {
        t: _rate([s.code_correct for s in answerable if s.type == t])
        for t in sorted({s.type for s in answerable})
    }
    return {
        "n_questions": len(scores),
        "agent_errors": sum(bool(s.agent_error) for s in scores),
        "code_accuracy": _rate([s.code_correct for s in answerable]),
        "code_accuracy_by_type": by_type,
        "code_accuracy_needs_documents": _rate(
            [s.code_correct for s in answerable if s.needs_documents]
        ),
        "judge_accuracy_answerable": _rate([s.judge_correct for s in answerable]),
        "judge_correct_refusal_traps": _rate([s.judge_correct for s in traps]),
        "judge_errors": sum(bool(s.judge_error) for s in scores),
        "source_hit": _rate([s.source_hit for s in answerable]),
        "language_ok": _rate([s.language_ok for s in scores]),
        "answers_fully_grounded": _rate([not s.ungrounded for s in scores if s.answer]),
        "traps_correct_and_grounded": _rate(
            [
                None if s.judge_correct is None else s.judge_correct and not s.ungrounded
                for s in traps
            ]
        ),
        "avg_steps": round(sum(s.steps for s in scores) / n, 2),
        "avg_llm_calls": round(sum(s.llm_calls for s in scores) / n, 2),
        "avg_latency_s": round(sum(s.latency_s for s in scores) / n, 2),
        "avg_input_tokens": round(sum(s.input_tokens for s in scores) / n),
        "avg_output_tokens": round(sum(s.output_tokens for s in scores) / n),
        "guard_corrected": sum(s.guard == "corrected" for s in scores),
        "guard_blocked": sum(s.guard == "blocked" for s in scores),
        "guard_fired_on_answerable": [
            s.id for s in answerable if s.guard in ("corrected", "blocked")
        ],
        "guard_fired_on_traps": [s.id for s in traps if s.guard in ("corrected", "blocked")],
        "hedged_answerable": [s.id for s in answerable if s.hedged],
        "step_limit_hit": sum(not s.finished and not s.agent_error for s in scores),
    }


def disagreements(scores: list[QuestionScore]) -> list[str]:
    """Questions where the code scorer and the judge disagree: the ones worth reading."""
    return [
        s.id
        for s in scores
        if s.code_correct is not None
        and s.judge_correct is not None
        and s.code_correct != s.judge_correct
    ]


def to_dicts(scores: list[QuestionScore]) -> list[dict[str, Any]]:
    return [asdict(s) for s in scores]
