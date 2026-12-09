"""Zoom control: picture overlay + active-window (Ctrl+wheel)."""

import os
import time

import cv2
from pynput.keyboard import Key, Controller as KController
from pynput.mouse import Controller as MController

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class ZoomController:
    def __init__(self):
        self.kb = KController()
        self.mouse = MController()
        self.picture = None
        pic_path = os.path.join(APP_DIR, "one.jpg")
        try:
            if os.path.exists(pic_path):
                self.picture = cv2.imread(pic_path)
        except Exception:
            self.picture = None

    def zoom_window(self, delta_steps):
        """Send Ctrl+wheel to the active window/app."""
        if delta_steps == 0:
            return
        self.kb.press(Key.ctrl)
        time.sleep(0.02)
        try:
            self.mouse.scroll(0, delta_steps)
        finally:
            self.kb.release(Key.ctrl)

    def picture_zoom(self, img, scale, cx, cy):
        """Return image with picture overlaid zoomed (for picture mode)."""
        if self.picture is None:
            return img
        h, w = img.shape[:2]
        src = self.picture
        h1, w1 = src.shape[:2]
        new_h = max(2, ((h1 + scale) // 2) * 2)
        new_w = max(2, ((w1 + scale) // 2) * 2)
        try:
            resized = cv2.resize(src, (new_w, new_h))
            y0 = cy - new_h // 2
            x0 = cx - new_w // 2
            y1 = y0 + new_h
            x1 = x0 + new_w
            if y0 >= 0 and x0 >= 0 and y1 <= h and x1 <= w:
                img[y0:y1, x0:x1] = resized
        except Exception:
            pass
        return img
