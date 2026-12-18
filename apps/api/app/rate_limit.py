"""Bounded, process-local sliding windows for the local API deployment."""

from collections import OrderedDict, deque
from threading import Lock
from time import monotonic


class SlidingWindowLimiter:
    def __init__(self, window_seconds=60, max_keys=10_000, clock=monotonic):
        if window_seconds <= 0 or max_keys <= 0:
            raise ValueError('Window and key capacity must be positive')
        self.window_seconds = window_seconds
        self.max_keys = max_keys
        self.clock = clock
        self._windows = OrderedDict()
        self._lock = Lock()

    def allow(self, key, limit):
        if limit <= 0:
            raise ValueError('Request limit must be positive')
        with self._lock:
            now = self.clock()
            cutoff = now - self.window_seconds
            # Ordered by last accepted request, so expired windows form a prefix.
            while self._windows:
                oldest = next(iter(self._windows))
                if self._windows[oldest][-1] > cutoff:
                    break
                del self._windows[oldest]

            queue = self._windows.get(key)
            if queue is None:
                # Do not evict active windows: that would reset their limits.
                if len(self._windows) >= self.max_keys:
                    return False
                queue = self._windows[key] = deque()
            while queue and queue[0] <= cutoff:
                queue.popleft()
            if len(queue) >= limit:
                return False
            queue.append(now)
            self._windows.move_to_end(key)
            return True
