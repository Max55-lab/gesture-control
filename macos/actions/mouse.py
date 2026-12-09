"""Mouse control for Windows."""

import ctypes
from pynput.mouse import Button, Controller


class MouseController:
    def __init__(self):
        self.mouse = Controller()
        user32 = ctypes.windll.user32
        user32.SetProcessDPIAware()
        self.screen_w = user32.GetSystemMetrics(0)
        self.screen_h = user32.GetSystemMetrics(1)

    def move(self, x, y):
        x = max(0, min(int(x), self.screen_w - 1))
        y = max(0, min(int(y), self.screen_h - 1))
        self.mouse.position = (x, y)

    def click(self, button="left", count=1):
        btn = (
            Button.left
            if button == "left"
            else Button.right if button == "right" else Button.middle
        )
        self.mouse.click(btn, count)

    def press(self, button="left"):
        btn = Button.left if button == "left" else Button.right
        self.mouse.press(btn)

    def release(self, button="left"):
        btn = Button.left if button == "left" else Button.right
        self.mouse.release(btn)

    def scroll(self, dx=0, dy=0):
        self.mouse.scroll(dx, dy)

    def position(self):
        return self.mouse.position
