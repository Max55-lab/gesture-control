"""Volume control on macOS via osascript."""

import subprocess


class VolumeBrightnessController:
    def __init__(self):
        pass

    def set_volume_scalar(self, value):
        value = max(0.0, min(1.0, float(value)))
        percent = int(round(value * 100))
        try:
            subprocess.run(
                ["osascript", "-e", f"set volume output volume {percent}"],
                capture_output=True,
                timeout=5,
            )
        except Exception:
            pass

    def get_volume_scalar(self):
        try:
            out = subprocess.run(
                ["osascript", "-e", "output volume of (get volume settings)"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            return int(out.stdout.strip()) / 100.0
        except Exception:
            return 0.5

    def set_brightness(self, percent):
        # macOS brightness needs a third-party tool; not implemented.
        pass