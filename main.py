"""Unified Windows hand-gesture PC control app (v2.1 gesture map)."""

import atexit
import json
import math
import os
import sys
import time

import cv2
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from config import load_config, get, CAM_WIDTH, CAM_HEIGHT, CAMERA_INDEX
from capture.camera import Camera
from tracking.hand_tracker import HandTracker
from gestures.one_euro import OneEuroFilter
from gestures.normalizer import (
    hand_scale,
    normalized_pinch,
    palm_center,
    two_hand_horizontal_span_norm,
)
from gestures.calibration import load as load_calib, save as save_calib, map_to_screen
from gestures.classifier import (
    classify_hand_pose,
    extended_count,
    is_fist,
    is_open_palm,
    is_move,
    is_two_finger_scroll,
    is_three_finger_flick,
    is_drag_gesture,
)
from gestures.state import GestureState
from actions.mouse import MouseController
from actions.volume_brightness import VolumeBrightnessController
from actions.hotkeys import HotkeyController
from actions.zoom import ZoomController
from ui.hud import HUD
from ui.guide import GuideWindow
from web3link.guard import Web3Guard, WEB3_AVAILABLE

cfg = load_config()
gpath = os.path.join(BASE_DIR, "gestures.json")
gestures_cfg = {}
if os.path.exists(gpath):
    try:
        with open(gpath, "r", encoding="utf-8") as f:
            gestures_cfg = json.load(f)
    except Exception:
        gestures_cfg = {}


def gget(key, default=None):
    return gestures_cfg.get(key, default)


def tget(name, default):
    return gget("thresholds", {}).get(name, default)


cam_idx = get(cfg, "camera_index", CAMERA_INDEX)
cam_w = get(cfg, "cam_width", CAM_WIDTH)
cam_h = get(cfg, "cam_height", CAM_HEIGHT)
scroll_amount = get(cfg, "scroll_amount", 3)
active_on_start = get(cfg, "active_on_start", False)
dry_run = bool(gget("dry_run", True))
enable_close_window = bool(gget("enable_close_window", False))

confirm_frames = int(tget("confirm_frames", 4))
pause_hold = float(tget("pause_hold", 0.8))
activate_hold = float(tget("activate_hold", 0.8))
play_pause_hold = float(tget("play_pause_hold", 0.9))
play_pause_cd = float(tget("play_pause_cooldown", 2.0))
deadzone_px = int(tget("deadzone_px", 8))
pinch_close_thresh = float(tget("pinch_close", 0.24))
pinch_open_thresh = float(tget("pinch_open", 0.34))
swipe_vx_thresh = float(tget("swipe_vx", 850.0))
swipe_vy_thresh = float(tget("swipe_vy", 900.0))
swipe_high_y = float(tget("swipe_high_y", 0.35))
swipe_low_y = float(tget("swipe_low_y", 0.65))
scroll_step_px = float(tget("scroll_step_px", 22.0))
click_hold_s = float(tget("click_hold_s", 0.25))
click_move_px = float(tget("click_move_px", 22.0))
double_click_s = float(tget("double_click_s", 0.35))
volume_step = float(tget("volume_step", 0.05))
volume_cd = float(tget("volume_cooldown", 0.08))
vol_move_px = float(tget("volume_move_px", 12.0))
zoom_span = float(tget("two_hand_zoom_span", 0.12))
big_span = float(tget("two_hand_big_span", 0.35))
zoom_speed = float(tget("two_hand_zoom_speed", 4.0))
two_vx = float(tget("two_hand_vx", 700.0))
two_vy = float(tget("two_hand_vy", 800.0))
high_y = float(tget("two_hand_high_y", 0.32))
join_span = float(tget("two_hand_join_span", 1.2))
three_vx = float(tget("three_finger_vx", 700.0))
scroll_axis_px = float(tget("scroll_axis_px", 12.0))
web3_hold = float(tget("web3_confirm_hold", 1.5))
task_hold = float(tget("task_view_hold", 0.8))
screenshot_hold = float(tget("screenshot_hold", 0.6))
start_hold = float(tget("start_hold", 0.8))
lock_hold = float(tget("lock_hold", 2.0))

STOP_SPREAD = 0.65
WINDOW = "Gesture Control"


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def velocity(prev, cur, now):
    if prev is None:
        return 0.0, 0.0
    px, py, pt = prev
    dt = now - pt
    if dt <= 0:
        return 0.0, 0.0
    return (cur[0] - px) / dt, (cur[1] - py) / dt


