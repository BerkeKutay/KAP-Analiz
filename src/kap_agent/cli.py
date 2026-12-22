"""Command line: python -m kap_agent.cli "your question" [--trace]"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from kap_agent.agent.loop import run_agent
from kap_agent.config import load_settings
from kap_agent.llm.gemini import GeminiClient
from kap_agent.tools.default import build_registry

ROOT = Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="kap_agent", description="Ask about Turkish IPOs.")
    ap.add_argument("question")
    ap.add_argument("--trace", action="store_true", help="print every tool call")
    ap.add_argument("--max-steps", type=int, default=8)
    ap.add_argument("--verbose", action="store_true", help="show HTTP and retry logs")
    ap.add_argument(
        "--raw-passages", action="store_true", help="skip evidence extraction (compare)"
    )
    args = ap.parse_args(argv)
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.ERROR, format="%(levelname)s %(message)s"
    )

    settings = load_settings()
    if not settings.gemini_api_key:
        print("GEMINI_API_KEY is not set. Put it in .env (see .env.example).", file=sys.stderr)
        return 2
    db_path = Path(settings.db_path)
    if not db_path.is_absolute():
        db_path = ROOT / db_path
    if not db_path.exists():
        print(f"Database not found: {db_path}. Run scripts/ingest.py first.", file=sys.stderr)
        return 2

    index_dir = Path(settings.index_dir)
    if not index_dir.is_absolute():
        index_dir = ROOT / index_dir

    client = GeminiClient(settings)
    try:
        result = run_agent(
            args.question,
            client,
            build_registry(db_path, index_dir, client=None if args.raw_passages else client),
            max_steps=args.max_steps,
            grounding_guard=True,
        )
    except Exception as exc:  # quota, network, auth: show a short message, not a traceback
        print(f"The model call failed ({type(exc).__name__}): {exc}", file=sys.stderr)
        return 1

    if args.trace:
        for s in result.steps:
            flag = "ERROR" if s.is_error else "ok"
            print(f"[{s.index}] {s.tool} {json.dumps(s.args, ensure_ascii=False)}", file=sys.stderr)
            print(f"    {flag} {s.duration_ms:.0f} ms  {s.result_summary}", file=sys.stderr)
        print(
            f"    llm calls: {result.llm_calls}, tokens in/out: "
            f"{result.input_tokens}/{result.output_tokens}",
            file=sys.stderr,
        )
    print(result.answer)
    if not result.finished:
        print("\n(The step limit was reached, so this answer may be incomplete.)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
