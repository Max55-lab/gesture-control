"""Separate guide window with the full gesture list and how to use the app."""

import cv2
import numpy as np

WINDOW = "Gesture Guide & How to Use"

SECTIONS = [
    (
        "HOW TO USE",
        (90, 210, 255),
        [
            "1. The app starts PAUSED. This is safe: it sends no input.",
            "2. Hold BOTH open palms for 0.8 s (or press A) to activate.",
            "3. Move the pointer with an open palm, or with the index finger only.",
            "4. Hold a closed fist for 0.8 s (or press P) to pause.",
            "5. G shows or hides this window. W turns Web3 mode on or off. Q quits.",
        ],
    ),
    (
        "ONE HAND - POINTER, CLICKS, PRECISION",
        (120, 240, 150),
        [
            "[1,1,1,1,1] Open palm         -> Move the pointer (smooth filter)",
            "[0,1,0,0,0] Index only        -> Move the pointer, more precise",
            "Thumb + index pinch (short)   -> Left click (two fast = double click)",
            "Thumb + index pinch (hold)    -> Drag. Open the pinch to drop.",
            "Thumb + middle pinch          -> Right click (blocked during a drag)",
            "[0,1,1,0,0] Two fingers       -> Scroll. First move locks one axis.",
        ],
    ),
    (
        "ONE HAND - NAVIGATION, SOUND, WINDOWS",
        (255, 210, 110),
        [
            "[0,1,1,1,0] Three-finger flick -> Alt+Tab (right) / Alt+Shift+Tab (left)",
            "[1,0,0,0,0] Thumb up or down   -> System volume up or down",
            "[1,1,1,1,1] Palm still, upper  -> Play / pause media (hold 0.9 s)",
            "[1,1,1,1,1] Swipe high zone   -> Virtual desktop left / right",
            "[1,1,1,1,1] Swipe middle zone -> Snap window left / right",
            "[1,1,1,1,1] Swipe low zone    -> Browser back / forward",
            "[1,1,1,1,1] Swipe down        -> Show desktop (Win+D)",
        ],
    ),
    (
        "TWO HANDS AND WEB3",
        (215, 160, 255),
        [
            "Both palms, apart or together -> Zoom in / out (Ctrl+wheel)",
            "Both palms, fast wide move    -> Maximize / restore window",
            "Both palms, high, hold 0.8 s  -> Task View",
            "Both L-frames, level, 0.6 s   -> Screenshot (Win+Shift+S)",
            "Both L-frames, Web3 mode (W)  -> Confirm prompt (Enter), hold 1.5 s",
            "Left fist + right open palm    -> Volume: move right hand up/down",
            "Both index fingers, hold 0.8 s-> Start menu",
            "Crossed hands, hold 2.0 s     -> Lock Windows (Win+L)",
            "Two fists, hold 5.0 s         -> Exit the app (kill-switch)",
        ],
    ),
]


class GuideWindow:
    """Draws a text window. Rendering is cheap, so it can run every frame."""

    def __init__(self, width=760, height=720):
        self.width = width
        self.height = height
        self.visible = True

    def toggle(self):
        self.visible = not self.visible
        if not self.visible:
            try:
                cv2.destroyWindow(WINDOW)
            except Exception:
                pass
        return self.visible

    def render(self, active=False, locked=False, web3_mode=False, dry_run=False,
               action="", profile_hash=""):
        if not self.visible:
            return
        canvas = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        canvas[:] = (22, 24, 28)

        cv2.rectangle(canvas, (0, 0), (self.width, 62), (34, 38, 46), -1)
        cv2.putText(canvas, "WINDOWS HAND GESTURE CONTROL - USER GUIDE",
                    (18, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                    (100, 230, 170), 2, cv2.LINE_AA)

        state_txt = "ACTIVE" if active else "PAUSED"
        if locked:
            state_txt += " (INPUT LOCKED)"
        state_col = (80, 230, 110) if (active and not locked) else (70, 140, 255)
        tail = f"WEB3: {'ON' if web3_mode else 'OFF'}"
        if dry_run:
            tail += " | DRY-RUN"
        if profile_hash:
            tail += f" | HASH: {profile_hash[:10]}"
        cv2.putText(canvas, f"State: {state_txt} | Action: {action} | {tail}",
                    (18, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.44,
                    state_col, 1, cv2.LINE_AA)

        y = 88
        for title, colour, items in SECTIONS:
            cv2.rectangle(canvas, (14, y - 16), (self.width - 14, y + 6),
                          (36, 40, 48), -1)
            cv2.putText(canvas, title, (20, y), cv2.FONT_HERSHEY_SIMPLEX,
                        0.5, colour, 1, cv2.LINE_AA)
            y += 22
            for line in items:
                hot = action and action.upper() in line.upper()
                cv2.putText(canvas, line, (24, y), cv2.FONT_HERSHEY_SIMPLEX,
                            0.41, (120, 255, 170) if hot else (215, 220, 228),
                            1, cv2.LINE_AA)
                y += 19
            y += 12

        cv2.rectangle(canvas, (0, self.height - 34), (self.width, self.height),
                      (34, 38, 46), -1)
        cv2.putText(canvas,
                    "Keys: [A] Activate [P] Pause [T] Toggle [L] Lock [G] Guide "
                    "[W] Web3 [D] Dry-run [C] Calibrate [Q/Esc] Quit",
                    (18, self.height - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.38,
                    (175, 190, 210), 1, cv2.LINE_AA)
        cv2.imshow(WINDOW, canvas)
