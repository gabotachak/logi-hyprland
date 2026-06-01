#!/usr/bin/env python3
"""
Logitech M720 gesture button → Hyprland workspace switcher.

The M720 gesture button emits Ctrl+Alt+Tab as an instant key burst (~1ms).
CTRL UP fires almost immediately after CTRL DOWN regardless of how long the
button is physically held. We debounce: a CTRL UP within BURST_MS of the
CTRL DOWN is treated as part of the burst and ignored. A CTRL UP that arrives
after BURST_MS means the user has actually released the button → disarm.

Timeline:
  button pressed  → CTRL DOWN → arm + grab (cursor freezes)
  [move mouse]    → REL_X accumulates → workspace switches on ±THRESHOLD_PX
  button released → CTRL UP (if > BURST_MS since arm) → disarm + ungrab

Usage:
    python3 mouse_gestures.py           # run daemon
    python3 mouse_gestures.py --detect  # print all events (keys + mouse)
"""

import sys
import time
import signal
import threading
import subprocess
from evdev import InputDevice, ecodes
import evdev

# ── Config ────────────────────────────────────────────────────────────────────
DEVICE_NAME   = "Logitech M720 Triathlon"
GESTURE_KEY   = ecodes.KEY_LEFTCTRL   # 29 — first key in gesture burst
THRESHOLD_PX  = 80      # pixels of movement to trigger one workspace switch
BURST_MS      = 80      # CTRL UP within this window = burst noise, ignore it
IDLE_SEC      = 2.0     # disarm automatically after this much idle (no movement)
# ─────────────────────────────────────────────────────────────────────────────


def find_device(name: str) -> InputDevice:
    for path in evdev.list_devices():
        dev = InputDevice(path)
        if dev.name == name:
            return dev
    raise RuntimeError(f"Device '{name}' not found. Is the mouse connected?")


def switch_workspace(direction: str):
    lua = "hl.dsp.focus({ workspace = '+1' })" if direction == "next" \
        else "hl.dsp.focus({ workspace = '-1' })"
    subprocess.run(["hyprctl", "dispatch", lua], check=False)


def run_daemon():
    dev = find_device(DEVICE_NAME)
    print(f"Listening on {dev.path} ({dev.name})")
    print(f"Threshold: ±{THRESHOLD_PX}px  |  Burst debounce: {BURST_MS}ms  |  Idle disarm: {IDLE_SEC}s")

    armed      = False
    grabbed    = False
    x_accum    = 0
    arm_time   = 0.0
    idle_timer = None

    def _ungrab():
        nonlocal grabbed
        if grabbed:
            try:
                dev.ungrab()
            except Exception:
                pass
            grabbed = False

    def disarm(reason=""):
        nonlocal armed, x_accum
        if not armed:
            return
        armed   = False
        x_accum = 0
        _ungrab()
        print(f"  [disarmed{' — ' + reason if reason else ''}]")

    def arm():
        nonlocal armed, grabbed, x_accum, arm_time
        armed     = True
        x_accum   = 0
        arm_time  = time.monotonic()
        if not grabbed:
            dev.grab()
            grabbed = True
        reset_idle_timer()
        print("  [armed — cursor frozen, move left/right]")

    def reset_idle_timer():
        nonlocal idle_timer
        if idle_timer:
            idle_timer.cancel()
        idle_timer = threading.Timer(IDLE_SEC, lambda: disarm("idle timeout"))
        idle_timer.daemon = True
        idle_timer.start()

    def cleanup(sig=None, frame=None):
        disarm()
        sys.exit(0)

    signal.signal(signal.SIGINT, cleanup)
    signal.signal(signal.SIGTERM, cleanup)

    for event in dev.read_loop():
        if event.type == ecodes.EV_KEY and event.code == GESTURE_KEY:
            if event.value == 1:                          # CTRL DOWN → arm
                arm()
            elif event.value == 0 and armed:              # CTRL UP
                elapsed_ms = (time.monotonic() - arm_time) * 1000
                if elapsed_ms > BURST_MS:                 # real release
                    disarm("button released")
                # else: burst noise, ignore

        elif event.type == ecodes.EV_REL and event.code == ecodes.REL_X and armed:
            x_accum += event.value
            if x_accum > THRESHOLD_PX:
                switch_workspace("next")
                print("  → next workspace  (keep holding to swipe again)")
                x_accum = 0
                reset_idle_timer()
            elif x_accum < -THRESHOLD_PX:
                switch_workspace("prev")
                print("  ← prev workspace  (keep holding to swipe again)")
                x_accum = 0
                reset_idle_timer()


def run_detect():
    dev = find_device(DEVICE_NAME)
    print(f"Detecting events on {dev.path} ({dev.name})")
    print("Press gesture button and move mouse. Ctrl+C to stop.\n")

    for event in dev.read_loop():
        if event.type == ecodes.EV_KEY:
            action = {1: "DOWN", 0: "UP", 2: "HOLD"}.get(event.value, str(event.value))
            name = ecodes.KEY.get(event.code, f"code={event.code}")
            print(f"  KEY  code={event.code:4d}  {name:<20s}  {action}")

        elif event.type == ecodes.EV_REL and event.code == ecodes.REL_X:
            print(f"  REL_X  {event.value:+d}")


if __name__ == "__main__":
    if "--detect" in sys.argv:
        run_detect()
    else:
        run_daemon()
