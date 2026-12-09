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
