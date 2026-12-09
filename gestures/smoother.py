"""Smoothing and dead-zone helpers."""

import math


class Smoother:
    def __init__(self, factor=5, jitter_px=3):
        self.factor = factor
        self.jitter_px = jitter_px
        self.prev_x = 0
        self.prev_y = 0
        self.initialized = False

    def reset(self):
        self.initialized = False

    def smooth(self, target_x, target_y):
        if not self.initialized:
            self.prev_x, self.prev_y = target_x, target_y
            self.initialized = True
            return target_x, target_y
        dist = math.hypot(target_x - self.prev_x, target_y - self.prev_y)
        if dist < self.jitter_px:
            target_x, target_y = self.prev_x, self.prev_y
        curr_x = self.prev_x + (target_x - self.prev_x) / self.factor
        curr_y = self.prev_y + (target_y - self.prev_y) / self.factor
        self.prev_x, self.prev_y = curr_x, curr_y
        return curr_x, curr_y
