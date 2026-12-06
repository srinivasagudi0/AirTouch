# swipe four finger to get to next desktop and swipe 2 to get notification centrt and three for control center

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