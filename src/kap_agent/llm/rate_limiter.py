"""Client-side sliding-window rate limiter.

Keeps requests under the provider's requests-per-minute quota so we avoid 429s
instead of only reacting to them.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import Callable


class RateLimiter:
    def __init__(
        self,
        max_calls: int,
        period: float = 60.0,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if max_calls < 1:
            raise ValueError("max_calls must be >= 1")
        self._max_calls = max_calls
        self._period = period
        self._clock = clock
        self._sleep = sleep
        self._calls: deque[float] = deque()  # timestamps of recent calls, oldest first
        self._lock = threading.Lock()

    def acquire(self) -> None:
        """Block until a call is allowed, then record it."""
        while True:
            with self._lock:
                now = self._clock()
                # Forget calls that have left the window.
                while self._calls and self._calls[0] <= now - self._period:
                    self._calls.popleft()
                if len(self._calls) < self._max_calls:
                    self._calls.append(now)
                    return
                # Window is full: wait until the oldest call expires.
                wait = self._calls[0] + self._period - now
            # Sleep outside the lock so other threads are not blocked while we wait.
            self._sleep(wait)
