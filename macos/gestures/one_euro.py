"""One Euro Filter: smooth slow motion, stay responsive to fast motion."""

import math
import time


class LowPassFilter:
    def __init__(self, alpha):
        self.alpha = alpha
        self.initialized = False
        self.value = 0.0

    def filter(self, value, alpha=None):
        if alpha is not None:
            self.alpha = alpha
        if not self.initialized:
            self.value = value
            self.initialized = True
            return self.value
        self.value = self.alpha * value + (1.0 - self.alpha) * self.value
        return self.value


class OneEuroFilter:
    def __init__(self, min_cutoff=1.0, beta=0.0, d_cutoff=1.0):
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self.x_filter = LowPassFilter(1.0)
        self.dx_filter = LowPassFilter(1.0)
        self.last_time = None

    def _alpha(self, cutoff, dt):
        tau = 1.0 / (2.0 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def __call__(self, x, t=None):
        if t is None:
            t = time.time()
        if self.last_time is None or t - self.last_time <= 0:
            self.last_time = t
            return self.x_filter.filter(x)
        dt = t - self.last_time
        self.last_time = t
        dx = (x - self.x_filter.value) / dt if self.x_filter.initialized else 0.0
        edx = self.dx_filter.filter(dx, self._alpha(self.d_cutoff, dt))
        cutoff = self.min_cutoff + self.beta * abs(edx)
        return self.x_filter.filter(x, self._alpha(cutoff, dt))

    def reset(self):
        self.x_filter.initialized = False
        self.dx_filter.initialized = False
        self.last_time = None
