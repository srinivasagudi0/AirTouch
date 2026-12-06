import math
import statistics
import time
import pyautogui

class TouchEngine:

    def __init__(self):
        self.reset()

    def reset(self):
        self.baseline = None
        self.depth = 0
        self.samples = []
        self.state = "HOVER"
        self.anchor = None
        self.last_update = None
        self.approach_started_at = None
        self.clicked_at = None

    def palm_size(self, hand, width, height):
        distances = []

        for a, b in [(0, 5), (0, 9), (0, 17), (5, 17)]:

            dx = (hand[a].x - hand[b].x) * width
            dy = (hand[a].y - hand[b].y) * height

            distances.append(math.hypot(dx, dy))
        return statistics.median(distances)

    def update(self, hand, width, height, x, y):

        size = self.palm_size(hand, width, height)
        now = time.monotonic()
        aim = (x, y)

        if size < 1:
            self.reset()
            return aim

        if self.last_update is not None and now - self.last_update > 0.35:
            self.reset()
        self.last_update = now

        if self.baseline is None:
            self.samples.append(size)
            self.anchor = aim

            if len(self.samples) >= 6:
                self.baseline = statistics.median(self.samples)
            return aim

        raw_depth = size / self.baseline - 1
        self.depth += (raw_depth - self.depth) * 0.6

        if self.state == "HOVER":
            if self.depth < 0.020:
                self.anchor = aim
                self.baseline += (size - self.baseline) * 0.06
                return aim
            self.state = "APPROACH"
            self.approach_started_at = now

        moved_away = math.dist(aim, self.anchor) > 0.09
        if self.state == "APPROACH":
            # Let a shallow push or sideways movement give control back to aiming.
            if (
                self.depth >= 0.012
                and not moved_away
                and now - self.approach_started_at <= 0.45
            ):
                # Confirm the push across frames so a single noisy reading cannot click.
                if (
                    self.depth >= 0.045
                    and raw_depth >= 0.04
                    and now > self.approach_started_at
                ):
                    self.state = "CONTACT"
                    self.clicked_at = now
                    self.click(*self.anchor)
                return self.anchor
        else:
            held_for = now - self.clicked_at
            if self.depth >= 0.02 or held_for < 0.08:
                if held_for < 0.10 and not moved_away:
                    return self.anchor
                return aim

        self.state = "HOVER"
        self.baseline = size
        self.depth = 0
        self.anchor = aim
        return aim
    
    def click(self, x, y):
        sw,sh = pyautogui.size() # screen width and height

        sx = max(1, min(sw - 2, int(x * sw)))
        sy = max(1, min(sh - 2, int(y * sh)))
        original = pyautogui.position()

        try:
            pyautogui.click(sx, sy)
        finally:
            pyautogui.moveTo(*original)
