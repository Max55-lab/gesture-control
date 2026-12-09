"""Test finger and whole-hand pose detection across rotations."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gestures.classifier import (
    fingers_up_from_landmarks,
    classify_hand_pose,
    is_two_finger_scroll,
    is_open_palm,
    is_fist,
)
from gestures.normalizer import palm_center


def make_hand(pose, angle_deg):
    """Place joints at given distance from wrist along one direction."""
    wx, wy = 320.0, 240.0
    phi = math.radians(angle_deg)
    lm = [[i, wx, wy] for i in range(21)]
    for idx, r in pose.items():
        lm[idx][1] = wx + r * math.cos(phi)
        lm[idx][2] = wy + r * math.sin(phi)
    return lm


MCP = {5: 60, 9: 60, 13: 58, 17: 55, 2: 35}
PIP = {6: 95, 10: 100, 14: 90, 18: 80, 3: 70}
TIP_EXT = {4: 105, 8: 140, 12: 150, 16: 130, 20: 115}
TIP_CURL = {4: 45, 8: 50, 12: 55, 16: 50, 20: 45}


def build(tips):
    pose = {}
    pose.update(MCP)
    pose.update(PIP)
    pose.update(tips)
    return pose


POSES = {
    "open_palm": (build(TIP_EXT), [1, 1, 1, 1, 1], "OPEN_PALM"),
    "fist": (build(TIP_CURL), [0, 0, 0, 0, 0], "CLOSED_FIST"),
    "index_only": (build({**TIP_CURL, 8: 140}), [0, 1, 0, 0, 0], "POINT"),
    "thumb_index": (build({**TIP_CURL, 4: 105, 8: 140}), [1, 1, 0, 0, 0], "FINGERS_11000"),
    "index_middle": (build({**TIP_CURL, 8: 140, 12: 150}), [0, 1, 1, 0, 0], "TWO_FINGERS"),
    "index_pinky": (build({**TIP_CURL, 8: 140, 20: 115}), [0, 1, 0, 0, 1], "FINGERS_01001"),
    "thumb_pinky": (build({**TIP_CURL, 4: 105, 20: 115}), [1, 0, 0, 0, 1], "FINGERS_10001"),
    "drag": (build({**TIP_CURL, 8: 140, 12: 150, 16: 130}), [0, 1, 1, 1, 0], "THREE_FINGERS_DRAG"),
}

ANGLES = [0, 45, 90, 135, 180, 270]
failures = 0

for name, (pose, expected, expected_label) in POSES.items():
    for angle in ANGLES:
        lm = make_hand(pose, angle)
        got = fingers_up_from_landmarks(lm)
        label = classify_hand_pose(got)
        pc = palm_center(lm)
        if got != expected or label != expected_label or pc is None:
            failures += 1
            print(f"FAIL {name} at {angle}deg: got {got}/{label} expected {expected}/{expected_label}")
        if name == "open_palm" and not is_open_palm(got):
            failures += 1
        if name == "fist" and not is_fist(got):
            failures += 1
        if name == "index_middle" and not is_two_finger_scroll(got):
            failures += 1

print("FAILURES:", failures)
sys.exit(1 if failures else 0)
