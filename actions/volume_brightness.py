"""Volume (pycaw) and brightness (WMI via PowerShell) control."""

import subprocess
from pycaw.pycaw import AudioUtilities


class VolumeBrightnessController:
    def __init__(self):
        self.device = AudioUtilities.GetSpeakers()
        self.volume = self.device.EndpointVolume

    def set_volume_scalar(self, value):
        value = max(0.0, min(1.0, float(value)))
        self.volume.SetMasterVolumeLevelScalar(value, None)

    def get_volume_scalar(self):
        return self.volume.GetMasterVolumeLevelScalar()

    def set_brightness(self, percent):
        percent = max(0, min(100, int(percent)))
        try:
            subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-Command",
                    f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1, {percent})",
                ],
                capture_output=True,
                timeout=5,
            )
        except Exception:
            pass
