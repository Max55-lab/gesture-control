"""Gesture classification helpers for whole-hand and finger poses."""

import math


def fingers_up_from_landmarks(lm_list, margin_ratio=0.08):
    """Return [thumb, index, middle, ring, pinky] (1=extended)."""
    if not lm_list or len(lm_list) < 21:
        return [0, 0, 0, 0, 0]
    wx, wy = lm_list[0][1], lm_list[0][2]
    scale = math.hypot(lm_list[9][1] - wx, lm_list[9][2] - wy)
    if scale < 1.0:
        scale = 1.0
    margin = margin_ratio * scale

    def dist(i):
        return math.hypot(lm_list[i][1] - wx, lm_list[i][2] - wy)

    fingers = [1 if dist(4) > dist(3) + margin else 0]
    for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18)):
        fingers.append(1 if dist(tip) > dist(pip) + margin else 0)
    return fingers


def extended_count(fingers):
    return sum(1 for f in fingers if f) if fingers else 0


def is_fist(fingers):
    return extended_count(fingers) == 0


def is_open_palm(fingers):
    return fingers == [1, 1, 1, 1, 1]


def is_two_finger_scroll(fingers):
    """Index + middle extended, ring + pinky curled."""
    return (
        fingers[0] == 0
        and fingers[1] == 1
        and fingers[2] == 1
        and fingers[3] == 0
        and fingers[4] == 0
    )


def is_three_finger_flick(fingers):
    """Index, middle and ring extended, thumb and pinky curled."""
    return (
        fingers[0] == 0
        and fingers[1] == 1
        and fingers[2] == 1
        and fingers[3] == 1
        and fingers[4] == 0
    )


def classify_hand_pose(fingers):
    """Human-readable whole-hand pose label."""
    if not fingers or len(fingers) < 5:
        return "NONE"
    if is_open_palm(fingers):
        return "OPEN_PALM"
    if is_fist(fingers):
        return "CLOSED_FIST"
    if fingers == [0, 1, 0, 0, 0]:
        return "POINT"
    if is_two_finger_scroll(fingers):
        return "TWO_FINGERS"
    if fingers == [0, 1, 1, 1, 0]:
        return "THREE_FINGERS_DRAG"
    return f"FINGERS_{''.join(str(x) for x in fingers)}"


def is_move(fingers):
    return (
        fingers[0] == 0
        and fingers[1] == 1
        and fingers[2] == 0
        and fingers[3] == 0
        and fingers[4] == 0
    )


def is_left_click_mode(fingers):
    return (
        fingers[0] == 0
        and fingers[1] == 1
        and fingers[2] == 1
        and fingers[3] == 0
        and fingers[4] == 0
    )


def is_right_click_mode(fingers):
    return (
        fingers[0] == 1
        and fingers[1] == 1
        and fingers[2] == 0
        and fingers[3] == 0
        and fingers[4] == 0
    )


def is_drag_gesture(fingers):
    return (
        fingers[0] == 0
        and fingers[1] == 1
        and fingers[2] == 1
        and fingers[3] == 1
        and fingers[4] == 0
    )


def pinch_distance(lm_list, i1, i2):
    if not lm_list or i1 >= len(lm_list) or i2 >= len(lm_list):
        return 999.0
    x1, y1 = lm_list[i1][1], lm_list[i1][2]
    x2, y2 = lm_list[i2][1], lm_list[i2][2]
    return math.hypot(x2 - x1, y2 - y1)