def thumb_direction(lm):
    """+1 thumb points up, -1 thumb points down, 0 neutral."""
    s = hand_scale(lm)
    dy = lm[4][2] - lm[2][2]
    if dy < -0.25 * s:
        return 1
    if dy > 0.25 * s:
        return -1
    return 0


def run_startup_check(cam, tracker):
    frame = None
    for _ in range(5):
        ok, frame = cam.read()
        if not ok or frame is None:
            return False, "camera read failed"
    tracker.find_hands(frame, draw=False)
    return True, "ok"


def main():
    global dry_run
    cam = Camera(cam_idx, cam_w, cam_h, 30).open()
    tracker = HandTracker(max_hands=2, det_conf=0.7, track_conf=0.6)
    ok, msg = run_startup_check(cam, tracker)
    if not ok:
        print("Startup check failed:", msg, flush=True)
        cam.release()
        return
    print("Startup check passed (camera + detection). Starting PAUSED.", flush=True)

    mouse = MouseController()
    vb = VolumeBrightnessController()
    hotkeys = HotkeyController()
    zoom_ctrl = ZoomController()
    filter_x = OneEuroFilter(min_cutoff=1.0, beta=0.03, d_cutoff=1.0)
    filter_y = OneEuroFilter(min_cutoff=1.0, beta=0.03, d_cutoff=1.0)
    filter_pinch = OneEuroFilter(min_cutoff=1.0, beta=0.02, d_cutoff=1.0)
    hud = HUD()
    guide = GuideWindow()
    guard = Web3Guard(gestures_cfg)
    print(f"[Web3] profile SHA-256: {guard.profile_hash[:16]}... "
          f"| web3 installed: {WEB3_AVAILABLE}", flush=True)
    state = GestureState(confirm_frames=confirm_frames)
    state.active = bool(active_on_start)
    calib = load_calib()

    curr_x, curr_y = mouse.position()
    prev_f0 = None
    prev_hands = {}
    prev_two_span = None
    prev_two_t = None
    holds = {}
    prev_scroll = (None, None)
    scroll_axis = None
    web3_mode = False
    palm_still_start = 0.0
    vol2_prev_y = None

    pinch_active = False
    pinch_start_t = 0.0
    pinch_start = (0.0, 0.0)
    pinch_drag = False
    last_click_t = 0.0

    calib_start = 0.0
    screen_w, screen_h = mouse.screen_w, mouse.screen_h
    closed = {"done": False}

    def cleanup():
        """Release camera, window and mouse once, also on Ctrl+C."""
        if closed["done"]:
            return
        closed["done"] = True
        try:
            cam.release()
        except Exception:
            pass
        try:
            cv2.destroyAllWindows()
        except Exception:
            pass
        try:
            if (pinch_drag or state.drag_active) and not dry_run:
                mouse.release("left")
        except Exception:
            pass
        print("Exited.", flush=True)

    atexit.register(cleanup)

    seen = {"alive": False}

    def window_alive():
        """True while the preview window exists. Ignores values before it is shown."""
        try:
            vis = cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE)
        except Exception:
            return True
        if vis >= 1:
            seen["alive"] = True
            return True
        return not seen["alive"]

    def hold(key, cond, now, need):
        if cond:
            if holds.get(key, 0.0) == 0.0:
                holds[key] = now
            if now - holds[key] >= need:
                holds[key] = 0.0
                return True
        else:
            holds[key] = 0.0
        return False

    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)

    print("Unified Gesture Control (v2.1)")
    print("A=activate P=pause Q=quit C=calibrate T=toggle L=lock F=flip D=dry-run")
    print("G=guide W=web3 mode M=play/pause N=next R=prev")

    while True:
        ok, frame = cam.read()
        if not ok or frame is None:
            print("Camera read failed", flush=True)
            break
        h, w, _ = frame.shape
        now = time.time()

        tracker.find_hands(frame, draw=True)
        num_hands = (
            len(tracker._result.hand_landmarks)
            if (tracker._result and tracker._result.hand_landmarks)
            else 0
        )

        hand_data = []
        vel = {}
        for i in range(num_hands):
            lm, bbox = tracker.find_position(frame, hand_no=i, draw=False)
            if not lm:
                hand_data.append(None)
                continue
            tracker.lmList = lm
            fingers = tracker.fingers_up(hand_no=i, mirrored=calib.get("mirror", True))
            p_center = palm_center(lm)
            if p_center:
                cv2.circle(frame, (int(p_center[0]), int(p_center[1])), 8,
                           (0, 255, 255), cv2.FILLED)
                vel[i] = velocity(prev_hands.get(i), p_center, now)
            hand_data.append((lm, fingers, p_center, i))

        key = cv2.waitKey(1) & 0xFF
        if not window_alive():
            print("Window closed. Exiting.", flush=True)
            break
        if key in (ord("q"), 27):
            break
        elif key == ord("a"):
            state.active = True
        elif key == ord("p"):
            state.active = False
        elif key == ord("t"):
            state.active = not state.active
        elif key == ord("l"):
            state.locked = not state.locked
            print("Locked:", state.locked, flush=True)
        elif key == ord("f"):
            calib["mirror"] = not calib.get("mirror", True)
            save_calib(calib)
            print("Mirror:", calib["mirror"], flush=True)
        elif key == ord("d"):
            dry_run = not dry_run
            print("Dry run:", dry_run, flush=True)
        elif key == ord("g"):
            print("Guide visible:", guide.toggle(), flush=True)
        elif key == ord("w"):
            web3_mode = not web3_mode
            print("Web3 mode:", web3_mode, flush=True)
        elif key == ord("m"):
            hotkeys.play_pause()
        elif key == ord("n"):
            hotkeys.next_track()
        elif key == ord("r"):
            hotkeys.prev_track()
        elif key == ord("c"):
            if not state.calibrating:
                state.calibrating = True
                state.calib_samples = []
                calib_start = time.time()
                print("Calibration started (3s). Move whole palm around.", flush=True)
            else:
                state.calibrating = False
                print("Calibration cancelled.", flush=True)

        # Kill-switch: two closed fists held 5s
        fist_count = sum(1 for hd in hand_data if hd is not None and is_fist(hd[1]))
        if fist_count == 2:
            if state.fist_start == 0:
                state.fist_start = time.time()
            elapsed = time.time() - state.fist_start
            cv2.putText(frame, f"EXIT IN: {max(0, 5 - int(elapsed))}s",
                        (w // 2 - 100, h // 2), cv2.FONT_HERSHEY_SIMPLEX,
                        1, (0, 0, 255), 3)
            if elapsed > 5:
                break
        else:
            state.fist_start = 0.0

        state.tick_cooldowns()
        hud.update_fps()

        # Calibration
        if state.calibrating:
            if hand_data and hand_data[0] is not None and hand_data[0][2] is not None:
                lm0, f0, p0, _ = hand_data[0]
                state.calib_samples.append((p0[0], p0[1]))
            if time.time() - calib_start > 3.0:
                state.calibrating = False
                xs = [s[0] for s in state.calib_samples]
                ys = [s[1] for s in state.calib_samples]
                if xs:
                    margin = int(min(w, h) * 0.1)
                    calib["box"] = {
                        "min_x": max(0, min(xs) - margin),
                        "max_x": min(w, max(xs) + margin),
                        "min_y": max(0, min(ys) - margin),
                        "max_y": min(h, max(ys) + margin),
                    }
                save_calib(calib)
                print("Calibration saved:", calib.get("box"), flush=True)
            cv2.putText(frame, "CALIBRATING - move palm around", (10, 80),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 200, 255), 2)

        hud_pose = "NONE"
        hud_fingers = [0, 0, 0, 0, 0]
        if hand_data and hand_data[0] is not None:
            hud_fingers = hand_data[0][1]
            hud_pose = classify_hand_pose(hud_fingers)

        # ---- Paused: activate with two open palms held ----
        if not state.active:
            prev_hands = {}
            prev_two_span = None
            prev_scroll = (None, None)
            palm_still_start = 0.0
            vol2_prev_y = None
            pinch_active = False
            pinch_drag = False
            if state.drag_active:
                if not dry_run:
                    mouse.release("left")
                state.drag_active = False
            both_open = (
                num_hands >= 2 and len(hand_data) >= 2
                and hand_data[0] is not None and hand_data[1] is not None
                and is_open_palm(hand_data[0][1]) and is_open_palm(hand_data[1][1])
            )
            if both_open:
                if state.both_open_hold_start == 0:
                    state.both_open_hold_start = time.time()
                held = time.time() - state.both_open_hold_start
                cv2.putText(frame, f"ACTIVATE IN: {max(0, 1 - int(held))}s",
                            (w // 2 - 120, h // 2), cv2.FONT_HERSHEY_SIMPLEX,
                            1, (0, 255, 0), 3)
                if held > activate_hold:
                    state.active = True
                    state.both_open_hold_start = 0.0
                    print("Activated via two-hand open palm", flush=True)
            else:
                state.both_open_hold_start = 0.0
            out = hud.draw(frame, "PAUSED", False, hud.fps, num_hands, state,
                           dry_run, pose=hud_pose, fingers=hud_fingers,
                           web3=web3_mode)
            cv2.imshow("Gesture Control", out)
            guide.render(False, state.locked, web3_mode, dry_run, "PAUSED",
                         guard.profile_hash)
            continue

        if num_hands == 0:
            prev_hands = {}
            prev_two_span = None
            prev_scroll = (None, None)
            palm_still_start = 0.0
            vol2_prev_y = None
            pinch_active = False
            pinch_drag = False
            if state.drag_active:
                if not dry_run:
                    mouse.release("left")
                state.drag_active = False
            scroll_axis = None
            state.confirm_gesture("NONE")
            out = hud.draw(frame, "No Hand", True, hud.fps, 0, state, dry_run,
                           pose="NONE", fingers=[0, 0, 0, 0, 0],
                           web3=web3_mode)
            cv2.imshow("Gesture Control", out)
            guide.render(True, state.locked, web3_mode, dry_run, "NO_HAND",
                         guard.profile_hash)
            continue

        status = "Ready"
        hd0 = hand_data[0] if hand_data else None
        hands = [hd for hd in hand_data if hd is not None and hd[2] is not None]
        names = tracker.handedness
        two_hand_busy = False

        # ---------------- TWO-HAND GESTURES (priority) ----------------
        if not state.locked and len(hands) >= 2:
            A = hands[0]
            B = hands[1]
            lm_a, f_a, p_a, i_a = A
            lm_b, f_b, p_b, i_b = B
            both_open = is_open_palm(f_a) and is_open_palm(f_b)
            both_frame = f_a == [1, 1, 0, 0, 0] and f_b == [1, 1, 0, 0, 0]
            both_index = f_a == [0, 1, 0, 0, 0] and f_b == [0, 1, 0, 0, 0]
            fist_open_pair = (
                (is_fist(f_a) and extended_count(f_b) >= 3 and p_a[0] < p_b[0])
                or (is_fist(f_b) and extended_count(f_a) >= 3 and p_b[0] < p_a[0])
            )

            crossed = False
            if len(names) > max(i_a, i_b):
                na = names[i_a]
                nb = names[i_b]
                if na and nb and na != nb:
                    leftmost = na if p_a[0] <= p_b[0] else nb
                    dist = math.hypot(p_a[0] - p_b[0], p_a[1] - p_b[1])
                    avg_s = 0.5 * (hand_scale(lm_a) + hand_scale(lm_b))
                    crossed = leftmost == "Right" and dist < 1.6 * max(1.0, avg_s)

            if both_frame:
                two_hand_busy = True
                same_h = abs(p_a[1] - p_b[1]) < h * 0.15
                # Web3 mode: the same pose confirms a prompt, but needs a longer hold.
                if web3_mode:
                    need, tag, cd = web3_hold, "web3_confirm", 2.0
                else:
                    need, tag, cd = screenshot_hold, "screenshot", 1.5
                if hold(tag, same_h, now, need) and state.can_trigger(tag, cd):
                    if not dry_run:
                        if web3_mode:
                            hotkeys.press_enter()
                        else:
                            hotkeys.screenshot()
                    status = "WEB3_CONFIRM" if web3_mode else "SCREENSHOT"
                else:
                    status = "WEB3_HOLD" if web3_mode else "FRAME_HOLD"
            elif both_index:
                two_hand_busy = True
                if hold("start", True, now, start_hold) and state.can_trigger("start", 2.0):
                    if not dry_run:
                        hotkeys.start_menu()
                    status = "START_MENU"
                else:
                    status = "START_HOLD"
            elif crossed:
                two_hand_busy = True
                if hold("lock", True, now, lock_hold) and state.can_trigger("lock", 3.0):
                    if not dry_run:
                        hotkeys.lock_screen()
                    status = "LOCK"
                else:
                    status = "LOCK_HOLD"
            elif both_open:
                two_hand_busy = True
                high = p_a[1] < h * high_y and p_b[1] < h * high_y
                span = two_hand_horizontal_span_norm(lm_a, lm_b)

                acted = False
                if span is not None and prev_two_span is not None and prev_two_t:
                    dt2 = max(1e-3, now - prev_two_t)
                    delta = span - prev_two_span
                    speed = abs(delta) / dt2
                    if abs(delta) > big_span and speed > zoom_speed:
                        if state.can_trigger("maximize", 1.2):
                            if not dry_run:
                                if delta > 0:
                                    hotkeys.maximize_window()
                                else:
                                    hotkeys.restore_window()
                            status = "MAXIMIZE" if delta > 0 else "RESTORE"
                            acted = True
                    elif abs(delta) > zoom_span:
                        if state.can_trigger("zoom", 0.2):
                            steps = 2 if delta > 0 else -2
                            if not dry_run:
                                zoom_ctrl.zoom_window(steps)
                            status = "ZOOM_IN" if steps > 0 else "ZOOM_OUT"
                            acted = True
                if not acted and high:
                    if hold("task", True, now, task_hold) and state.can_trigger(
                        "task_view", 1.3
                    ):
                        if not dry_run:
                            hotkeys.task_view()
                        status = "TASK_VIEW"
                    else:
                        status = "TASK_HOLD"

                prev_two_span = span
                prev_two_t = now
            elif fist_open_pair:
                two_hand_busy = True
                if is_fist(f_a) and extended_count(f_b) >= 3:
                    open_p = p_b
                else:
                    open_p = p_a
                if vol2_prev_y is None:
                    vol2_prev_y = open_p[1]
                    status = "VOL_READY"
                else:
                    dy = vol2_prev_y - open_p[1]
                    if abs(dy) >= vol_move_px and state.can_trigger("vol2", 0.05):
                        cur = vb.get_volume_scalar()
                        newv = clamp(cur + (volume_step if dy > 0 else -volume_step),
                                     0.0, 1.0)
                        if not dry_run:
                            vb.set_volume_scalar(newv)
                        status = "VOLUME_UP" if dy > 0 else "VOLUME_DOWN"
                        vol2_prev_y = open_p[1]
                    else:
                        status = "VOL_HOLD"
                prev_two_span = None
                prev_two_t = None
            else:
                prev_two_span = None
                prev_two_t = None
                vol2_prev_y = None
        else:
            prev_two_span = None
            prev_two_t = None
            vol2_prev_y = None

        # ---------------- SINGLE-HAND GESTURES ----------------
        if hd0 is not None and not two_hand_busy and not state.locked:
            vol2_prev_y = None
            lm0, f0, p0, i0 = hd0
            pose_label = classify_hand_pose(f0)
            f_cnt = extended_count(f0)
            thumb_only = f0 == [1, 0, 0, 0, 0]
            ratio = filter_pinch(normalized_pinch(lm0, 4, 8), now)

            # Pinch / click / drag (thumb + index)
            if pinch_active:
                if not pinch_drag:
                    moved = math.hypot(p0[0] - pinch_start[0], p0[1] - pinch_start[1])
                    if now - pinch_start_t > click_hold_s or moved > click_move_px:
                        if not dry_run:
                            mouse.press("left")
                        pinch_drag = True
                if pinch_drag:
                    sx, sy = map_to_screen(p0[0], p0[1], calib, screen_w, screen_h)
                    curr_x, curr_y = filter_x(sx, now), filter_y(sy, now)
                    if not dry_run:
                        mouse.move(curr_x, curr_y)
                    status = "DRAG"
                if ratio > pinch_open_thresh:
                    if pinch_drag:
                        if not dry_run:
                            mouse.release("left")
                        status = "DROP"
                        pinch_drag = False
                    else:
                        if not dry_run:
                            mouse.click("left")
                        status = "DOUBLE_CLICK" if now - last_click_t <= double_click_s else "LEFT_CLICK"
                        last_click_t = now
                    pinch_active = False
            elif (
                ratio < pinch_close_thresh
                and not is_fist(f0)
                and not thumb_only
            ):
                pinch_active = True
                pinch_start_t = now
                pinch_start = p0
                pinch_drag = False
                status = "PINCH"
            elif is_fist(f0):
                if state.fist_hold_start == 0:
                    state.fist_hold_start = now
                held = now - state.fist_hold_start
                cv2.putText(frame, f"PAUSE IN: {max(0, 1 - int(held))}s",
                            (w // 2 - 100, 80), cv2.FONT_HERSHEY_SIMPLEX,
                            0.8, (0, 0, 255), 2)
                if held > pause_hold:
                    state.active = False
                    state.fist_hold_start = 0.0
                    if state.drag_active:
                        if not dry_run:
                            mouse.release("left")
                        state.drag_active = False
                    status = "PAUSED"
                else:
                    status = "Hold fist to pause"
            else:
                state.fist_hold_start = 0.0

                if thumb_only:
                    direction = thumb_direction(lm0)
                    if direction != 0 and state.can_trigger("volume", volume_cd):
                        cur = vb.get_volume_scalar()
                        newv = clamp(cur + direction * volume_step, 0.0, 1.0)
                        if not dry_run:
                            vb.set_volume_scalar(newv)
                        status = f"VOLUME_{int(newv * 100)}%"
                    else:
                        status = "THUMB_VOLUME"

                elif normalized_pinch(lm0, 4, 12) < pinch_close_thresh:
                    if state.can_trigger("right_click", 0.5):
                        if not dry_run:
                            mouse.click("right")
                        status = "RIGHT_CLICK"

                elif is_three_finger_flick(f0):
                    # Three-finger flick is the only Alt+Tab gesture now.
                    prev_scroll = (None, None)
                    scroll_axis = None
                    vx2 = vel.get(i0, (0.0, 0.0))[0]
                    if abs(vx2) > three_vx and state.seen("alt_tab", True, need=2):
                        if state.can_trigger("alt_tab", 1.0):
                            if not dry_run:
                                if vx2 > 0:
                                    hotkeys.alt_tab()
                                else:
                                    hotkeys.alt_tab_back()
                            status = "ALT_TAB_NEXT" if vx2 > 0 else "ALT_TAB_PREV"
                        else:
                            status = "ALT_TAB_WAIT"
                    else:
                        status = "THREE_FINGERS"

                elif is_two_finger_scroll(f0):
                    # Axis lock: the first clear move picks vertical or
                    # horizontal, so sideways shake cannot switch axis.
                    if prev_scroll[0] is None:
                        prev_scroll = (p0[0], p0[1])
                        scroll_axis = None
                    dx = p0[0] - prev_scroll[0]
                    dy = p0[1] - prev_scroll[1]
                    if scroll_axis is None:
                        if abs(dy) > scroll_axis_px and abs(dy) >= abs(dx):
                            scroll_axis = "V"
                        elif abs(dx) > scroll_axis_px:
                            scroll_axis = "H"
                    if scroll_axis == "V":
                        ty = clamp(int(dy / scroll_step_px), -1, 1)
                        if ty != 0:
                            if not dry_run:
                                mouse.scroll(0, -ty * scroll_amount)
                            prev_scroll = (p0[0], p0[1])
                            status = "SCROLL_UP" if ty < 0 else "SCROLL_DOWN"
                        else:
                            status = "SCROLL_READY"
                    elif scroll_axis == "H":
                        tx = clamp(int(dx / scroll_step_px), -1, 1)
                        if tx != 0:
                            if not dry_run:
                                mouse.scroll(tx * scroll_amount, 0)
                            prev_scroll = (p0[0], p0[1])
                            status = "SCROLL_RIGHT" if tx > 0 else "SCROLL_LEFT"
                        else:
                            status = "SCROLL_READY"
                    else:
                        status = "SCROLL_READY"
                else:
                    prev_scroll = (None, None)
                    scroll_axis = None

                if is_open_palm(f0) and p0 is not None:
                    spread = math.hypot(
                        lm0[20][1] - lm0[8][1], lm0[20][2] - lm0[8][2]
                    ) / hand_scale(lm0)
                    vx, vy = vel.get(i0, (0.0, 0.0))
                    if spread < STOP_SPREAD:
                        # J-09 "stop" hand: still, upper area, play/pause
                        speed = math.hypot(vx, vy)
                        if speed < 80 and p0[1] < 0.6 * h:
                            if palm_still_start == 0:
                                palm_still_start = now
                            if (
                                now - palm_still_start > play_pause_hold
                                and state.can_trigger("playpause", play_pause_cd)
                            ):
                                if not dry_run:
                                    hotkeys.play_pause()
                                status = "PLAY_PAUSE"
                                palm_still_start = 0.0
                            else:
                                status = "STOP_READY"
                        else:
                            palm_still_start = 0.0
                            status = "STOP_MOVE"
                    else:
                        palm_still_start = 0.0
                        sx, sy = map_to_screen(p0[0], p0[1], calib, screen_w, screen_h)
                        if abs(sx - curr_x) < deadzone_px and abs(sy - curr_y) < deadzone_px:
                            sx, sy = curr_x, curr_y
                        curr_x, curr_y = filter_x(sx, now), filter_y(sy, now)
                        if not dry_run:
                            mouse.move(curr_x, curr_y)
                        status = "PALM_MOVE"

                        zone = (
                            "high"
                            if p0[1] < swipe_high_y * h
                            else ("low" if p0[1] > swipe_low_y * h else "mid")
                        )
                        if abs(vx) > swipe_vx_thresh and abs(vx) > 1.5 * abs(vy):
                            # Horizontal swipe: high = desktop, mid = snap, low = back/forward
                            if zone == "high":
                                if state.seen("desktop", True, need=2) and state.can_trigger("desktop", 1.0):
                                    if not dry_run:
                                        if vx > 0:
                                            hotkeys.switch_desktop_right()
                                        else:
                                            hotkeys.switch_desktop_left()
                                    status = "DESKTOP_RIGHT" if vx > 0 else "DESKTOP_LEFT"
                            elif zone == "mid":
                                if state.seen("snap", True, need=2) and state.can_trigger("snap", 1.0):
                                    if not dry_run:
                                        if vx > 0:
                                            hotkeys.snap_right()
                                        else:
                                            hotkeys.snap_left()
                                    status = "SNAP_RIGHT" if vx > 0 else "SNAP_LEFT"
                            else:
                                if state.seen("backfwd", True, need=2) and state.can_trigger("backfwd", 1.0):
                                    if not dry_run:
                                        if vx > 0:
                                            hotkeys.browser_forward()
                                        else:
                                            hotkeys.browser_back()
                                    status = "FORWARD" if vx > 0 else "BACK"
                        elif vy > swipe_vy_thresh and abs(vy) > 1.5 * abs(vx):
                            # Down swipe = show desktop. Alt+F4 is off by default
                            # because a normal down swipe can close a window.
                            if (
                                zone == "high"
                                and enable_close_window
                                and state.seen("close", True, need=2)
                                and state.can_trigger("close", 1.5)
                            ):
                                if not dry_run:
                                    hotkeys.close_window()
                                status = "CLOSE_WINDOW"
                            elif state.seen("show_desktop", True, need=2) and state.can_trigger("show_desktop", 1.2):
                                if not dry_run:
                                    hotkeys.show_desktop()
                                status = "SHOW_DESKTOP"

                elif is_move(f0) and p0 is not None:
                    sx, sy = map_to_screen(p0[0], p0[1], calib, screen_w, screen_h)
                    if abs(sx - curr_x) < deadzone_px and abs(sy - curr_y) < deadzone_px:
                        sx, sy = curr_x, curr_y
                    curr_x, curr_y = filter_x(sx, now), filter_y(sy, now)
                    if not dry_run:
                        mouse.move(curr_x, curr_y)
                    status = "POINT_MOVE"

            if dry_run and f0 != prev_f0:
                print(f"DRY-RUN fingers={f0} ({f_cnt}/5) pose={pose_label} action={status}",
                      flush=True)
                prev_f0 = f0
            state.confirm_gesture(status)

        # Update per-hand history for next frame
        prev_hands = {}
        for hd in hand_data:
            if hd is not None and hd[2] is not None:
                prev_hands[hd[3]] = (hd[2][0], hd[2][1], now)

        if state.locked:
            cv2.putText(frame, "LOCKED", (w - 120, 80),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

        out = hud.draw(frame, status, True, hud.fps, num_hands, state, dry_run,
                       pose=hud_pose, fingers=hud_fingers, web3=web3_mode)
        cv2.imshow("Gesture Control", out)
        guide.render(state.active, state.locked, web3_mode, dry_run, status,
                     guard.profile_hash)

    cleanup()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped by Ctrl+C. Exited.", flush=True)
