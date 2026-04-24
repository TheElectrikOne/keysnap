#!/usr/bin/env python3
"""
KeySnap - SOCD resolver using the Interception kernel driver.
Operates below Windows Raw Input so it works with all games.

Prerequisites:
  1. Run install.ps1 as Administrator
  2. Reboot
  3. pip install -r requirements.txt
  4. Run keysnap.py as Administrator
"""

import ctypes
import json
import logging
import os
import sys
import threading
import pystray
from pystray import MenuItem as item
from PIL import Image, ImageDraw

APP_NAME = "KeySnap"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
ICON_PATH   = os.path.join(BASE_DIR, "icon.ico")
LOG_PATH    = os.path.join(BASE_DIR, "keysnap.log")

DLL_SEARCH = [
    os.path.join(BASE_DIR, "interception.dll"),
    os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "interception.dll"),
]

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_PATH, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger(APP_NAME)

# ── Interception constants ────────────────────────────────────────────────────

KEY_DOWN       = 0x00
KEY_UP         = 0x01
KEY_E0         = 0x02
FILTER_KEY_ALL = 0xFFFF

# ── ctypes structures ─────────────────────────────────────────────────────────

class KeyStroke(ctypes.Structure):
    _fields_ = [
        ("code",        ctypes.c_ushort),
        ("state",       ctypes.c_ushort),
        ("information", ctypes.c_uint),
    ]

class MouseStroke(ctypes.Structure):
    _fields_ = [
        ("state",       ctypes.c_ushort),
        ("flags",       ctypes.c_ushort),
        ("rolling",     ctypes.c_short),
        ("x",           ctypes.c_int),
        ("y",           ctypes.c_int),
        ("information", ctypes.c_uint),
    ]

class Stroke(ctypes.Union):
    _fields_ = [("key", KeyStroke), ("mouse", MouseStroke)]

InterceptionPredicate = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int)

# ── Key name → (scan_code, is_extended) ──────────────────────────────────────

SCAN_MAP = {
    "esc": (0x01, False),
    "q": (0x10, False), "w": (0x11, False), "e": (0x12, False),
    "r": (0x13, False), "t": (0x14, False), "y": (0x15, False),
    "u": (0x16, False), "i": (0x17, False), "o": (0x18, False),
    "p": (0x19, False), "a": (0x1E, False), "s": (0x1F, False),
    "d": (0x20, False), "f": (0x21, False), "g": (0x22, False),
    "h": (0x23, False), "j": (0x24, False), "k": (0x25, False),
    "l": (0x26, False), "z": (0x2C, False), "x": (0x2D, False),
    "c": (0x2E, False), "v": (0x2F, False), "b": (0x30, False),
    "n": (0x31, False), "m": (0x32, False), "space": (0x39, False),
    "up":    (0x48, True),
    "down":  (0x50, True),
    "left":  (0x4B, True),
    "right": (0x4D, True),
}

DEFAULT_CONFIG = {
    "socd_pairs": [
        ["a", "d"],
        ["left", "right"],
        ["w", "s"],
        ["up", "down"],
    ],
    "start_enabled": True,
}

# ── Helpers ───────────────────────────────────────────────────────────────────

def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH) as f:
                return json.load(f)
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()


def find_dll():
    for path in DLL_SEARCH:
        if os.path.exists(path):
            return path
    return None


def load_interception(dll_path):
    lib = ctypes.CDLL(dll_path)

    lib.interception_create_context.restype  = ctypes.c_void_p
    lib.interception_create_context.argtypes = []

    lib.interception_destroy_context.restype  = None
    lib.interception_destroy_context.argtypes = [ctypes.c_void_p]

    lib.interception_wait_with_timeout.restype  = ctypes.c_int
    lib.interception_wait_with_timeout.argtypes = [ctypes.c_void_p, ctypes.c_ulong]

    lib.interception_send.restype  = ctypes.c_int
    lib.interception_send.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(Stroke), ctypes.c_uint,
    ]

    lib.interception_receive.restype  = ctypes.c_int
    lib.interception_receive.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(Stroke), ctypes.c_uint,
    ]

    lib.interception_is_keyboard.restype  = ctypes.c_int
    lib.interception_is_keyboard.argtypes = [ctypes.c_int]

    lib.interception_set_filter.restype  = None
    lib.interception_set_filter.argtypes = [
        ctypes.c_void_p, InterceptionPredicate, ctypes.c_ushort,
    ]

    return lib


def build_socd_map(pairs):
    m = {}
    for pair in pairs:
        a_name, b_name = pair[0].lower(), pair[1].lower()
        a, b = SCAN_MAP.get(a_name), SCAN_MAP.get(b_name)
        if a and b:
            m[a] = b
            m[b] = a
        else:
            log.warning("Unknown key in SOCD pair: '%s' / '%s' — skipped", a_name, b_name)
    return m


def generate_icon(active=True):
    size = 64
    img  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    bg     = (15, 15, 30, 255)
    accent = (0, 210, 255, 255) if active else (80, 80, 80, 200)
    draw.ellipse([1, 1, 62, 62], fill=bg, outline=accent, width=3)
    bolt = [(32, 6), (18, 36), (29, 34), (20, 59), (46, 28), (34, 30), (44, 6)]
    draw.polygon(bolt, fill=accent)
    return img


def save_icon():
    if not os.path.exists(ICON_PATH):
        generate_icon(True).save(
            ICON_PATH, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)]
        )

# ── App ───────────────────────────────────────────────────────────────────────

