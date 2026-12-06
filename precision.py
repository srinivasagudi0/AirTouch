import math
import time

class PrecisionEngine:

    def __init__(self):
        self.reset()

    def reset(self):
        self.x = None
        self.y = None
        self.last_time = None

    def update(self, x, y):
        now = time.monotonic()
        x = max(0, min(1, x))
        y = max(0, min(1, y))

        if self.x is None:
            self.x = x
            self.y = y
            self.last_time = now
            return self.x, self.y

        dt = max(0.001, min(0.05, now - self.last_time))
        self.last_time = now

        dx = x - self.x
        dy = y - self.y

        movement = math.hypot(dx, dy)

        # Damp small shakes and catch up quickly on larger moves.
        response = min(55, 8 + movement * 600)
        alpha = 1 - math.exp(-response * dt)

        self.x += dx * alpha
        self.y += dy * alpha

        return self.x, self.y
