"""Calibration: active box mapping, neutral pinch, mirror setting."""

import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALIB_PATH = os.path.join(BASE_DIR, "calibration.json")

DEFAULT = {
    "mirror": True,
    "box": {"min_x": 0, "max_x": 640, "min_y": 0, "max_y": 480},
    "neutral_pinch": 0.35,
    "margin": 0.1,
}


def load():
    if os.path.exists(CALIB_PATH):
        try:
            with open(CALIB_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            merged = dict(DEFAULT)
            merged.update(data)
            if not merged.get("box"):
                merged["box"] = dict(DEFAULT["box"])
            return merged
        except Exception:
            pass
    return dict(DEFAULT)


def save(data):
    try:
        with open(CALIB_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass


def map_to_screen(x, y, calib, screen_w, screen_h):
    box = calib.get("box")
    if not box:
        return x, y
    mx = box["min_x"]
    Mx = box["max_x"]
    my = box["min_y"]
    My = box["max_y"]
    x = max(mx, min(Mx, x))
    y = max(my, min(My, y))
    nx = (x - mx) / max(1.0, (Mx - mx))
    ny = (y - my) / max(1.0, (My - my))
    return nx * (screen_w - 1), ny * (screen_h - 1)