class KeySnapApp:
    def __init__(self, lib):
        config          = load_config()
        self.lib        = lib
        self.socd_map   = build_socd_map(config.get("socd_pairs", DEFAULT_CONFIG["socd_pairs"]))
        self.enabled    = config.get("start_enabled", True)
        self.held       = set()
        self.suppressed = set()
        self.lock       = threading.Lock()
        self.running    = False
        self.thread     = None
        self.tray       = None

    def _stroke(self, code, state):
        s = Stroke()
        s.key.code  = code
        s.key.state = state
        return s

    def _run_hook(self):
        ctx = self.lib.interception_create_context()
        if not ctx:
            log.error("Failed to create Interception context — driver may not be installed or active")
            return

        pred = InterceptionPredicate(self.lib.interception_is_keyboard)
        self.lib.interception_set_filter(ctx, pred, FILTER_KEY_ALL)
        log.info("Interception hook active — monitoring all keyboard devices")

        stroke = Stroke()

        while self.running:
            device = self.lib.interception_wait_with_timeout(ctx, 100)
            if device == 0:
                continue  # timeout — loop back and check self.running

            received = self.lib.interception_receive(ctx, device, ctypes.byref(stroke), 1)
            if received <= 0:
                continue

            ks      = stroke.key
            is_e0   = bool(ks.state & KEY_E0)
            is_down = not (ks.state & KEY_UP)
            key_id  = (ks.code, is_e0)

            if not self.enabled or key_id not in self.socd_map:
                self.lib.interception_send(ctx, device, ctypes.byref(stroke), 1)
                continue

            opposing = self.socd_map[key_id]
            log.debug("KEY %s code=0x%02X e0=%s | held=%s suppressed=%s",
                      "DOWN" if is_down else "UP", ks.code, is_e0, self.held, self.suppressed)

            with self.lock:
                if is_down:
                    self.held.add(key_id)
                    if opposing in self.held and opposing not in self.suppressed:
                        self.suppressed.add(opposing)
                        opp_state = KEY_UP | (KEY_E0 if opposing[1] else 0)
                        rel = self._stroke(opposing[0], opp_state)
                        self.lib.interception_send(ctx, device, ctypes.byref(rel), 1)
                        log.info("SOCD: suppressed (0x%02X,e0=%s) → activated (0x%02X,e0=%s)",
                                 opposing[0], opposing[1], ks.code, is_e0)
                    self.suppressed.discard(key_id)
                    self.lib.interception_send(ctx, device, ctypes.byref(stroke), 1)

                else:
                    self.held.discard(key_id)
                    was_suppressed = key_id in self.suppressed
                    self.suppressed.discard(key_id)

                    if not was_suppressed:
                        self.lib.interception_send(ctx, device, ctypes.byref(stroke), 1)

                    if opposing in self.held and opposing in self.suppressed:
                        self.suppressed.discard(opposing)
                        opp_state = KEY_DOWN | (KEY_E0 if opposing[1] else 0)
                        press = self._stroke(opposing[0], opp_state)
                        self.lib.interception_send(ctx, device, ctypes.byref(press), 1)
                        log.info("SOCD: released (0x%02X,e0=%s) → re-activated (0x%02X,e0=%s)",
                                 ks.code, is_e0, opposing[0], opposing[1])

        self.lib.interception_destroy_context(ctx)
        log.info("Interception context destroyed")

    def start(self):
        self.running = True
        self.thread  = threading.Thread(target=self._run_hook, daemon=True, name="interception-hook")
        self.thread.start()
        log.info("Hook thread started, SOCD enabled=%s", self.enabled)

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)
        with self.lock:
            self.held.clear()
            self.suppressed.clear()
        log.info("Hook thread stopped")

    def _toggle(self, icon, _):
        self.enabled = not self.enabled
        icon.icon    = generate_icon(self.enabled)
        icon.title   = f"{APP_NAME} — {'ON' if self.enabled else 'OFF'}"
        self._refresh_menu(icon)
        log.info("SOCD toggled: %s", "ON" if self.enabled else "OFF")

    def _refresh_menu(self, icon):
        label = f"SOCD: {'Active ✓' if self.enabled else 'Paused'}"
        icon.menu = pystray.Menu(
            item(label, self._toggle, default=True),
            pystray.Menu.SEPARATOR,
            item("Exit", self._exit),
        )

    def _exit(self, icon, _):
        self.stop()
        icon.stop()

    def run(self):
        save_icon()
        self.start()
        label = f"SOCD: {'Active ✓' if self.enabled else 'Paused'}"
        self.tray = pystray.Icon(
            APP_NAME,
            generate_icon(self.enabled),
            f"{APP_NAME} — {'ON' if self.enabled else 'OFF'}",
            menu=pystray.Menu(
                item(label, self._toggle, default=True),
                pystray.Menu.SEPARATOR,
                item("Exit", self._exit),
            ),
        )
        self.tray.run()

# ── Entry point ───────────────────────────────────────────────────────────────

def require_admin():
    try:
        if not ctypes.windll.shell32.IsUserAnAdmin():
            log.info("Not running as admin — requesting elevation")
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", sys.executable,
                " ".join(f'"{a}"' for a in sys.argv), None, 1
            )
            sys.exit(0)
    except Exception as e:
        log.warning("Admin check failed: %s", e)


if __name__ == "__main__":
    require_admin()
    log.info("KeySnap starting (Interception backend)")

    dll_path = find_dll()
    if not dll_path:
        msg = (
            "interception.dll not found.\n\n"
            "Run install.ps1 as Administrator to install the Interception driver,\n"
            "then reboot and try again.\n\n"
            f"Searched:\n" + "\n".join(DLL_SEARCH)
        )
        log.error(msg)
        ctypes.windll.user32.MessageBoxW(0, msg, "KeySnap — Driver Missing", 0x10)
        sys.exit(1)

    log.info("Loading DLL: %s", dll_path)
    lib = load_interception(dll_path)
    KeySnapApp(lib).run()
