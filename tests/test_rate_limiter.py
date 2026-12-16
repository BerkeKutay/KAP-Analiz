import pytest

from kap_agent.llm.rate_limiter import RateLimiter


class FakeTime:
    """Fake clock whose sleep() just advances time, so tests never really wait."""

    def __init__(self):
        self.now = 0.0
        self.sleeps: list[float] = []

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


def make(max_calls, period=60.0):
    t = FakeTime()
    return RateLimiter(max_calls, period, clock=t.clock, sleep=t.sleep), t


def test_calls_under_the_limit_do_not_wait():
    limiter, t = make(3)
    for _ in range(3):
        limiter.acquire()
    assert t.sleeps == []


def test_call_over_the_limit_waits_for_the_window_to_open():
    limiter, t = make(2, period=60)
    limiter.acquire()  # t=0
    t.now = 10
    limiter.acquire()  # t=10
    limiter.acquire()  # must wait until the first call expires at t=60
    assert t.sleeps == [50]
    assert t.now == 60


def test_window_slides_instead_of_resetting():
    limiter, t = make(2, period=60)
    limiter.acquire()  # t=0
    t.now = 59
    limiter.acquire()  # t=59
    t.now = 61  # first call expired, second has not
    limiter.acquire()  # allowed now, no wait
    assert t.sleeps == []
    limiter.acquire()  # window holds calls at 59 and 61, so wait until 119
    assert t.sleeps == [58]


def test_invalid_limit_is_rejected():
    with pytest.raises(ValueError):
        RateLimiter(0)
