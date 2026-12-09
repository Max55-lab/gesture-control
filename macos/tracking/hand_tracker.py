"""Hand tracking using MediaPipe Tasks API (HandLandmarker)."""

import cv2
import mediapipe as mp
import os
import urllib.request

MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
MODEL_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "hand_landmarker.task",
)

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
]

FINGER_TIP_IDS = [4, 8, 12, 16, 20]


def ensure_model():
    if not os.path.exists(MODEL_PATH):
        print("Downloading hand landmarker model (~5MB)...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("Model downloaded.")


class HandTracker:
    def __init__(self, max_hands=2, det_conf=0.7, track_conf=0.6):
        ensure_model()
        self.max_hands = max_hands
        self.lmList = []
        self._result = None
        self.handedness = []
        self.tip_ids = FINGER_TIP_IDS

        base_options = mp.tasks.BaseOptions(model_asset_path=MODEL_PATH)
        options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=max_hands,
            min_hand_detection_confidence=det_conf,
            min_hand_presence_confidence=det_conf,
            min_tracking_confidence=track_conf,
            running_mode=mp.tasks.vision.RunningMode.IMAGE,
        )
        self.detector = mp.tasks.vision.HandLandmarker.create_from_options(options)

    def find_hands(self, img, draw=True):
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)
        self._result = self.detector.detect(mp_image)

        self.handedness = []
        if self._result.handedness:
            for h in self._result.handedness:
                self.handedness.append(h[0].category_name)

        if draw and self._result.hand_landmarks:
            h, w, _ = img.shape
            for hand_landmarks in self._result.hand_landmarks:
                pts = [(int(lm.x * w), int(lm.y * h)) for lm in hand_landmarks]
                for a, b in HAND_CONNECTIONS:
                    cv2.line(img, pts[a], pts[b], (0, 210, 90), 2)
                for pt in pts:
                    cv2.circle(img, pt, 4, (255, 60, 220), cv2.FILLED)
        return img

    def find_position(self, img, hand_no=0, draw=False):
        self.lmList = []
        bbox = []
        if not self._result or not self._result.hand_landmarks:
            return self.lmList, bbox
        if hand_no >= len(self._result.hand_landmarks):
            return self.lmList, bbox

        h, w, _ = img.shape
        hand = self._result.hand_landmarks[hand_no]
        x_list, y_list = [], []
        for idx, lm in enumerate(hand):
            cx, cy = int(lm.x * w), int(lm.y * h)
            x_list.append(cx)
            y_list.append(cy)
            self.lmList.append([idx, cx, cy])
        if x_list:
            bbox = (min(x_list), min(y_list), max(x_list), max(y_list))
        if draw:
            cv2.rectangle(
                img,
                (bbox[0] - 20, bbox[1] - 20),
                (bbox[2] + 20, bbox[3] + 20),
                (0, 255, 0),
                2,
            )
        return self.lmList, bbox

    def fingers_up(self, hand_no=0, mirrored=True):
        from gestures.classifier import fingers_up_from_landmarks
        return fingers_up_from_landmarks(self.lmList)
