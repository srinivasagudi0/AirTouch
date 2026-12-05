import math
import statistics
import time
import pyautogui

class TouchEngine:

    def __init__(self):
        self.reset()

    def palm_size(self, hand, width, height):
        distances = []

        for a, b in [(0, 5), (0, 9), (0, 17), (5, 17)]:

            dx = (hand[a].x - hand[b].x) * width
            dy = (hand[a].y - hand[b].y) * height

            distances.append(math.hypot(dx, dy))
        return statistics.median(distances)

