"""Pre-compute the answers to the example questions (spends a few dozen Gemini calls).

Usage: uv run python scripts/build_examples.py [--only ID] [--force]
Sends each question and the retrieved OCR passages (no images) to Gemini.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from kap_agent.agent.loop import run_agent
from kap_agent.config import load_settings
from kap_agent.llm.gemini import GeminiClient
from kap_agent.tools.default import build_registry
from kap_agent.ui.examples import EXAMPLES, ExampleStore

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "data" / "examples" / "answers.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--force", action="store_true", help="recompute stored answers")
    args = ap.parse_args()
    settings = load_settings()
    client = GeminiClient(settings)
    registry = build_registry(ROOT / settings.db_path, ROOT / settings.index_dir, client=client)
    store = ExampleStore(STORE)
    for ex in EXAMPLES:
        if args.only and ex.id != args.only:
            continue
        if store.get(ex.id) and not args.force:
            print(f"skip {ex.id} (stored)")
            continue
        result = run_agent(ex.question, client, registry, grounding_guard=True)
        store.put(ex.id, result)
        print(
            f"{ex.id}: {len(result.steps)} steps, {result.llm_calls} calls, "
            f"finished={result.finished}\n  {result.answer[:160]!r}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
