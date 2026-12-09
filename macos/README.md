# Gesture Control for Windows (MediaPipe)

Control Windows with your hands and a normal webcam. The app uses MediaPipe
HandLandmarker to find the hand and then sends mouse and keyboard input.
No deep learning training and no GPU needed.

## Setup

1. Install Python 3.10 or newer.
2. Install the packages:

```
pip install mediapipe opencv-python pynput pycaw numpy web3 eth-account
```

`web3` and `eth-account` are only for Web3 mode. The app runs without them.

3. Keep `hand_landmarker.task` in the same folder as `main.py`. It is in this repo.
4. Start the app from the project folder:

```
python main.py
```

The app runs a camera and detection check at start. Then it starts **PAUSED**.
Hold **both open palms** for about 0.8 s to activate.

## Keys

| Key | Action |
| --- | --- |
| `A` | Activate |
| `P` | Pause |
| `T` | Toggle active / paused |
| `Q` or `Esc` | Quit |
| `C` | Calibrate the active box (3 s, move the palm around) |
| `F` | Flip mirror |
| `L` | Lock (ignore all gestures) |
| `D` | Dry-run on / off |
| `G` | Show or hide the Guide window |
| `W` | Web3 mode on / off |
| `M` / `N` / `R` | Media: play-pause / next / previous |

You can also close the preview window with its X button. The app stops and
releases the camera.

Emergency exit: hold **two closed fists** for 5 s.

## Gestures

### One hand

| Gesture | Action |
| --- | --- |
| Open palm, hand still | Move the mouse pointer |
| Open palm, narrow spread, upper part of frame, still | Play-pause (hold still about 0.9 s) |
| Open palm swipe, **top zone** | Switch desktop left / right (`Win+Ctrl+Left/Right`) |
| Open palm swipe, **middle zone** | Snap window left / right |
| Open palm swipe, **bottom zone** | Browser back / forward |
| Open palm swipe **down** | Show desktop (`Win+D`) |
| Thumb + index pinch | Left click. Hold the pinch and move to drag. |
| Thumb + middle pinch | Right click |
| Index and middle up, ring and pinky down | Scroll. The first clear move locks the axis, so it scrolls only up/down or only left/right. |
| Index, middle and ring up, thumb and pinky down, fast side flick | Next window (`Alt+Tab`), or previous window (`Alt+Shift+Tab`) |
| Index only | Move the pointer (same as open palm, more precise) |
| Thumb only | Volume up / down (tilt the thumb) |
| (two hands) Left fist + right open palm, move right hand up/down | Volume up / down (new easy control) |
| Fist (hold about 0.8 s) | Pause |

The frame height sets the swipe zone. Swipe zones in `gestures.json`:

- `swipe_high_y` = 0.35 (top zone is above this line)
- `swipe_low_y` = 0.65 (bottom zone is below this line)

Why zones: a one-hand side swipe and a one-hand swipe back do the same motion.
The height of the hand in the frame tells the app which action you want.

A swipe must be fast, must move in one direction more than the other, and must
stay for 2 frames. This stops one noisy frame from starting an action.
The three-finger flick is separate from scroll, so a sideways scroll shake can
no longer open `Alt+Tab`.

### Two hands

Two hands keep only the gestures that one hand cannot do.

| Gesture | Action |
| --- | --- |
| Open palms, move hands apart / together | Zoom in / out (`Ctrl+wheel`) |
| Open palms, fast wide move | Maximize / restore the window |
| Open palms, high in the frame, hold | Task View (hold about 0.8 s) |
| Both hands make a frame (thumb + index), same height, hold 0.6 s | Screenshot (`Win+Shift+S`) |
| Both hands make a frame in Web3 mode, hold 1.5 s | Confirm prompt (Enter key) |
| Left fist + right open palm, move the right hand up or down | Volume up / down |
| Both index fingers up, hold | Start menu |
| Hands crossed (left hand over right hand), hold | Lock the screen |

Two hands take priority. While a two-hand gesture is running, one-hand
gestures are off. This stops the app from sending two actions at once.

## Configuration

- `config.json`: camera index and size, smoothing, click distance, scroll amount.
- `gestures.json`: `dry_run`, `enable_close_window`, all thresholds.
- `calibration.json`: the active box, neutral pinch, mirror. Press `C` to make it.

### Tuning the swipes

If the swipes feel too hard or too easy, change these values in `gestures.json`:

- `swipe_vx` (default 700) and `swipe_vy` (default 750): swipe speed in pixels per
  second. Lower values are easier to trigger.
- `swipe_high_y` and `swipe_low_y`: the zone lines, as a part of the frame height.

Restart the app after you change `gestures.json`.

### Close window

`enable_close_window` is `false` by default, so a down swipe only shows the
desktop. If you set it to `true`, a down swipe in the top zone sends `Alt+F4`.
That can close a window with unsaved work.

## Guide window

The app opens a second window, `Gesture Guide & How to Use`. It lists every
gesture and the keys. It shows the current state, the current action and the
Web3 profile hash. Press `G` to show or hide it.

## Web3 mode

Press `W` to turn Web3 mode on. The HUD then shows `[W3]`.

- At start the app prints a SHA-256 hash of `gestures.json`. The same settings
always give the same hash. You can use it to check that a profile was not changed.
- The two-hand L-frame then asks for the Enter key as a confirm of a wallet or
dapp prompt. The hold is longer (1.5 s) on purpose.

Optional, from `web3link/guard.py`:

- `verify_signed_session(message, signature, address)`: recover the signer of a
text message and compare the address.
- `check_token_gate(contract, min_balance)`: ERC-20 or ERC-721 `balanceOf` check.

These need `WEB3_RPC_URL` and `GESTURE_WALLET` in the environment, or arguments
to `Web3Guard`. The app does not send any transaction. It only presses Enter in
the active window.

## Dry-run

Set `"dry_run": true` in `gestures.json`, or press `D`. The app detects the
gestures and shows them in the HUD, but sends no input to Windows. Use this to
check detection and to tune thresholds.

## Safety

- The app starts paused. It acts only after you activate it.
- A gesture needs a few frames to confirm before it fires (`confirm_frames`).
- Each action has a cooldown, so a held hand does not repeat an action.
- `L` locks the app. `P` pauses it. Two fists for 5 s exits it.

## HUD

The top bar shows status, mode, hand count and FPS. The second row shows the
detected pose and the finger pattern. The bottom bar shows a short gesture list.

## Test

```
python test_fingers.py
```

The script checks the finger classifier with 8 hand poses and 6 rotations.
It must print `FAILURES: 0`.

## Notes

- MediaPipe Tasks HandLandmarker is used, because `mp.solutions` is not
  available in mediapipe 0.10 and later.
- Mouse and keyboard input: `pynput`.
- Volume: `pycaw`.
- Brightness: PowerShell WMI.
- Pointer smoothing: One Euro filter.
- Calibration: the active box maps a part of the camera picture to the screen.
