# Unified Gesture Control (Windows)

## Run
```
cd gesture_lab/unified_app
python main.py
```
Starts in PAUSED mode. Camera + detection startup check runs first.

## Keys
- A activate, P pause, Q/Esc quit, T toggle, L lock, F flip mirror, D dry-run toggle
- V volume mode, B brightness mode, I picture zoom, C calibrate (3s)
- M play/pause, N next, R prev

## Gestures
- Hold fist ~0.8s = pause. Hold both palms open ~0.8s = activate.
- Index only = move (calibrated box + dead-zone + One Euro filter)
- Thumb+index pinch = left click; hold pinch + move = drag
- Thumb+middle pinch = right click
- Index+middle up, ring/pinky curled = scroll (vertical/horizontal)
- Flat hand fast swipe = desktop switch (Win+Ctrl+Left/Right)
- Downward swipe = minimize (Win+Down); close (Alt+F4) only if enable_close_window=true
- Two hands: pinch distance zoom (Ctrl+wheel); both pinch = pan; both open palms = volume
- Two fists held 5s = exit

## Config
- `config.json`: camera, smoothing, click distance.
- `gestures.json`: dry_run, enable_close_window, thresholds, keybinds.
- `calibration.json`: active box, neutral pinch, mirror. Created by pressing C.

## Dry-run
Set `dry_run: true` in gestures.json or press D. Gestures are detected and shown in HUD but no OS input is sent.

## Repo reuse notes
- MediaPipe Tasks HandLandmarker: from mediapipe (tasks API) since mp.solutions unavailable on 0.10+.
- Mouse/keyboard: pynput (from Air-Mouse style repos).
- Volume: pycaw (abdulHamiid7_ai-volume_controller technique).
- Brightness: PowerShell WMI (abdulHamiid7_brightness_controller technique).
- Zoom: Ctrl+wheel via pynput (problemsolvewithridoy_Zoom-Any-Picture technique adapted).
- Smoothing: One Euro Filter (new) replacing plain exponential smoothing.
- Normalization: wrist-to-middle-MCP scale (adapted from hand tracking repos).
- Calibration active box: new, inspired by Air-Mouse repos.

## v2 ideas (frozen for now)
- Virtual keyboard, custom gesture training, multi-monitor mapping, head pose, voice commands.
