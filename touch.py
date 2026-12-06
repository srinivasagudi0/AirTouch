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
        self.clicked_at = None

    def palm_size(self, hand, width, height):
        distances = []

        for a, b in [(0, 5), (0, 9), (0, 17), (5, 17)]:

            dx = (hand[a].x - hand[b].x) * width
            dy = (hand[a].y - hand[b].y) * height

            distances.append(math.hypot(dx, dy))
        return statistics.median(distances)

    def update(self, hand, width, height, x, y, locked):

        size = self.palm_size(hand, width, height)
        now = time.monotonic()

        if size < 1:
            self.reset()
            return x, y

        if self.baseline is None:
            self.samples.append(size)

            if len(self.samples) >= 10:
                self.baseline = statistics.median(
                    self.samples
                )

            return x, y

        raw_depth = size / self.baseline - 1
        self.depth += (raw_depth - self.depth) * 0.6

        if self.state == "HOVER":

            if locked and self.depth < 0.025:
                self.anchor = (x, y)
                self.anchor_time = now

            if self.anchor is not None:

                if self.depth >= 0.025:
                    self.state = "APPROACH"

                elif now - self.anchor_time > 0.35:
                    self.anchor = None

            if self.anchor is None:
                self.baseline += (
                    size - self.baseline
                ) * 0.03

        if self.state == "APPROACH":

            if self.depth >= 0.07:
                self.state = "CONTACT"
                self.clicked_at = now
                self.click(*self.anchor)

            elif self.depth < 0.01:
                self.state = "HOVER"
                self.anchor = None

        elif self.state == "CONTACT":

            if (
                self.depth < 0.02
                and now - self.clicked_at > 0.15
            ):
                self.state = "HOVER"
                self.anchor = None
                self.baseline = size
                self.depth = 0

        if self.state in ("APPROACH", "CONTACT"):
            return self.anchor

        return x, y
    
    def click(self, x, y):
        sw,sh = pyautogui.size() # screen width and height

        sx = max(1, min(sw - 2, int(x * sw)))
        sy = max(1, min(sh - 2, int(y * sh)))
        original = pyautogui.position()

        try:
            pyautogui.click(sx, sy)
        finally:
            pyautogui.moveTo(*original)