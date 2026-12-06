# swipe four finger to get to next desktop and swipe 2 to get notification centrt and three for control center
import time

class DeskManager:
    def __init__(self):
        self.start_x = None
        self.start_y = None
        self.start_time = None
        self.finger_count = None

        self.swipe_threshold = 0.15
        self.swipe_duration = 0.5
        self.cooldown = 0.5
        self.last_swipe = 0

    def detect_swipe(self, hand, finger_count):
        now = time.monotonic()

        if now - self.last_swipe < self.cooldown:
            return None

        if finger_count not in (2, 4):
            self.start_x = None
            return None
        x = hand[9].x
        y = hand[9].y

        if (
            self.start_x is None
            or self.finger_count != finger_count
        ):
            self.start_x = x
            self.start_y = y
            self.start_time = now
            self.finger_count = finger_count
            return None