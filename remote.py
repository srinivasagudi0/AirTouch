import time
import pyautogui


class RemoteEngine:

    def __init__(self):
        self.start_x = None
        self.last_swipe = 0
        self.cooldown = 0.5
        self.threshold = 0.12

    def reset(self):
        self.start_x = None

    def update(self, hand, pointing):
        if not pointing:
            self.reset()
            return

        x = hand[9].x
        now = time.monotonic()

        if self.start_x is None:
            self.start_x = x
            return

        if now - self.last_swipe < self.cooldown:
            self.start_x = x
            return

        dx = x - self.start_x

        if dx > self.threshold:
            pyautogui.press("tab")

        elif dx < -self.threshold:
            pyautogui.hotkey("shift", "tab")

        else:
            return

        self.start_x = x
        self.last_swipe = now

    def click(self):
        pyautogui.press("space")