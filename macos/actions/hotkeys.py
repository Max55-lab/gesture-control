"""Media and macOS window/desktop hotkey controls."""

import subprocess
import time
from pynput.keyboard import Key, Controller


class HotkeyController:
    def __init__(self):
        self.kb = Controller()

    def _tap_combo(self, keys):
        for k in keys:
            self.kb.press(k)
            time.sleep(0.015)
        for k in reversed(keys):
            self.kb.release(k)
            time.sleep(0.01)

    def _osascript(self, script):
        try:
            subprocess.run(["osascript", "-e", script], capture_output=True, timeout=5)
        except Exception:
            pass

    def play_pause(self):
        self.kb.press(Key.media_play_pause)
        self.kb.release(Key.media_play_pause)

    def next_track(self):
        self.kb.press(Key.media_next)
        self.kb.release(Key.media_next)

    def prev_track(self):
        self.kb.press(Key.media_previous)
        self.kb.release(Key.media_previous)

    def open_start_menu(self):
        # Spotlight
        self._tap_combo([Key.cmd, Key.space])

    def switch_desktop_left(self):
        # macOS Spaces: Ctrl + Left
        self._tap_combo([Key.ctrl, Key.left])

    def switch_desktop_right(self):
        # macOS Spaces: Ctrl + Right
        self._tap_combo([Key.ctrl, Key.right])

    def task_view(self):
        # Mission Control
        self._tap_combo([Key.ctrl, Key.up])

    def alt_tab(self):
        self._tap_combo([Key.cmd, Key.tab])

    def show_desktop(self):
        # Show desktop (F11)
        self.kb.press(Key.f11)
        time.sleep(0.05)
        self.kb.release(Key.f11)

    def maximize_window(self):
        self._tap_combo([Key.ctrl, Key.cmd, Key.f])

    def minimize_window(self):
        self._tap_combo([Key.cmd, Key.m])

    def close_window(self):
        self._tap_combo([Key.cmd, "w"])

    def browser_back(self):
        self._tap_combo([Key.cmd, Key.left])

    def browser_forward(self):
        self._tap_combo([Key.cmd, Key.right])

    def snap_left(self):
        pass

    def snap_right(self):
        pass

    def restore_window(self):
        pass

    def alt_tab_back(self):
        self._tap_combo([Key.cmd, Key.shift, Key.tab])

    def screenshot(self):
        self._tap_combo([Key.cmd, Key.shift, "4"])

    def start_menu(self):
        self.open_start_menu()

    def lock_screen(self):
        self._tap_combo([Key.ctrl, Key.cmd, "q"])

    def press_enter(self):
        self.kb.press(Key.enter)
        time.sleep(0.015)
        self.kb.release(Key.enter)

    def press_esc(self):
        self.kb.press(Key.esc)
        time.sleep(0.015)
        self.kb.release(Key.esc)