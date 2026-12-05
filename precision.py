import math
import time
import statistics
from collections import deque

class PrecisionEngine:

    def __init__(self):
        self.history = deque(maxlen=5)

        self.x = None
        self.y = None
        self.last_time = None #time.time()

        self.locked = False
        self.stable_since = None

        self.lock_radius = 0.02
        self.stable_since = 0.009
        self.lock_delay = 0.12

    def reset(self):
        self.history.clear()
        self.x = None
        self.y = None
        self.last_time = None
        self.locked = False
        self.stable_since = None