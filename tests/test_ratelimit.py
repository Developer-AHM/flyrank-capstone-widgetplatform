from app.services.ratelimit import FixedWindowLimiter


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_blocks_after_limit_and_recovers_after_window():
    clock = FakeClock()
    limiter = FixedWindowLimiter(limit=3, window_seconds=60, clock=clock)

    assert [limiter.allow("ip:1")[0] for _ in range(3)] == [True, True, True]
    allowed, retry_after = limiter.allow("ip:1")
    assert allowed is False and retry_after > 0

    clock.now = 61
    assert limiter.allow("ip:1")[0] is True


def test_keys_are_independent():
    limiter = FixedWindowLimiter(limit=1, window_seconds=60, clock=FakeClock())
    assert limiter.allow("ip:1")[0] is True
    assert limiter.allow("ip:1")[0] is False
    assert limiter.allow("ip:2")[0] is True