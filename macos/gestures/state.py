"""State machine with confirmation and cooldowns."""

import time


class GestureState:
    def __init__(self, confirm_frames=4):
        self.active = False
        self.locked = False
        self.drag_active = False
        self.click_cooldown = 0
        self.scroll_cooldown = 0
        self.fist_start = 0.0
        self.fist_hold_start = 0.0
        self.both_open_hold_start = 0.0

        self.confirm_frames = confirm_frames
        self.candidate = None
        self.candidate_count = 0
        self.current_gesture = "NONE"

        self.cooldowns = {}
        self.frames = {}
        self.calibrating = False
        self.calib_samples = []

    def tick_cooldowns(self):
        if self.click_cooldown > 0:
            self.click_cooldown -= 1
        if self.scroll_cooldown > 0:
            self.scroll_cooldown -= 1

    def can_trigger(self, name, cooldown_s):
        last = self.cooldowns.get(name, 0.0)
        if time.time() - last >= cooldown_s:
            self.cooldowns[name] = time.time()
            return True
        return False

    def seen(self, name, cond, need=None):
        """Count frames a condition holds. True once it reaches `need` frames.

        Use this before a system action fires, so one noisy frame cannot
        trigger it. The counter resets after it fires, and when cond is False.
        """
        need = self.confirm_frames if need is None else max(1, int(need))
        if not cond:
            self.frames[name] = 0
            return False
        self.frames[name] = self.frames.get(name, 0) + 1
        if self.frames[name] >= need:
            self.frames[name] = 0
            return True
        return False

    def confirm_gesture(self, gesture):
        """Return committed gesture only after N consecutive frames."""
        if gesture == self.candidate:
            self.candidate_count += 1
        else:
            self.candidate = gesture
            self.candidate_count = 1
        if self.candidate_count >= self.confirm_frames:
            self.current_gesture = gesture
            return gesture
        return self.current_gesture
