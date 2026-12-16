"""On-disk cache for LLM responses, one JSON file per request."""

from __future__ import annotations

import hashlib
import json
import logging
import os
from pathlib import Path

from kap_agent.llm.base import LLMResponse, Message, ToolSpec

logger = logging.getLogger(__name__)


def make_cache_key(
    model: str,
    messages: list[Message],
    tools: list[ToolSpec] | None = None,
    system: str | None = None,
) -> str:
    """Hash everything that can change the model's answer (and nothing else)."""
    payload = {
        "model": model,
        "system": system,
        "messages": [m.to_dict() for m in messages],
        "tools": [
            {"name": t.name, "description": t.description, "parameters": t.parameters}
            for t in tools or []
        ],
    }
    # sort_keys makes the JSON, and therefore the hash, independent of dict ordering.
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class ResponseCache:
    def __init__(self, directory: Path, enabled: bool = True) -> None:
        self._dir = directory
        self._enabled = enabled

    def _path(self, key: str) -> Path:
        return self._dir / f"{key}.json"

    def get(self, key: str) -> LLMResponse | None:
        if not self._enabled:
            return None
        path = self._path(key)
        if not path.exists():
            return None
        try:
            return LLMResponse.from_dict(json.loads(path.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, TypeError, KeyError):
            # A corrupt entry is just a miss; it will be overwritten on the next put.
            logger.warning("Ignoring corrupt cache entry %s", path.name)
            return None

    def put(self, key: str, response: LLMResponse) -> None:
        if not self._enabled:
            return
        self._dir.mkdir(parents=True, exist_ok=True)
        path = self._path(key)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(response.to_dict(), ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)  # atomic: readers never see a half-written file
