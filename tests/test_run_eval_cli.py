"""The CLI glue: metric flattening and MLflow logging into a throw-away database."""

import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "run_eval", Path(__file__).resolve().parents[1] / "eval" / "run_eval.py"
)
run_eval = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run_eval)


def test_flatten_keeps_numbers_only():
    out: dict[str, float] = {}
    run_eval.flatten("", {"a": {"rate": 0.5, "n": 4, "x": None}, "ok": True, "k": 2}, out)
    assert out == {"a.rate": 0.5, "a.n": 4.0, "k": 2.0}


def test_mlflow_logging_round_trip(tmp_path, monkeypatch):
    mlflow = pytest.importorskip("mlflow")
    monkeypatch.setattr(run_eval, "MLFLOW_DB", tmp_path / "m.db")
    monkeypatch.setattr(run_eval, "RUNS_DIR", tmp_path)
    artifact = tmp_path / "results.jsonl"
    artifact.write_text("{}\n")
    run_eval.log_to_mlflow({"model": "m"}, {"code_accuracy.rate": 0.75}, artifact, "t1")
    runs = mlflow.search_runs(experiment_names=[run_eval.EXPERIMENT], output_format="list")
    assert len(runs) == 1
    assert runs[0].data.metrics["code_accuracy.rate"] == 0.75
    assert runs[0].data.params["model"] == "m"
