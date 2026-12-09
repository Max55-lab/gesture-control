"""Media and Windows desktop/window/app hotkey controls."""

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
        """Open Windows Start menu to launch any app."""
        self.kb.press(Key.cmd)
        time.sleep(0.02)
        self.kb.release(Key.cmd)

    def switch_desktop_left(self):
        """Win + Ctrl + Left Arrow."""
        self._tap_combo([Key.cmd, Key.ctrl, Key.left])

    def switch_desktop_right(self):
        """Win + Ctrl + Right Arrow."""
        self._tap_combo([Key.cmd, Key.ctrl, Key.right])

    def task_view(self):
        """Win + Tab (windows + virtual desktops overview)."""
        self._tap_combo([Key.cmd, Key.tab])

    def alt_tab(self):
        """Alt + Tab."""
        self._tap_combo([Key.alt, Key.tab])

    def show_desktop(self):
        """Win + D."""
        self._tap_combo([Key.cmd, "d"])

    def maximize_window(self):
        """Win + Up Arrow."""
        self._tap_combo([Key.cmd, Key.up])

    def minimize_window(self):
        """Win + Down Arrow."""
        self._tap_combo([Key.cmd, Key.down])

    def close_window(self):
        """Alt + F4."""
        self._tap_combo([Key.alt, Key.f4])

    def browser_back(self):
        """Alt + Left Arrow."""
        self._tap_combo([Key.alt, Key.left])

    def browser_forward(self):
        """Alt + Right Arrow."""
        self._tap_combo([Key.alt, Key.right])

    def snap_left(self):
        """Win + Left Arrow."""
        self._tap_combo([Key.cmd, Key.left])

    def snap_right(self):
        """Win + Right Arrow."""
        self._tap_combo([Key.cmd, Key.right])

    def restore_window(self):
        """Win + Down Arrow."""
        self._tap_combo([Key.cmd, Key.down])

    def alt_tab_back(self):
        """Alt + Shift + Tab."""
        self._tap_combo([Key.alt, Key.shift, Key.tab])

    def screenshot(self):
        """Win + Shift + S (Snipping Tool)."""
        self._tap_combo([Key.cmd, Key.shift, "s"])

    def start_menu(self):
        """Open the Start menu."""
        self.kb.press(Key.cmd)
        time.sleep(0.02)
        self.kb.release(Key.cmd)

    def lock_screen(self):
        """Win + L."""
        self._tap_combo([Key.cmd, "l"])

    def press_enter(self):
        """Confirm selection in Task View or dialog."""
        self.kb.press(Key.enter)
        time.sleep(0.015)
        self.kb.release(Key.enter)

    def press_esc(self):
        """Dismiss Task View or menu."""
        self.kb.press(Key.esc)
        time.sleep(0.015)
        self.kb.release(Key.esc)
