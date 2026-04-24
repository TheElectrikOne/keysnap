#!/usr/bin/env python3
"""
KeySnap - SOCD (Simultaneous Opposing Cardinal Directions) resolver
Intercepts conflicting directional inputs and applies last-input-wins logic.

Note: Some anti-cheat systems (EAC, BattlEye, Vanguard) may detect OS-level
keyboard hooks. VAC-protected games are generally fine. Run as Administrator
for best compatibility with elevated game processes.
"""

import sys
import os
import json
import threading
import ctypes
import keyboard
import pystray
from pystray import MenuItem as item
from PIL import Image, ImageDraw

APP_NAME = "KeySnap"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
ICON_PATH = os.path.join(BASE_DIR, "icon.ico")

DEFAULT_CONFIG = {
    "socd_pairs": [
        ["a", "d"],
        ["left", "right"],
        ["w", "s"],
        ["up", "down"]
    ],
    "start_enabled": True
}


def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH) as f:
                return json.load(f)
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()


def build_socd_map(pairs):
    m = {}
    for pair in pairs:
        a, b = pair[0].lower(), pair[1].lower()
        m[a] = b
        m[b] = a
    return m


def generate_icon(active=True):
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    bg = (15, 15, 30, 255)
    accent = (0, 210, 255, 255) if active else (80, 80, 80, 200)

    draw.ellipse([1, 1, 62, 62], fill=bg, outline=accent, width=3)

    # Lightning bolt
    bolt = [(32, 6), (18, 36), (29, 34), (20, 59), (46, 28), (34, 30), (44, 6)]
    draw.polygon(bolt, fill=accent)

    return img


def save_icon():
    if not os.path.exists(ICON_PATH):
        img = generate_icon(active=True)
        img.save(ICON_PATH, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])


class KeySnapApp:
    def __init__(self):
        config = load_config()
        self.socd_map = build_socd_map(config.get("socd_pairs", DEFAULT_CONFIG["socd_pairs"]))
        self.enabled = config.get("start_enabled", True)
        self.held = set()
        self.suppressed = set()
        self.hook_ref = None
        self.lock = threading.Lock()
        self.tray = None

    # ── SOCD hook ────────────────────────────────────────────────────────────

    def _handle_event(self, event):
        if event.is_injected:
            return  # ignore our own re-injected events

        key = event.name.lower() if event.name else ""
        is_down = event.event_type == keyboard.KEY_DOWN

        if key not in self.socd_map:
            # Not a SOCD key — pass through unchanged
            if is_down:
                keyboard.press(event.name)
            else:
                keyboard.release(event.name)
            return

        opposing = self.socd_map[key]

        with self.lock:
            if is_down:
                self.held.add(key)
                if opposing in self.held:
                    # Conflict: suppress opposing, activate current
                    if opposing not in self.suppressed:
                        self.suppressed.add(opposing)
                        keyboard.release(opposing)
                    self.suppressed.discard(key)
                    keyboard.press(key)
                else:
                    self.suppressed.discard(key)
                    keyboard.press(key)
            else:
                self.held.discard(key)
                was_suppressed = key in self.suppressed
                self.suppressed.discard(key)

                if not was_suppressed:
                    keyboard.release(key)

                # Re-activate opposing if it's still held and was suppressed
                if opposing in self.held and opposing in self.suppressed:
                    self.suppressed.discard(opposing)
                    keyboard.press(opposing)

    def _start_hook(self):
        self.hook_ref = keyboard.hook(self._handle_event, suppress=True)

    def _stop_hook(self):
        if self.hook_ref:
            keyboard.unhook(self.hook_ref)
            self.hook_ref = None
        with self.lock:
            self.held.clear()
            self.suppressed.clear()

    # ── Tray ─────────────────────────────────────────────────────────────────

    def _toggle(self, icon, menu_item):
        self.enabled = not self.enabled
        if self.enabled:
            self._start_hook()
        else:
            self._stop_hook()
        icon.icon = generate_icon(self.enabled)
        icon.title = f"{APP_NAME} — {'ON' if self.enabled else 'OFF'}"
        self._refresh_menu(icon)

    def _refresh_menu(self, icon):
        status_label = f"SOCD: {'Active ✓' if self.enabled else 'Paused'}"
        icon.menu = pystray.Menu(
            item(status_label, self._toggle, default=True),
            pystray.Menu.SEPARATOR,
            item("Exit", self._exit),
        )

    def _exit(self, icon, menu_item):
        self._stop_hook()
        icon.stop()

    # ── Entry point ───────────────────────────────────────────────────────────

    def run(self):
        if sys.platform == "win32":
            try:
                if not ctypes.windll.shell32.IsUserAnAdmin():
                    ctypes.windll.shell32.ShellExecuteW(
                        None, "runas", sys.executable, " ".join(sys.argv), None, 1
                    )
                    sys.exit(0)
            except Exception:
                pass  # already elevated or UAC unavailable

        save_icon()

        if self.enabled:
            self._start_hook()

        status_label = f"SOCD: {'Active ✓' if self.enabled else 'Paused'}"
        self.tray = pystray.Icon(
            APP_NAME,
            generate_icon(self.enabled),
            f"{APP_NAME} — {'ON' if self.enabled else 'OFF'}",
            menu=pystray.Menu(
                item(status_label, self._toggle, default=True),
                pystray.Menu.SEPARATOR,
                item("Exit", self._exit),
            ),
        )
        self.tray.run()


if __name__ == "__main__":
    KeySnapApp().run()
