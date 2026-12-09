"""HUD overlay drawing."""

import time
import cv2


class HUD:
    def __init__(self):
        self.fps_prev = time.time()
        self.fps = 0.0

    def update_fps(self):
        now = time.time()
        dt = now - self.fps_prev
        if dt > 0:
            self.fps = 1.0 / dt
        self.fps_prev = now

    def draw(
        self,
        img,
        status,
        active,
        fps=None,
        num_hands=0,
        state=None,
        dry_run=False,
        pose="NONE",
        fingers=None,
        web3=False,
    ):
        h, w = img.shape[:2]
        if fps is None:
            fps = self.fps
        overlay = img.copy()
        cv2.rectangle(overlay, (0, 0), (w, 64), (15, 15, 15), -1)
        cv2.addWeighted(overlay, 0.6, img, 0.4, 0, img)

        color = (0, 220, 0) if active else (0, 80, 220)
        label = "ACTIVE" if active else "PAUSED"
        if state is not None and getattr(state, "calibrating", False):
            label = "CALIBRATING"
            color = (0, 200, 255)

        cv2.putText(
            img,
            f"STATUS: {label}",
            (10, 26),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2,
            cv2.LINE_AA,
        )
        mode_txt = f"{status} [DRY-RUN]" if dry_run else status
        if web3:
            mode_txt += " [W3]"
        cv2.putText(
            img,
            f"ACT: {mode_txt}",
            (205, 26),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (220, 220, 220),
            2,
            cv2.LINE_AA,
        )
        cv2.putText(
            img,
            f"Hands:{num_hands}",
            (465, 26),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (200, 200, 255),
            2,
            cv2.LINE_AA,
        )
        cv2.putText(
            img,
            f"FPS {int(fps)}",
            (w - 88, 26),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (80, 220, 80),
            2,
            cv2.LINE_AA,
        )

        f_bits = "".join(str(x) for x in fingers) if fingers else "00000"
        f_cnt = sum(fingers) if fingers else 0
        gesture_txt = f"Pose: {pose} ({f_cnt}/5 [{f_bits}])"
        if state is not None:
            if getattr(state, "locked", False):
                gesture_txt += "  LOCKED"
            if getattr(state, "click_cooldown", 0) > 0:
                gesture_txt += f" clk:{state.click_cooldown}"
            if getattr(state, "scroll_cooldown", 0) > 0:
                gesture_txt += f" scr:{state.scroll_cooldown}"

        cv2.putText(
            img,
            gesture_txt,
            (10, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (180, 235, 180),
            1,
            cv2.LINE_AA,
        )

        overlay2 = img.copy()
        cv2.rectangle(overlay2, (0, h - 88), (w, h), (15, 15, 15), -1)
        cv2.addWeighted(overlay2, 0.6, img, 0.4, 0, img)
        cv2.putText(
            img,
            f"Detected now: {mode_txt}",
            (6, h - 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.46,
            (120, 255, 170),
            1,
            cv2.LINE_AA,
        )
        lines = [
            "2H: apart/close=zoom | high=taskview | frame=shot(web3=confirm) | index=start | crossed=lock | Lfist+Ropen=volume",
            "1H palm=move | up/down=scroll | pinch=click/drag | swipe up=taskview left/right=desktop down=minimize | fist=pause",
            "Keys: A act | P pause | G guide | W web3 | L lock | Q quit",
        ]
        for i, t in enumerate(lines):
            cv2.putText(
                img,
                t,
                (6, h - 48 + i * 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.38,
                (170, 170, 170),
                1,
                cv2.LINE_AA,
            )
        return img
