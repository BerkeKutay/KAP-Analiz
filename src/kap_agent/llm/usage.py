"""Persistent per-day counter of LLM requests and tokens (free-tier quota awareness)."""

from __future__ import annotations

import json
import logging
import os
from collections.abc import Callable
from datetime import date
from pathlib import Path

from kap_agent.llm.base import Usage

logger = logging.getLogger(__name__)


class UsageTracker:
    def __init__(
        self,
        path: Path,
        today: Callable[[], str] = lambda: date.today().isoformat(),
    ) -> None:
        self._path = path
        self._today = today

    def _load(self) -> dict[str, dict[str, int]]:
        try:
            return json.loads(self._path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def today_totals(self) -> dict[str, int]:
        empty = {"requests": 0, "input_tokens": 0, "output_tokens": 0}
        return {**empty, **self._load().get(self._today(), {})}

    def record(self, usage: Usage) -> dict[str, int]:
        """Add one real API request to today's totals, log them, and return them."""
        data = self._load()
        totals = self.today_totals()
        totals["requests"] += 1
        totals["input_tokens"] += usage.input_tokens
        totals["output_tokens"] += usage.output_tokens
        data[self._today()] = totals

        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        os.replace(tmp, self._path)

        logger.info(
            "LLM usage today: %d requests, %d input / %d output tokens",
            totals["requests"],
            totals["input_tokens"],
            totals["output_tokens"],
        )
        return totals
