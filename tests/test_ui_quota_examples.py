from datetime import date

from kap_agent.agent.loop import AgentResult, Step
from kap_agent.ui.examples import EXAMPLES, ExampleStore
from kap_agent.ui.quota import DailyQuota


def test_session_limit(tmp_path):
    q = DailyQuota(tmp_path / "q.json", per_session=2)
    assert q.check(1).allowed
    d = q.check(2)
    assert not d.allowed and "session" in d.reason


def test_daily_limit_and_rollover(tmp_path):
    day = [date(2026, 1, 1)]
    q = DailyQuota(tmp_path / "q.json", per_day=2, today=lambda: day[0])
    q.record()
    assert q.check(0).allowed
    q.record()
    assert not q.check(0).allowed
    day[0] = date(2026, 1, 2)  # a new day starts at zero
    assert q.check(0).allowed
    q.record()
    assert list(__import__("json").loads((tmp_path / "q.json").read_text())) == ["2026-01-02"]


def test_corrupt_quota_file_counts_as_zero(tmp_path):
    p = tmp_path / "q.json"
    p.write_text("not json")
    assert DailyQuota(p).check(0).allowed


def test_example_store_round_trip(tmp_path):
    store = ExampleStore(tmp_path / "x" / "a.json")
    assert store.get("e1") is None
    res = AgentResult(
        answer="hi",
        steps=[Step(1, "run_sql", {"query": "q"}, 2.0, False, "s", {"rows": [[1]]})],
        llm_calls=2,
    )
    store.put("e1", res)
    back = store.get("e1")
    assert back == res
    assert back.steps[0].result == {"rows": [[1]]}


def test_example_ids_unique_and_bilingual():
    ids = [e.id for e in EXAMPLES]
    assert len(ids) == len(set(ids))
    assert {e.lang for e in EXAMPLES} == {"tr", "en"}


def test_record_is_thread_safe_and_leaves_no_temp_file(tmp_path):
    import threading

    q = DailyQuota(tmp_path / "q.json", per_day=10**6)
    threads = [threading.Thread(target=lambda: [q.record() for _ in range(20)]) for _ in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert q._used_today() == 160
    assert [p.name for p in tmp_path.iterdir()] == ["q.json"]
