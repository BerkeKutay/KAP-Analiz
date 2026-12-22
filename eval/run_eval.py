"""Run the evaluation: one command, results in eval/results/latest.json and MLflow.

    uv run python eval/run_eval.py                 # all questions, with the judge
    uv run python eval/run_eval.py --limit 5       # first 5 questions only
    uv run python eval/run_eval.py --only sql-01 --only trap-02
    uv run python eval/run_eval.py --no-judge      # code scorers only

Sends the questions, tool results (SQL rows, OCR text passages) and answers to Gemini; the
judge also receives the reference. No images. Responses are disk-cached, so re-running the
same questions costs no quota.
"""

from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from kap_agent.config import load_settings
from kap_agent.evaluation.runner import (
    QuestionScore,
    aggregate,
    disagreements,
    evaluate,
    load_questions,
    to_dicts,
)
from kap_agent.llm.gemini import GeminiClient
from kap_agent.tools.default import build_registry
from kap_agent.ui.runtime import resolve

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = ROOT / "eval" / "questions.jsonl"
LATEST = ROOT / "eval" / "results" / "latest.json"
RUNS_DIR = ROOT / "data" / "processed" / "eval"
MLFLOW_DB = ROOT / "data" / "processed" / "mlflow.db"
EXPERIMENT = "kap-analyst-eval"


def git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True
        )
        return out.stdout.strip() or "unknown"
    except OSError:
        return "unknown"


def flatten(prefix: str, value, out: dict[str, float]) -> None:
    """Nested metric dict -> flat {name: number} for MLflow (None values are skipped)."""
    if isinstance(value, dict):
        for k, v in value.items():
            flatten(f"{prefix}.{k}" if prefix else k, v, out)
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        out[prefix.replace(" ", "_")] = float(value)


def log_to_mlflow(params: dict, metrics: dict, artifact: Path, run_name: str) -> None:
    import mlflow

    MLFLOW_DB.parent.mkdir(parents=True, exist_ok=True)
    mlflow.set_tracking_uri(f"sqlite:///{MLFLOW_DB}")
    if mlflow.get_experiment_by_name(EXPERIMENT) is None:
        mlflow.create_experiment(EXPERIMENT, artifact_location=str(RUNS_DIR / "mlflow-artifacts"))
    mlflow.set_experiment(EXPERIMENT)
    with mlflow.start_run(run_name=run_name):
        mlflow.log_params({k: str(v)[:250] for k, v in params.items()})
        mlflow.log_metrics(metrics)
        mlflow.log_artifact(str(artifact))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--questions", type=Path, default=QUESTIONS)
    ap.add_argument("--limit", type=int, help="only the first N questions")
    ap.add_argument("--only", action="append", help="question id (repeatable)")
    ap.add_argument("--no-judge", action="store_true", help="skip the LLM judge")
    ap.add_argument("--no-mlflow", action="store_true")
    ap.add_argument("--no-guard", action="store_true", help="disable the runtime grounding guard")
    ap.add_argument("--no-write-latest", action="store_true", help="do not touch latest.json")
    ap.add_argument("--name", help="MLflow run name")
    ap.add_argument("--system-prompt-file", type=Path, help="use this system prompt instead")
    ap.add_argument("--out", type=Path, help="also write the report JSON here")
    args = ap.parse_args()
    logging.basicConfig(level=logging.ERROR)

    questions = load_questions(args.questions)
    if args.only:
        wanted = set(args.only)
        unknown = wanted - {q["id"] for q in questions}
        if unknown:
            print(f"unknown question id(s): {', '.join(sorted(unknown))}", file=sys.stderr)
            return 2
        questions = [q for q in questions if q["id"] in wanted]
    if args.limit:
        questions = questions[: args.limit]

    settings = load_settings()
    if not settings.gemini_api_key:
        print("GEMINI_API_KEY is not set (see .env.example).", file=sys.stderr)
        return 2
    client = GeminiClient(settings)
    registry = build_registry(resolve(settings.db_path), resolve(settings.index_dir), client=client)

    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    run_dir = RUNS_DIR / stamp
    run_dir.mkdir(parents=True, exist_ok=True)
    results_file = run_dir / "results.jsonl"

    def on_score(s: QuestionScore) -> None:  # written as we go: a crash loses nothing
        with results_file.open("a") as f:
            f.write(json.dumps(to_dicts([s])[0], ensure_ascii=False) + "\n")
        mark = "-" if s.code_correct is None else ("ok" if s.code_correct else "FAIL")
        print(
            f"{s.id:8} code={mark:4} judge={s.judge_correct} guard={s.guard} "
            f"steps={s.steps} {s.latency_s}s",
            flush=True,
        )

    system = args.system_prompt_file.read_text() if args.system_prompt_file else None
    scores = evaluate(
        questions,
        client,
        registry,
        None if args.no_judge else client,
        on_score,
        system=system,
        guard=not args.no_guard,
    )
    summary = aggregate(scores)
    differ = disagreements(scores)

    params = {
        "model": settings.gemini_model,
        "commit": git_commit(),
        "n_questions": len(questions),
        "judge": not args.no_judge,
        "rerank_pool": 200,
        "evidence_extraction": True,
        "grounding_guard": not args.no_guard,
        "system_prompt": str(args.system_prompt_file) if args.system_prompt_file else "current",
        "questions_file": args.questions.name,
    }
    report = {
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        "params": params,
        "summary": summary,
        "code_judge_disagreements": differ,
        "questions": [
            {k: v for k, v in d.items() if k not in ("answer", "judge_reason")}
            for d in to_dicts(scores)
        ],
        "note": (
            "Code-based figures are exact; judge-based figures are indicative. Latency "
            "includes disk-cache hits when questions were asked before."
        ),
    }
    (run_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1))
    full = args.limit is None and not args.only and args.questions == QUESTIONS
    if full and not args.no_write_latest:
        LATEST.parent.mkdir(parents=True, exist_ok=True)
        LATEST.write_text(json.dumps(report, ensure_ascii=False, indent=1))
        print(f"wrote {LATEST.relative_to(ROOT)}")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if differ:
        print("code and judge disagree on:", ", ".join(differ))

    if not args.no_mlflow:
        metrics: dict[str, float] = {}
        flatten("", summary, metrics)
        try:
            log_to_mlflow(params, metrics, results_file, args.name or stamp)
            print(f"logged to MLflow (sqlite:///{MLFLOW_DB.relative_to(ROOT)})")
        except Exception as exc:  # results are already saved; logging must not lose them
            print(f"MLflow logging failed ({type(exc).__name__}: {exc})", file=sys.stderr)
    print(f"details: {results_file.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
