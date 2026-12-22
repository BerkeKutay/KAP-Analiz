"""HTTP API: POST /ask and GET /health.

    uv run uvicorn kap_agent.api:app --port 8000

The endpoints are thin: they call the same `Runtime.ask` as the Streamlit app and build
sources from the same `collect_sources`, so the API and the UI cannot drift apart. The heavy
models load on the first question, not at import time.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from kap_agent.config import load_settings
from kap_agent.ui.quota import DailyQuota
from kap_agent.ui.runtime import NotConfigured, Runtime, build_runtime, resolve
from kap_agent.ui.sources import collect_sources

logger = logging.getLogger(__name__)

MAX_QUESTION_CHARS = 1000


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS)


class Source(BaseModel):
    kind: str
    title: str
    company: str | None = None
    page: int | None = None
    section: str | None = None
    reader: str | None = None
    quotes: list[str] = []
    detail: str | None = None


class StepOut(BaseModel):
    index: int
    tool: str
    args: dict[str, Any]
    duration_ms: float
    is_error: bool
    result_summary: str


class Usage(BaseModel):
    llm_calls: int
    input_tokens: int
    output_tokens: int


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]
    steps: list[StepOut]
    usage: Usage
    finished: bool
    grounding: str  # ok / corrected / blocked (see the runtime grounding guard)


class Health(BaseModel):
    status: str
    database: bool
    index: bool
    gemini_key_configured: bool  # whether a key is set; its value is never exposed


def create_app(
    runtime_factory: Callable[[], Runtime] = build_runtime,
    quota: DailyQuota | None = None,
) -> FastAPI:
    app = FastAPI(
        title="KAP Analyst API",
        version="0.1.0",
        description="Questions about Turkish IPOs, answered with sources and the agent's steps. "
        "Portfolio project, not investment advice.",
    )
    quota = quota or DailyQuota(
        resolve("data/processed/quota_api.json"), per_session=10**9, per_day=40
    )
    state: dict[str, Runtime] = {}
    # One question at a time: each runs models that are heavy on an 8 GB machine.
    lock = threading.Lock()

    def get_runtime() -> Runtime:
        if "runtime" not in state:
            state["runtime"] = runtime_factory()
        return state["runtime"]

    @app.get("/health", response_model=Health)
    def health() -> Health:
        settings = load_settings()
        return Health(
            status="ok",
            database=Path(resolve(settings.db_path)).exists(),
            index=Path(resolve(settings.index_dir)).exists(),
            gemini_key_configured=bool(settings.gemini_api_key),
        )

    @app.post("/ask", response_model=AskResponse)
    def ask(body: AskRequest) -> AskResponse:
        decision = quota.check(0)
        if not decision.allowed:
            raise HTTPException(status_code=429, detail=decision.reason)
        with lock:
            try:
                result = get_runtime().ask(body.question)
            except NotConfigured as exc:
                raise HTTPException(status_code=503, detail=str(exc)) from None
            except Exception:  # quota, network, auth: log the cause, tell the client little
                logger.exception("question failed")
                raise HTTPException(
                    status_code=502, detail="The model call failed. Please try again later."
                ) from None
        quota.record()
        return AskResponse(
            answer=result.answer,
            sources=[Source(**asdict(c)) for c in collect_sources(result.steps)],
            steps=[
                StepOut(
                    index=s.index,
                    tool=s.tool,
                    args=s.args,
                    duration_ms=s.duration_ms,
                    is_error=s.is_error,
                    result_summary=s.result_summary,
                )
                for s in result.steps
            ],
            usage=Usage(
                llm_calls=result.llm_calls,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
            ),
            finished=result.finished,
            grounding=result.grounding,
        )

    return app


app = create_app()
