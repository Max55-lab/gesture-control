"""Configuration for the unified gesture control app."""

import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "hand_landmarker.task")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

CAMERA_INDEX = 0
CAM_WIDTH = 640
CAM_HEIGHT = 480
CAM_FPS = 30

MAX_HANDS = 2
DET_CONF = 0.7
TRACK_CONF = 0.6

FRAME_REDUCTION = 60
SMOOTH_FACTOR = 5
JITTER_PX = 3
CLICK_DIST = 38
SCROLL_AMOUNT = 3
SCROLL_COOLDOWN_FRAMES = 12
CLICK_COOLDOWN_FRAMES = 18

DEFAULT_ACTIVE = False

DEFAULT_CONFIG = {
    "camera_index": CAMERA_INDEX,
    "cam_width": CAM_WIDTH,
    "cam_height": CAM_HEIGHT,
    "active_on_start": False,
    "frame_reduction": FRAME_REDUCTION,
    "smoothing": SMOOTH_FACTOR,
    "click_dist": CLICK_DIST,
    "scroll_amount": SCROLL_AMOUNT,
}


def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(DEFAULT_CONFIG, f, indent=2)
    return dict(DEFAULT_CONFIG)


def get(cfg, key, default=None):
    return cfg.get(key, default)
