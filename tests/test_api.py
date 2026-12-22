from datetime import date

import pytest
from fastapi.testclient import TestClient

from kap_agent.agent.loop import AgentResult, Step
from kap_agent.api import MAX_QUESTION_CHARS, create_app
from kap_agent.ui.quota import DailyQuota
from kap_agent.ui.runtime import NotConfigured


class FakeRuntime:
    def __init__(self, result=None, error=None):
        self.result, self.error, self.asked = result, error, []

    def ask(self, question):
        self.asked.append(question)
        if self.error:
            raise self.error
        return self.result


def result():
    steps = [
        Step(1, "run_sql", {"query": "SELECT 1"}, 3.0, False, "rows", {"rows": [[1]]}),
        Step(
            2,
            "search_documents",
            {"query": "x"},
            9.0,
            False,
            "ev",
            {
                "evidence": [
                    {
                        "source": "MOPAS_prospectus.pdf, p.46",
                        "reader": "ocr",
                        "quotes": ["127 adet mağaza"],
                    }
                ]
            },
        ),
    ]
    return AgentResult("Answer 17.57", steps, 3, 100, 20, True, "corrected", ["19.50"])


def client(tmp_path, runtime, per_day=40):
    quota = DailyQuota(
        tmp_path / "q.json", per_session=10**9, per_day=per_day, today=lambda: date(2026, 1, 1)
    )
    return TestClient(create_app(lambda: runtime, quota)), quota


def test_health_reports_state_without_secrets(tmp_path):
    c, _ = client(tmp_path, FakeRuntime())
    body = c.get("/health").json()
    assert body["status"] == "ok"
    assert set(body) == {"status", "database", "index", "gemini_key_configured"}
    assert isinstance(body["gemini_key_configured"], bool)


def test_ask_returns_answer_sources_steps_and_usage(tmp_path):
    rt = FakeRuntime(result())
    c, _ = client(tmp_path, rt)
    r = c.post("/ask", json={"question": "Q?"})
    assert r.status_code == 200
    body = r.json()
    assert body["answer"] == "Answer 17.57" and body["grounding"] == "corrected"
    assert body["usage"] == {"llm_calls": 3, "input_tokens": 100, "output_tokens": 20}
    assert [s["tool"] for s in body["steps"]] == ["run_sql", "search_documents"]
    assert "result" not in body["steps"][0]  # full tool output is not exposed, only the summary
    kinds = {s["kind"] for s in body["sources"]}
    assert kinds == {"database", "document"}
    doc = next(s for s in body["sources"] if s["kind"] == "document")
    assert (doc["company"], doc["page"], doc["quotes"]) == ("MOPAS", 46, ["127 adet mağaza"])
    assert rt.asked == ["Q?"]


@pytest.mark.parametrize(
    "payload",
    [{}, {"question": ""}, {"question": "x" * (MAX_QUESTION_CHARS + 1)}, {"q": "x"}],
)
def test_invalid_input_is_rejected_before_any_model_call(tmp_path, payload):
    rt = FakeRuntime(result())
    c, _ = client(tmp_path, rt)
    assert c.post("/ask", json=payload).status_code == 422
    assert rt.asked == []


def test_daily_limit_returns_429_and_only_successes_count(tmp_path):
    rt = FakeRuntime(result())
    c, _ = client(tmp_path, rt, per_day=2)
    assert c.post("/ask", json={"question": "a"}).status_code == 200
    rt.error = RuntimeError("boom")
    assert c.post("/ask", json={"question": "b"}).status_code == 502  # failures are not counted
    rt.error = None
    assert c.post("/ask", json={"question": "c"}).status_code == 200
    r = c.post("/ask", json={"question": "d"})
    assert r.status_code == 429 and "limit" in r.json()["detail"].lower()
    assert len(rt.asked) == 3


def test_missing_key_is_503_with_a_clear_message(tmp_path):
    def factory():
        raise NotConfigured("GEMINI_API_KEY is not set")

    quota = DailyQuota(tmp_path / "q.json", per_session=10**9)
    r = TestClient(create_app(factory, quota)).post("/ask", json={"question": "Q?"})
    assert r.status_code == 503 and "GEMINI_API_KEY" in r.json()["detail"]


def test_model_failure_is_502_and_does_not_leak_the_cause(tmp_path):
    c, _ = client(tmp_path, FakeRuntime(error=RuntimeError("secret-internal-detail 429 quota")))
    r = c.post("/ask", json={"question": "Q?"})
    assert r.status_code == 502
    assert "secret-internal-detail" not in r.text


def test_openapi_documents_both_endpoints(tmp_path):
    c, _ = client(tmp_path, FakeRuntime())
    paths = c.get("/openapi.json").json()["paths"]
    assert "/ask" in paths and "/health" in paths
