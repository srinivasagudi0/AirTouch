import math
import time
import statistics
from collections import deque

class PrecisionEngine:

    def __init__(self):
        self.history = deque(maxlen=5)

        self.x = None
        self.y = None
        self.last_time = None

        self.locked = False
        self.stable_since = None

        self.lock_radius = 0.004
        self.unlock_radius = 0.009
        self.lock_delay = 0.12

    def reset(self):
        self.history.clear()
        self.x = None
        self.y = None
        self.last_time = None
        self.locked = False
        self.stable_since = None

    def update(self, x, y):
        now = time.monotonic()
        self.history.append((x, y))

        x = statistics.median(p[0] for p in self.history)
        y = statistics.median(p[1] for p in self.history)

        if self.x is None:
            self.x = x
            self.y = y
            self.last_time = now
            return self.x, self.y

        dt = max(0.001,min(0.1, now - self.last_time))

        self.last_time = now

        dx = x - self.x
        dy = y - self.y

        movement = math.hypot(dx, dy)

        if self.locked:
            if movement < self.unlock_radius:
                return self.x, self.y

            self.locked = False
            self.stable_since = None

        if movement < self.lock_radius:
            if self.stable_since is None:
                self.stable_since = now

            if now - self.stable_since >= self.lock_delay:
                self.locked = True

            return self.x, self.y

        self.stable_since = None

        response = min(45, 6 + movement * 300)
        alpha = 1 - math.exp(-response * dt)

        self.x += dx * alpha
        self.y += dy * alpha

        self.x = max(0, min(1, self.x))
        self.y = max(0, min(1, self.y))

        return self.x, self.y