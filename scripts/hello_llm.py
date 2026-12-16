"""Smoke test: one real Gemini call, then the same call again (served from cache).

Usage: uv run python scripts/hello_llm.py ["your prompt"]
"""

from __future__ import annotations

import logging
import sys
import time

from kap_agent.config import load_settings
from kap_agent.llm.base import Message
from kap_agent.llm.gemini import GeminiClient


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    prompt = sys.argv[1] if len(sys.argv) > 1 else "Say hello in Turkish, in one short sentence."

    settings = load_settings()
    client = GeminiClient(settings)
    messages = [Message(role="user", text=prompt)]

    for attempt in (1, 2):
        start = time.perf_counter()
        response = client.generate(messages)
        elapsed = time.perf_counter() - start
        print(f"[call {attempt}] {elapsed:.2f}s  model={settings.gemini_model}")
        print(f"  text:   {response.text}")
        print(f"  tokens: {response.usage.input_tokens} in / {response.usage.output_tokens} out")


if __name__ == "__main__":
    main()
