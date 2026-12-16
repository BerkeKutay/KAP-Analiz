from kap_agent.llm.base import Usage
from kap_agent.llm.usage import UsageTracker


def test_totals_accumulate_within_a_day(tmp_path):
    tracker = UsageTracker(tmp_path / "usage.json", today=lambda: "2026-01-01")
    tracker.record(Usage(10, 2))
    totals = tracker.record(Usage(5, 1))
    assert totals == {"requests": 2, "input_tokens": 15, "output_tokens": 3}


def test_each_day_is_counted_separately(tmp_path):
    day = ["2026-01-01"]
    tracker = UsageTracker(tmp_path / "usage.json", today=lambda: day[0])
    tracker.record(Usage(10, 2))
    day[0] = "2026-01-02"
    assert tracker.today_totals()["requests"] == 0


def test_totals_persist_across_instances(tmp_path):
    path = tmp_path / "usage.json"
    UsageTracker(path, today=lambda: "d").record(Usage(1, 1))
    assert UsageTracker(path, today=lambda: "d").today_totals()["requests"] == 1


def test_corrupt_file_starts_fresh(tmp_path):
    path = tmp_path / "usage.json"
    path.write_text("{oops")
    assert UsageTracker(path, today=lambda: "d").record(Usage(1, 1))["requests"] == 1
