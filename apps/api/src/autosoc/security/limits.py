"""Small process-local token bucket for initial per-service ingestion bounds."""

from collections import OrderedDict
from math import ceil
from threading import Lock
import time
from uuid import UUID


class IngestRateLimiter:
    def __init__(
        self, *, rate_per_second: float = 100, burst: int = 200, clock=time.monotonic
    ):
        if rate_per_second <= 0 or burst < 1:
            raise ValueError("rate and burst must be positive")
        self.rate = rate_per_second
        self.burst = float(burst)
        self.clock = clock
        self._buckets: OrderedDict[UUID, tuple[float, float]] = OrderedDict()
        self._lock = Lock()

    def retry_after(self, identity: UUID) -> int | None:
        now = self.clock()
        with self._lock:
            tokens, updated = self._buckets.get(identity, (self.burst, now))
            tokens = min(self.burst, tokens + max(0, now - updated) * self.rate)
            if tokens >= 1:
                self._buckets[identity] = (tokens - 1, now)
                self._buckets.move_to_end(identity)
                self._prune(now)
                return None
            self._buckets[identity] = (tokens, now)
            self._buckets.move_to_end(identity)
            self._prune(now)
            return max(1, ceil((1 - tokens) / self.rate))

    def _prune(self, now):
        stale_after = max(60, self.burst / self.rate * 2)
        for key, (_tokens, updated) in list(self._buckets.items()):
            if now - updated > stale_after:
                self._buckets.pop(key, None)
        while len(self._buckets) > 10000:
            self._buckets.popitem(last=False)
