import threading
import time


class FixedWindowLimiter:
    def __init__(self, limit, window_seconds, clock=time.monotonic):
        self.limit = limit
        self.window = window_seconds
        self.clock = clock
        self.counts = {}
        self.lock = threading.Lock()

    def allow(self, key):
        now = self.clock()
        with self.lock:
            window_start, count = self.counts.get(key, (now, 0))
            if now - window_start >= self.window:
                window_start, count = now, 0
            if count >= self.limit:
                retry_after = int(self.window - (now - window_start)) + 1
                self.counts[key] = (window_start, count)
                return False, retry_after
            self.counts[key] = (window_start, count + 1)
            return True, 0

    def reset(self):
        with self.lock:
            self.counts.clear()