"""Gemini implementation of LLMClient (google-genai SDK, free tier friendly)."""

from __future__ import annotations

import base64
import logging
import random
import re
import time
from collections.abc import Callable
from typing import Any

from google import genai
from google.genai import errors, types

from kap_agent.config import Settings
from kap_agent.llm.base import (
    LLMClient,
    LLMResponse,
    Message,
    ToolCall,
    ToolSpec,
    Usage,
)
from kap_agent.llm.cache import ResponseCache, make_cache_key
from kap_agent.llm.rate_limiter import RateLimiter
from kap_agent.llm.usage import UsageTracker

logger = logging.getLogger(__name__)

BASE_DELAY = 1.0  # first backoff step, in seconds
MAX_DELAY = 60.0  # longest wait we accept; a longer server hint means the daily quota is gone


# --- conversion: our types -> SDK types -------------------------------------------------


def _to_contents(messages: list[Message]) -> list[types.Content]:
    contents: list[types.Content] = []
    for msg in messages:
        parts: list[types.Part] = []
        if msg.role == "tool":
            # Tool results go back as function_response parts on a "user" turn.
            for result in msg.tool_results:
                key = "error" if result.is_error else "result"
                parts.append(
                    types.Part(
                        function_response=types.FunctionResponse(
                            name=result.name, response={key: result.content}
                        )
                    )
                )
            contents.append(types.Content(role="user", parts=parts))
            continue

        if msg.text:
            parts.append(types.Part(text=msg.text))
        for image in msg.images:
            parts.append(types.Part.from_bytes(data=base64.b64decode(image), mime_type="image/png"))
        for call in msg.tool_calls:
            # The thought signature must be echoed back exactly as Gemini sent it.
            signature = call.extra.get("thought_signature")
            parts.append(
                types.Part(
                    function_call=types.FunctionCall(name=call.name, args=call.args),
                    thought_signature=base64.b64decode(signature) if signature else None,
                )
            )
        role = "model" if msg.role == "assistant" else "user"
        contents.append(types.Content(role=role, parts=parts))
    return contents


def _to_config(tools: list[ToolSpec] | None, system: str | None) -> types.GenerateContentConfig:
    declarations = [
        types.FunctionDeclaration(
            name=t.name, description=t.description, parameters_json_schema=t.parameters
        )
        for t in tools or []
    ]
    return types.GenerateContentConfig(
        system_instruction=system,
        tools=[types.Tool(function_declarations=declarations)] if declarations else None,
        # We run the tool loop ourselves (that is the point of the project).
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )


# --- conversion: SDK response -> our types ----------------------------------------------


def _from_response(response: types.GenerateContentResponse) -> LLMResponse:
    text_parts: list[str] = []
    calls: list[ToolCall] = []

    candidates = response.candidates or []
    parts = (candidates[0].content.parts or []) if candidates and candidates[0].content else []
    if not parts:
        logger.warning("Gemini returned no content (blocked or empty response)")

    for part in parts:
        if part.function_call:
            extra: dict[str, Any] = {}
            if part.thought_signature:
                extra["thought_signature"] = base64.b64encode(part.thought_signature).decode()
            calls.append(
                ToolCall(
                    name=part.function_call.name or "",
                    args=dict(part.function_call.args or {}),
                    extra=extra,
                )
            )
        elif part.text and not part.thought:
            text_parts.append(part.text)

    meta = response.usage_metadata
    usage = Usage(
        input_tokens=(meta.prompt_token_count or 0) if meta else 0,
        # Thinking tokens are billed/quota-counted as output, so include them.
        output_tokens=((meta.candidates_token_count or 0) + (meta.thoughts_token_count or 0))
        if meta
        else 0,
    )
    return LLMResponse(text="".join(text_parts), tool_calls=tuple(calls), usage=usage)


# --- retry helpers ----------------------------------------------------------------------


def _is_retryable(exc: errors.APIError) -> bool:
    """429 (quota/rate) and 5xx (server) are transient; other 4xx are our fault."""
    return exc.code == 429 or exc.code >= 500


def _server_retry_hint(exc: errors.APIError) -> float | None:
    """Seconds Google asks us to wait (RetryInfo.retryDelay, e.g. '23s'), if present."""
    details = (
        exc.details.get("error", {}).get("details", []) if isinstance(exc.details, dict) else []
    )
    for item in details:
        match = re.fullmatch(r"([\d.]+)s", str(item.get("retryDelay", "")))
        if match:
            return float(match.group(1))
    return None


# --- the client -------------------------------------------------------------------------


class GeminiClient(LLMClient):
    def __init__(
        self,
        settings: Settings,
        *,
        client: Any = None,
        cache: ResponseCache | None = None,
        limiter: RateLimiter | None = None,
        tracker: UsageTracker | None = None,
        sleep: Callable[[float], None] = time.sleep,
        jitter: Callable[[], float] = random.random,
    ) -> None:
        self._settings = settings
        self._client = client  # created lazily so the API key is only needed for real calls
        self._cache = cache or ResponseCache(settings.llm_cache_dir, settings.llm_cache_enabled)
        self._limiter = limiter or RateLimiter(settings.gemini_rpm)
        self._tracker = tracker or UsageTracker(settings.llm_cache_dir.parent / "usage.json")
        self._sleep = sleep
        self._jitter = jitter

    def _get_client(self) -> Any:
        if self._client is None:
            if not self._settings.gemini_api_key:
                raise RuntimeError("GEMINI_API_KEY is not set. Copy .env.example to .env first.")
            self._client = genai.Client(api_key=self._settings.gemini_api_key)
        return self._client

    def generate(
        self,
        messages: list[Message],
        tools: list[ToolSpec] | None = None,
        system: str | None = None,
    ) -> LLMResponse:
        model = self._settings.gemini_model
        key = make_cache_key(model, messages, tools, system)

        cached = self._cache.get(key)
        if cached is not None:
            logger.info("LLM cache hit")
            return cached

        raw = self._call_with_retry(model, messages, tools, system)
        response = _from_response(raw)
        self._tracker.record(response.usage)
        self._cache.put(key, response)
        return response

    def _call_with_retry(
        self,
        model: str,
        messages: list[Message],
        tools: list[ToolSpec] | None,
        system: str | None,
    ) -> types.GenerateContentResponse:
        client = self._get_client()
        contents = _to_contents(messages)
        config = _to_config(tools, system)

        for attempt in range(self._settings.gemini_max_retries + 1):
            self._limiter.acquire()  # every attempt counts against the RPM quota
            try:
                return client.models.generate_content(model=model, contents=contents, config=config)
            except errors.APIError as exc:
                last_attempt = attempt == self._settings.gemini_max_retries
                if not _is_retryable(exc) or last_attempt:
                    raise

                hint = _server_retry_hint(exc)
                if hint is not None and hint > MAX_DELAY:
                    # Asked to wait longer than a minute: almost certainly the daily quota.
                    logger.error("Quota exhausted (server asked for %.0fs); giving up", hint)
                    raise

                delay = min(BASE_DELAY * 2**attempt, MAX_DELAY)
                delay += delay * 0.1 * self._jitter()  # up to 10% jitter
                delay = max(delay, hint or 0.0)
                logger.warning(
                    "Gemini error %s; retry %d/%d in %.1fs",
                    exc.code,
                    attempt + 1,
                    self._settings.gemini_max_retries,
                    delay,
                )
                self._sleep(delay)

        raise AssertionError("unreachable")  # the loop always returns or raises
