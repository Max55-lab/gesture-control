"""Normalize hand landmarks by hand scale (wrist -> middle MCP) and palm center."""

import math


def hand_scale(lm_list):
    """Distance between wrist (0) and middle finger MCP (9)."""
    if not lm_list or len(lm_list) < 10:
        return 1.0
    x0, y0 = lm_list[0][1], lm_list[0][2]
    x9, y9 = lm_list[9][1], lm_list[9][2]
    d = math.hypot(x9 - x0, y9 - y0)
    return d if d > 1.0 else 1.0


def palm_center(lm_list):
    """Average of wrist (0) and MCP knuckles (5, 9, 13, 17) for whole-hand tracking."""
    if not lm_list or len(lm_list) < 18:
        return None
    ids = (0, 5, 9, 13, 17)
    cx = sum(lm_list[i][1] for i in ids) / len(ids)
    cy = sum(lm_list[i][2] for i in ids) / len(ids)
    return (cx, cy)


def normalize_landmarks(lm_list):
    """Return list of (nx, ny) normalized by hand scale, origin at wrist."""
    if not lm_list:
        return []
    scale = hand_scale(lm_list)
    wx, wy = lm_list[0][1], lm_list[0][2]
    return [((lm[1] - wx) / scale, (lm[2] - wy) / scale) for lm in lm_list]


def normalized_pinch(lm_list, i1, i2):
    """Pinch distance normalized by hand scale (dimensionless ratio)."""
    if not lm_list or i1 >= len(lm_list) or i2 >= len(lm_list):
        return 999.0
    scale = hand_scale(lm_list)
    d = math.hypot(
        lm_list[i2][1] - lm_list[i1][1], lm_list[i2][2] - lm_list[i1][2]
    )
    return d / scale


def two_hand_horizontal_span_norm(lm_a, lm_b):
    """Horizontal distance between two palm centers normalized by average hand scale."""
    pa = palm_center(lm_a)
    pb = palm_center(lm_b)
    if not pa or not pb:
        return None
    avg_scale = max(1.0, (hand_scale(lm_a) + hand_scale(lm_b)) * 0.5)
    return abs(pb[0] - pa[0]) / avg_scale
