"""Question limits that protect the free Gemini quota.

Two limits: per browser session (passed in by the caller) and per day across all visitors
(stored in a small JSON file). Cached example questions never touch either.
"""

from __future__ import annotations

import json
import os
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str = ""  # a polite message for the user when not allowed


class DailyQuota:
    def __init__(
        self,
        path: Path,
        *,
        per_session: int = 5,
        per_day: int = 40,
        today: Callable[[], date] = date.today,
    ) -> None:
        self.path = path
        self.per_session = per_session
        self.per_day = per_day
        self._today = today
        self._lock = threading.Lock()

    def _used_today(self) -> int:
        try:
            data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            return 0
        return int(data.get(self._today().isoformat(), 0))

    def check(self, session_count: int) -> Decision:
        if session_count >= self.per_session:
            return Decision(
                False,
                f"This session has reached its limit of {self.per_session} questions. "
                "The example questions still work.",
            )
        if self._used_today() >= self.per_day:
            return Decision(
                False,
                "The daily question limit of this demo has been reached (it runs on a free "
                "API quota). Please try again tomorrow, or use the example questions.",
            )
        return Decision(True)

    def record(self) -> None:
        """Count one question. Only today's entry is kept, so the file never grows."""
        key = self._today().isoformat()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:  # no lost updates between threads
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps({key: self._used_today() + 1}))
            os.replace(tmp, self.path)  # a crash never leaves a half-written counter
