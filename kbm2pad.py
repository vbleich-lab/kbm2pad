"""
kbm2pad (Engine) - Tastatur & Maus als virtueller DualShock-4-Controller
fuer chiaki-ng und die offizielle App "PS Remote Play".

  Tastatur/Maus  ->  kbm2pad  ->  virtueller DS4 (ViGEmBus)  ->  chiaki-ng  ->  PS5

Normalerweise startet man die Oberflaeche:   kbm2pad_gui.pyw
Diese Datei laesst sich zum Testen auch direkt starten:
  python kbm2pad.py --dry-run     (kein Treiber noetig, zeigt nur die Controller-Werte)

Hotkeys:  F8 an/aus | F9 Fahrmodus | F6/F7 Maus-Empfindlichkeit
"""
import argparse
import copy
import ctypes
import ctypes.wintypes as wt
import json
import math
import os
import sys
import threading
import time

# ============================ KONFIGURATION ============================

TARGETS = ["LS_UP", "LS_DOWN", "LS_LEFT", "LS_RIGHT", "LS_SLOW",
           "CROSS", "CIRCLE", "SQUARE", "TRIANGLE", "L1", "R1", "L2", "R2", "L3", "R3",
           "DPAD_UP", "DPAD_DOWN", "DPAD_LEFT", "DPAD_RIGHT", "OPTIONS", "SHARE", "TOUCHPAD", "PS",
           "ENTER_VEH", "EXIT_VEH",      # Dreieck + danach Fahr- bzw. Fuss-Belegung
           "STICK_MODE"]                 # Stick-Modus an/aus (Maus haelt beide Sticks, fuer Minispiele)
MODE_TARGETS = ("ENTER_VEH", "EXIT_VEH")
NO_BUTTON = MODE_TARGETS + ("STICK_MODE",)

_FOOT = {
    "LS_UP": ["W"], "LS_DOWN": ["S"], "LS_LEFT": ["A"], "LS_RIGHT": ["D"], "LS_SLOW": ["LALT"],
    "CROSS": ["LSHIFT"], "CIRCLE": ["R"], "SQUARE": ["SPACE"], "TRIANGLE": [],
    "ENTER_VEH": ["F"], "EXIT_VEH": ["G"], "STICK_MODE": ["X"],
    "L1": ["TAB"], "R1": ["Q"], "L2": ["MOUSE_RIGHT"], "R2": ["MOUSE_LEFT"],
    "L3": ["LCTRL"], "R3": ["C", "MOUSE_MIDDLE"],
    "DPAD_UP": ["UP"], "DPAD_DOWN": ["DOWN"], "DPAD_LEFT": ["LEFT", "WHEEL_UP"],
    "DPAD_RIGHT": ["RIGHT", "WHEEL_DOWN"],
    "OPTIONS": ["ESC", "M"], "SHARE": [], "TOUCHPAD": ["V"], "PS": ["HOME"],
}
_OLD_DRIVE = {**_FOOT, "LS_UP": [], "LS_DOWN": [], "R2": ["W"], "L2": ["S"], "R1": ["SPACE"],
              "SQUARE": ["Q"], "L1": ["MOUSE_LEFT", "TAB"], "TRIANGLE": ["F"]}
# Fahren (an das GTA-V-Layout angelehnt): Gas/Bremse auf W/S, Lenken auf A/D,
# Lehnen (Motorrad) bzw. Nase hoch/runter (Flugzeug) auf Ziffernblock 8/5.
_DRIVE = {
    "LS_UP": ["NUM8"], "LS_DOWN": ["NUM5"], "LS_LEFT": ["A"], "LS_RIGHT": ["D"], "LS_SLOW": [],
    "R2": ["W"],                      # Gas
    "L2": ["S"],                      # Bremse / rueckwaerts
    "R1": ["SPACE"],                  # Handbremse
    "L1": ["MOUSE_LEFT", "TAB"],      # aus dem Fahrzeug schiessen / Waffenrad
    "CROSS": ["LSHIFT"], "SQUARE": ["Q", "MOUSE_RIGHT"],
    "CIRCLE": ["R"],                  # Filmkamera
    "TRIANGLE": [],
    "ENTER_VEH": ["F"],               # Dreieck, danach Fahr-Belegung
    "EXIT_VEH": ["G"],                # Dreieck (aussteigen), danach Belegung zu Fuss
    "STICK_MODE": ["X"],
    "L3": ["E", "LCTRL"],             # Hupe
    "R3": ["C", "MOUSE_MIDDLE"],      # nach hinten sehen
    "DPAD_UP": ["UP"], "DPAD_DOWN": ["DOWN"],
    "DPAD_LEFT": ["LEFT", "WHEEL_UP"],        # Radio
    "DPAD_RIGHT": ["RIGHT", "WHEEL_DOWN"],    # Licht
    "OPTIONS": ["ESC", "M"], "SHARE": [], "TOUCHPAD": ["V"], "PS": ["HOME"],
}

DEFAULTS = {
    # nur aktiv, wenn eines dieser Programme vorne ist (Teile des EXE-Namens, mit Komma getrennt; "" = immer)
    "foreground_exe": "chiaki, RemotePlay",
    "start_enabled": True,
    "language": "en",             # Sprache der Oberflaeche (siehe kbm2pad_i18n.LANGS)
    "mouse_sens": 0.020,          # Stick-Ausschlag pro Maus-Zaehler
    "mouse_y_scale": 1.0,
    "invert_y": False,
    "smooth": 0.5,                # 0 = direkt, 0.9 = sehr weich
    "curve": 0.8,                 # <1 = feine Bewegungen staerker
    "anti_deadzone": 0.22,        # ueberspringt die Stick-Totzone des Spiels
    "walk_factor": 0.45,
    "stick_mirror": True,         # Stick-Modus: linker Stick folgt dem rechten spiegelverkehrt
    "stick_sens": 0.004,          # Stick-Modus: Ausschlag pro Maus-Zaehler (Stick bleibt stehen)
    "auto_drive": True,           # Einsteigen-/Aussteigen-Taste schalten die Belegung um
    "auto_drive_delay": 1.5,      # Sekunden zwischen "Einsteigen" und Fahr-Belegung
    "hold_enter": True,           # Einsteigen-Taste: lang = Fahr-Belegung, kurz = Belegung zu Fuss
    "hold_time": 0.4,             # ab so vielen Sekunden gilt der Druck als "lang"
    "mode_sound": True,           # Ton beim Umschalten (hoch = fahren, tief = zu Fuss)
    "overlay": True,              # aktuellen Modus ueber dem Spielbild einblenden
    "keymap": _FOOT,              # Belegung zu Fuss:   Ziel -> [Taste 1, Taste 2]
    "drive_keymap": _DRIVE,       # Belegung im Fahrmodus
}

CONFIG_PATH = os.path.join(os.environ.get("APPDATA", os.path.dirname(os.path.abspath(__file__))),
                           "kbm2pad", "config.json")
TICK_HZ = 125
HOTKEY_TOGGLE, HOTKEY_DRIVE, HOTKEY_SENS_DOWN, HOTKEY_SENS_UP = "F8", "F9", "F6", "F7"
HOTKEYS = {HOTKEY_TOGGLE, HOTKEY_DRIVE, HOTKEY_SENS_DOWN, HOTKEY_SENS_UP}
PASSTHROUGH = {"LWIN", "RWIN"}   # werden nie abgefangen (damit man immer rauskommt)

cfg = copy.deepcopy(DEFAULTS)
_maps = {"keymap": {}, "drive_keymap": {}}     # Taste -> Ziel


def _norm_keymap(src, default):
    out = {}
    for t in TARGETS:
        v = src.get(t, default[t]) if isinstance(src, dict) else default[t]
        v = [k for k in v if isinstance(k, str)][:2] if isinstance(v, list) else []
        out[t] = v + [""] * (2 - len(v))
    return out


def _load_keymap(which, src, default):
    km = _norm_keymap(src, default)
    if isinstance(src, dict) and "STICK_MODE" not in src:       # neue Taste nur, wenn sie noch frei ist
        if any(k in km[t] for t in TARGETS if t != "STICK_MODE" for k in km["STICK_MODE"] if k):
            km["STICK_MODE"] = ["", ""]
    if not isinstance(src, dict) or "ENTER_VEH" in src:
        return km
    # Belegung aus einer aelteren Version (ohne getrennte Ein-/Aussteigen-Tasten)
    old = _norm_keymap(None, _OLD_DRIVE)
    if which == "drive_keymap" and all(km[t] == old[t] for t in TARGETS if t not in MODE_TARGETS):
        return _norm_keymap(None, _DRIVE)          # unveraenderte alte Standard-Fahrbelegung
    km["ENTER_VEH"], km["TRIANGLE"] = km["TRIANGLE"], ["", ""]     # bisherige Dreieck-Taste = einsteigen
    used = {k for t in TARGETS if t != "EXIT_VEH" for k in km[t]}
    km["EXIT_VEH"] = ["", ""] if "G" in used else ["G", ""]
    return km


def load_config():
    data = {}
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        pass
    for k, v in DEFAULTS.items():
        if k in ("keymap", "drive_keymap"):
            cfg[k] = _load_keymap(k, data.get(k), v)
        else:
            cfg[k] = type(v)(data[k]) if k in data and isinstance(data[k], (int, float, str, bool)) else v
    if "foreground_exe" in data and "remote_play_asked" not in data and cfg["foreground_exe"] == "chiaki":
        cfg["foreground_exe"] = DEFAULTS["foreground_exe"]      # alte Vorgabe: PS Remote Play ergaenzen
    rebuild_maps()


def fg_names():
    return [n.strip().lower() for n in cfg["foreground_exe"].split(",") if n.strip()]


def save_config():
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump({**cfg, "remote_play_asked": True}, f, indent=2)


def reset_keymap(which):
    cfg[which] = _norm_keymap(None, DEFAULTS[which])
    rebuild_maps()


def rebuild_maps():
    for which in ("keymap", "drive_keymap"):
        _maps[which] = {k: t for t, keys in cfg[which].items() for k in keys if k}


# ============================ WIN32 ============================

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wt.WPARAM, wt.LPARAM)

WH_KEYBOARD_LL, WH_MOUSE_LL = 13, 14
WM_QUIT, WM_INPUT = 0x0012, 0x00FF
WM_KEYDOWN, WM_SYSKEYDOWN = 0x0100, 0x0104
WM_MOUSEMOVE, WM_MOUSEWHEEL = 0x0200, 0x020A
WM_XBUTTONDOWN, WM_XBUTTONUP = 0x020B, 0x020C
MOUSE_MSGS = {0x0201: ("MOUSE_LEFT", True), 0x0202: ("MOUSE_LEFT", False),
              0x0204: ("MOUSE_RIGHT", True), 0x0205: ("MOUSE_RIGHT", False),
              0x0207: ("MOUSE_MIDDLE", True), 0x0208: ("MOUSE_MIDDLE", False)}
RID_INPUT, RIDEV_INPUTSINK, RIM_TYPEMOUSE = 0x10000003, 0x00000100, 0
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", wt.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE), ("hIcon", wt.HANDLE),
                ("hCursor", wt.HANDLE), ("hbrBackground", wt.HANDLE),
                ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR)]


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", wt.DWORD), ("scanCode", wt.DWORD), ("flags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("pt", wt.POINT), ("mouseData", wt.DWORD), ("flags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class RAWINPUTDEVICE(ctypes.Structure):
    _fields_ = [("usUsagePage", wt.USHORT), ("usUsage", wt.USHORT),
                ("dwFlags", wt.DWORD), ("hwndTarget", wt.HWND)]


class RAWINPUTHEADER(ctypes.Structure):
    _fields_ = [("dwType", wt.DWORD), ("dwSize", wt.DWORD),
                ("hDevice", wt.HANDLE), ("wParam", wt.WPARAM)]


class RAWMOUSE(ctypes.Structure):
    _fields_ = [("usFlags", wt.USHORT), ("ulButtons", wt.ULONG), ("ulRawButtons", wt.ULONG),
                ("lLastX", wt.LONG), ("lLastY", wt.LONG), ("ulExtraInformation", wt.ULONG)]


class RAWINPUT(ctypes.Structure):
    _fields_ = [("header", RAWINPUTHEADER), ("mouse", RAWMOUSE)]


user32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
user32.RegisterClassW.restype = wt.ATOM
user32.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
user32.CreateWindowExW.restype = wt.HWND
user32.RegisterRawInputDevices.argtypes = [ctypes.POINTER(RAWINPUTDEVICE), wt.UINT, wt.UINT]
user32.RegisterRawInputDevices.restype = wt.BOOL
user32.GetRawInputData.argtypes = [ctypes.c_void_p, wt.UINT, ctypes.c_void_p, ctypes.POINTER(wt.UINT), wt.UINT]
user32.GetRawInputData.restype = wt.UINT
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wt.HINSTANCE, wt.DWORD]
user32.SetWindowsHookExW.restype = wt.HHOOK
user32.CallNextHookEx.argtypes = [wt.HHOOK, ctypes.c_int, wt.WPARAM, wt.LPARAM]
user32.CallNextHookEx.restype = LRESULT
user32.UnhookWindowsHookEx.argtypes = [wt.HHOOK]
user32.GetMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT]
user32.GetMessageW.restype = ctypes.c_int
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wt.MSG)]
user32.PostThreadMessageW.argtypes = [wt.DWORD, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.GetForegroundWindow.restype = wt.HWND
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.MapVirtualKeyW.argtypes = [wt.UINT, wt.UINT]
user32.MapVirtualKeyW.restype = wt.UINT
kernel32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
kernel32.GetModuleHandleW.restype = wt.HMODULE
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
kernel32.CloseHandle.argtypes = [wt.HANDLE]
kernel32.GetCurrentThreadId.restype = wt.DWORD

VK_NAME = {0x08: "BACKSPACE", 0x09: "TAB", 0x0D: "ENTER", 0x14: "CAPSLOCK", 0x1B: "ESC", 0x20: "SPACE",
           0x21: "PAGEUP", 0x22: "PAGEDOWN", 0x23: "END", 0x24: "HOME",
           0x25: "LEFT", 0x26: "UP", 0x27: "RIGHT", 0x28: "DOWN", 0x2D: "INSERT", 0x2E: "DELETE",
           0x5B: "LWIN", 0x5C: "RWIN", 0xA0: "LSHIFT", 0xA1: "RSHIFT", 0xA2: "LCTRL", 0xA3: "RCTRL",
           0xA4: "LALT", 0xA5: "RALT"}
VK_NAME.update({c: chr(c) for c in range(0x30, 0x3A)})          # 0-9
VK_NAME.update({c: chr(c) for c in range(0x41, 0x5B)})          # A-Z
VK_NAME.update({0x60 + i: f"NUM{i}" for i in range(10)})        # Ziffernblock
VK_NAME.update({0x70 + i: f"F{i + 1}" for i in range(12)})      # F1-F12

# ============================ ZUSTAND ============================


class State:
    enabled = True        # per F8 umschaltbar
    fg_ok = False         # Zielprogramm im Vordergrund?
    fg_exe = ""
    drive = False
    pending = None        # Modus, in den gleich gewechselt wird (True = fahren), sonst None
    pending_at = 0.0      # ... und wann (time.perf_counter)
    stick = False         # Stick-Modus: Maus bewegt die Sticks und sie bleiben stehen
    sl = (0.0, 0.0)       # gehaltene Stellung linker / rechter Stick
    sr = (0.0, 0.0)
    fg_rect = None        # Fenster des Zielprogramms (links, oben, rechts, unten)
    cfg_dirty = False     # Einstellung per Hotkey geaendert -> Oberflaeche soll speichern
    verbose = False
    down = set()          # aktuell gehaltene (abgefangene) Tasten/Maustasten
    pulses = {}           # Mausrad: name -> Ablaufzeit
    dx = 0
    dy = 0
    running = False
    error = ""


S = State()
lock = threading.Lock()
hotkeys_held = set()
capture = None            # Funktion(name): naechste Taste geht an die Oberflaeche (Belegung aendern)
_engine_tid = 0


def engaged():
    return S.enabled and S.fg_ok


def say(msg):
    if S.verbose:
        print(msg, flush=True)


def on_hotkey(name):
    if name == HOTKEY_TOGGLE:
        S.enabled = not S.enabled
        say(f"[F8] Umsetzung {'AN' if S.enabled else 'AUS'}")
    elif name == HOTKEY_DRIVE:
        S.drive = not S.drive
        say(f"[F9] Fahrmodus {'AN' if S.drive else 'AUS'}")
    elif name in (HOTKEY_SENS_DOWN, HOTKEY_SENS_UP):
        f = 1.15 if name == HOTKEY_SENS_UP else 1 / 1.15
        cfg["mouse_sens"] = min(0.1, max(0.002, cfg["mouse_sens"] * f))
        S.cfg_dirty = True
        say(f"Maus-Empfindlichkeit: {cfg['mouse_sens']:.4f}")


def set_input(name, is_down):
    """Gibt True zurueck, wenn das Ereignis abgefangen (verschluckt) werden soll."""
    global capture
    if is_down:
        if name in PASSTHROUGH:
            return False
        if capture:
            cb, capture = capture, None
            cb(name)
            return True
        if engaged():
            S.down.add(name)
            return True
        return False
    if name in S.down:          # Loslassen nur verschlucken, wenn wir das Druecken verschluckt haben
        S.down.discard(name)
        return True
    return False


@HOOKPROC
def kb_proc(nCode, wParam, lParam):
    if nCode == 0:
        k = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
        name = VK_NAME.get(k.vkCode, f"VK_{k.vkCode:02X}")
        is_down = wParam in (WM_KEYDOWN, WM_SYSKEYDOWN)
        if name in HOTKEYS:
            if is_down and name not in hotkeys_held:
                hotkeys_held.add(name)
                on_hotkey(name)
            elif not is_down:
                hotkeys_held.discard(name)
            return 1
        if set_input(name, is_down):
            return 1
    return user32.CallNextHookEx(None, nCode, wParam, lParam)


@HOOKPROC
def mouse_proc(nCode, wParam, lParam):
    if nCode == 0:
        if wParam == WM_MOUSEMOVE:
            if engaged():
                return 1                      # Cursor einfrieren; Bewegung kommt ueber Raw Input
        elif wParam in MOUSE_MSGS:
            name, is_down = MOUSE_MSGS[wParam]
            if set_input(name, is_down):
                return 1
        elif wParam in (WM_XBUTTONDOWN, WM_XBUTTONUP):
            m = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            name = "MOUSE_X1" if (m.mouseData >> 16) == 1 else "MOUSE_X2"
            if set_input(name, wParam == WM_XBUTTONDOWN):
                return 1
        elif wParam == WM_MOUSEWHEEL and (capture or engaged()):
            m = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            delta = ctypes.c_short(m.mouseData >> 16).value
            name = "WHEEL_UP" if delta > 0 else "WHEEL_DOWN"
            if not (capture and set_input(name, True)):
                S.pulses[name] = time.perf_counter() + 0.08
            S.down.discard(name)
            return 1
    return user32.CallNextHookEx(None, nCode, wParam, lParam)


_raw = RAWINPUT()


@WNDPROC
def wnd_proc(hwnd, msg, wParam, lParam):
    if msg == WM_INPUT:
        size = wt.UINT(ctypes.sizeof(RAWINPUT))
        n = user32.GetRawInputData(lParam, RID_INPUT, ctypes.byref(_raw), ctypes.byref(size),
                                   ctypes.sizeof(RAWINPUTHEADER))
        if n != 0xFFFFFFFF and _raw.header.dwType == RIM_TYPEMOUSE and not (_raw.mouse.usFlags & 1):
            if engaged():
                with lock:
                    S.dx += _raw.mouse.lLastX
                    S.dy += _raw.mouse.lLastY
    return user32.DefWindowProcW(hwnd, msg, wParam, lParam)


def foreground_exe():
    hwnd = user32.GetForegroundWindow()
    pid = wt.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(520)
        size = wt.DWORD(520)
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value)
        return ""
    finally:
        kernel32.CloseHandle(h)

# ============================ CONTROLLER ============================


class NullPad:
    """Kein Controller (Treiber fehlt) - Eingaben werden verworfen."""

    def apply(self, *a):
        pass


class DryPad:
    """Zeigt nur an, was gesendet wuerde."""
    last = None

    def apply(self, lx, ly, rx, ry, l2, r2, buttons, dpad):
        cur = (round(lx, 1), round(ly, 1), round(rx, 1), round(ry, 1), l2, r2, tuple(sorted(buttons)), dpad)
        if cur != self.last:
            self.last = cur
            print(f"LS({lx:+.2f},{ly:+.2f}) RS({rx:+.2f},{ry:+.2f}) L2={l2:d} R2={r2:d} "
                  f"DPad={dpad} {' '.join(sorted(buttons))}", flush=True)


class VPad:
    def __init__(self):
        import vgamepad as vg
        self.pad = vg.VDS4Gamepad()
        B, SB, D = vg.DS4_BUTTONS, vg.DS4_SPECIAL_BUTTONS, vg.DS4_DPAD_DIRECTIONS
        self.btn = {"CROSS": B.DS4_BUTTON_CROSS, "CIRCLE": B.DS4_BUTTON_CIRCLE, "SQUARE": B.DS4_BUTTON_SQUARE,
                    "TRIANGLE": B.DS4_BUTTON_TRIANGLE, "L1": B.DS4_BUTTON_SHOULDER_LEFT,
                    "R1": B.DS4_BUTTON_SHOULDER_RIGHT, "L3": B.DS4_BUTTON_THUMB_LEFT,
                    "R3": B.DS4_BUTTON_THUMB_RIGHT, "OPTIONS": B.DS4_BUTTON_OPTIONS, "SHARE": B.DS4_BUTTON_SHARE}
        self.trig = (B.DS4_BUTTON_TRIGGER_LEFT, B.DS4_BUTTON_TRIGGER_RIGHT)
        self.special = {"PS": SB.DS4_SPECIAL_BUTTON_PS, "TOUCHPAD": SB.DS4_SPECIAL_BUTTON_TOUCHPAD}
        self.dpad = {(0, 0): D.DS4_BUTTON_DPAD_NONE, (0, -1): D.DS4_BUTTON_DPAD_NORTH,
                     (1, -1): D.DS4_BUTTON_DPAD_NORTHEAST, (1, 0): D.DS4_BUTTON_DPAD_EAST,
                     (1, 1): D.DS4_BUTTON_DPAD_SOUTHEAST, (0, 1): D.DS4_BUTTON_DPAD_SOUTH,
                     (-1, 1): D.DS4_BUTTON_DPAD_SOUTHWEST, (-1, 0): D.DS4_BUTTON_DPAD_WEST,
                     (-1, -1): D.DS4_BUTTON_DPAD_NORTHWEST}

    @staticmethod
    def _axis(v):                       # -1..1 -> 0..255 (DS4: 0 = links/oben)
        return max(0, min(255, int(round(128 + v * 127))))

    def apply(self, lx, ly, rx, ry, l2, r2, buttons, dpad):
        p = self.pad
        p.reset()
        p.left_joystick(x_value=self._axis(lx), y_value=self._axis(ly))
        p.right_joystick(x_value=self._axis(rx), y_value=self._axis(ry))
        if l2:
            p.left_trigger(value=255)
            p.press_button(button=self.trig[0])
        if r2:
            p.right_trigger(value=255)
            p.press_button(button=self.trig[1])
        for b in buttons:
            if b in self.btn:
                p.press_button(button=self.btn[b])
            elif b in self.special:
                p.press_special_button(special_button=self.special[b])
        p.directional_pad(direction=self.dpad[dpad])
        p.update()


EXIT_DELAY = 0.3          # Sekunden zwischen "Aussteigen" und Fuss-Belegung


def _beep(drive):
    try:
        import winsound
        winsound.Beep(880 if drive else 440, 90)
    except Exception:
        pass


def pad_loop(pad):
    pending = None            # (Zielmodus, Zeitpunkt) der Fahrmodus-Automatik
    last_ent = last_ext = False
    last_sm = False
    ent_t0 = None             # Beginn eines noch nicht bewerteten Drucks auf "Einsteigen"
    last_drive = S.drive
    vx = vy = 0.0
    next_fg = 0.0
    last_fg = None
    dt = 1.0 / TICK_HZ
    nxt = time.perf_counter()
    while S.running:
        now = time.perf_counter()
        if now >= next_fg:
            next_fg = now + 0.25
            want = fg_names()
            S.fg_exe = foreground_exe()
            S.fg_ok = (not want) or any(n in S.fg_exe.lower() for n in want)
            rc = wt.RECT()
            S.fg_rect = ((rc.left, rc.top, rc.right, rc.bottom)
                         if user32.GetWindowRect(user32.GetForegroundWindow(), ctypes.byref(rc)) else None)
            if S.fg_ok != last_fg:
                last_fg = S.fg_ok
                say("-> aktiv (Zielprogramm im Vordergrund)" if S.fg_ok
                    else f"-> pausiert (Vordergrund: {S.fg_exe or '?'}), warte auf '{want}'")

        with lock:
            dx, dy = S.dx, S.dy
            S.dx = S.dy = 0
        if not engaged():
            S.down.clear()
            S.pulses.clear()
            dx = dy = 0
            S.stick = False

        active = set(S.down) | {n for n, t in list(S.pulses.items()) if t > now}
        grab_left = False
        if S.stick:                               # Maustasten steuern hier die Sticks statt R2/L2
            grab_left = "MOUSE_LEFT" in active
            if "MOUSE_RIGHT" in active:
                S.sl = S.sr = (0.0, 0.0)
            active -= {"MOUSE_LEFT", "MOUSE_RIGHT"}
        keymap = _maps["drive_keymap" if S.drive else "keymap"]
        t = {keymap[n] for n in active if n in keymap}

        sm = "STICK_MODE" in t
        if sm and not last_sm:
            S.stick = not S.stick
            S.sl = S.sr = (0.0, 0.0)
        last_sm = sm

        # Fahrmodus-Automatik: "Einsteigen" -> Fahr-Belegung, "Aussteigen" -> Belegung zu Fuss.
        # Beide Tasten senden Dreieck; sie schalten nie hin und her, sondern immer in ihren Modus.
        if S.drive != last_drive:                 # von Hand umgeschaltet (F9 / Oberflaeche)
            pending = None
        ent, ext = "ENTER_VEH" in t, "EXIT_VEH" in t
        if cfg["auto_drive"]:
            if ent and not last_ent:
                if cfg["hold_enter"]:
                    ent_t0 = now
                else:
                    pending = (True, now + cfg["auto_drive_delay"])
            if ent_t0 is not None:
                if not ent:                                   # kurz gedrueckt -> zu Fuss
                    pending, ent_t0 = (False, now + EXIT_DELAY), None
                elif now - ent_t0 >= cfg["hold_time"]:        # lang gehalten -> fahren
                    pending, ent_t0 = (True, max(now, ent_t0 + cfg["auto_drive_delay"])), None
            if ext and not last_ext:
                pending = (False, now + EXIT_DELAY)
        else:
            ent_t0 = None
        last_ent, last_ext = ent, ext
        if ent or ext:
            t.add("TRIANGLE")
        if pending and (now >= pending[1] or pending[0] == S.drive):
            S.drive, pending = pending[0], None
        S.pending, S.pending_at = (pending[0], pending[1]) if pending else (None, 0.0)
        if S.drive != last_drive:
            last_drive = S.drive
            if cfg["mode_sound"] and engaged():
                threading.Thread(target=_beep, args=(S.drive,), daemon=True).start()

        # linker Stick
        lx = ("LS_RIGHT" in t) - ("LS_LEFT" in t)
        ly = ("LS_DOWN" in t) - ("LS_UP" in t)
        if lx and ly:
            lx *= 0.7071
            ly *= 0.7071
        if "LS_SLOW" in t:
            lx *= cfg["walk_factor"]
            ly *= cfg["walk_factor"]

        # Maus -> rechter Stick (Geschwindigkeit -> Ausschlag)
        smooth, adz = cfg["smooth"], cfg["anti_deadzone"]
        raw_x = dx * cfg["mouse_sens"]
        raw_y = dy * cfg["mouse_sens"] * cfg["mouse_y_scale"] * (-1 if cfg["invert_y"] else 1)
        vx = vx * smooth + raw_x * (1 - smooth)
        vy = vy * smooth + raw_y * (1 - smooth)
        m = math.hypot(vx, vy)
        if m < 0.01:
            rx = ry = 0.0
        else:
            out = adz + (1 - adz) * min(1.0, m) ** cfg["curve"]
            rx, ry = vx / m * out, vy / m * out

        if S.stick:                               # Maus verschiebt die gehaltene Stick-Stellung
            mirror = cfg["stick_mirror"]
            grab_left = grab_left and not mirror
            px, py = S.sl if grab_left else S.sr
            px += dx * cfg["stick_sens"]
            py += dy * cfg["stick_sens"] * (-1 if cfg["invert_y"] else 1)
            m = math.hypot(px, py)
            if m > 1.0:
                px, py = px / m, py / m
            if grab_left:
                S.sl = (px, py)
            else:
                S.sr = (px, py)
            if mirror:
                S.sl = (-px, py)
            if not (lx or ly):
                lx, ly = S.sl
            rx, ry = S.sr
            vx = vy = 0.0

        dpad = (("DPAD_RIGHT" in t) - ("DPAD_LEFT" in t), ("DPAD_DOWN" in t) - ("DPAD_UP" in t))
        buttons = {b for b in t if not b.startswith(("LS_", "DPAD_"))
                   and b not in ("L2", "R2") and b not in NO_BUTTON}
        try:
            PAD.apply(lx, ly, rx, ry, "L2" in t, "R2" in t, buttons, dpad)
        except Exception as e:                      # z.B. Treiber waehrend des Betriebs entfernt
            S.error = str(e)

        nxt += dt
        delay = nxt - time.perf_counter()
        if delay > 0:
            time.sleep(delay)
        else:
            nxt = time.perf_counter()


_class_registered = False
PAD = NullPad()           # aktueller Controller; kann im Betrieb ausgetauscht werden


def run(pad):
    """Installiert Hooks + Raw Input und verarbeitet Nachrichten, bis stop() aufgerufen wird."""
    global _engine_tid, _class_registered, PAD
    PAD = pad
    _engine_tid = kernel32.GetCurrentThreadId()
    hinst = kernel32.GetModuleHandleW(None)
    if not _class_registered:
        wc = WNDCLASSW()
        wc.lpfnWndProc = wnd_proc
        wc.hInstance = hinst
        wc.lpszClassName = "kbm2pad_raw"
        if not user32.RegisterClassW(ctypes.byref(wc)):
            raise ctypes.WinError(ctypes.get_last_error())
        _class_registered = True
    hwnd = user32.CreateWindowExW(0, "kbm2pad_raw", "kbm2pad", 0, 0, 0, 0, 0,
                                  wt.HWND(-3), None, hinst, None)       # HWND_MESSAGE
    if not hwnd:
        raise ctypes.WinError(ctypes.get_last_error())
    rid = RAWINPUTDEVICE(0x01, 0x02, RIDEV_INPUTSINK, hwnd)             # generische Maus
    if not user32.RegisterRawInputDevices(ctypes.byref(rid), 1, ctypes.sizeof(rid)):
        raise ctypes.WinError(ctypes.get_last_error())
    hk = user32.SetWindowsHookExW(WH_KEYBOARD_LL, kb_proc, hinst, 0)
    hm = user32.SetWindowsHookExW(WH_MOUSE_LL, mouse_proc, hinst, 0)
    if not hk or not hm:
        raise ctypes.WinError(ctypes.get_last_error())

    S.running = True
    threading.Thread(target=pad_loop, args=(pad,), daemon=True).start()
    msg = wt.MSG()
    try:
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.DispatchMessageW(ctypes.byref(msg))
    finally:
        S.running = False
        user32.UnhookWindowsHookEx(hk)
        user32.UnhookWindowsHookEx(hm)


def start(pad):
    """Startet die Engine in einem eigenen Thread (fuer die Oberflaeche)."""
    def target():
        try:
            run(pad)
        except Exception as e:
            S.error = str(e)
    th = threading.Thread(target=target, daemon=True)
    th.start()
    return th


def stop():
    S.running = False
    if _engine_tid:
        user32.PostThreadMessageW(_engine_tid, WM_QUIT, 0, 0)


def main():
    ap = argparse.ArgumentParser(description="keyboard/mouse -> virtual DS4 for PS5 Remote Play (no interface)")
    ap.add_argument("--dry-run", action="store_true", help="create no controller, only print the values")
    ap.add_argument("--exit-after", type=float, default=0, help=argparse.SUPPRESS)
    args = ap.parse_args()
    S.verbose = True
    load_config()
    if args.dry_run:
        pad = DryPad()
    else:
        try:
            pad = VPad()
        except Exception as e:
            print(f"The virtual controller could not be created: {e}\n"
                  "Run 'pip install vgamepad' (installs the ViGEmBus driver) or test with --dry-run.")
            return 1
    print("kbm2pad is running.  F8 on/off | F9 driving mode | F6/F7 mouse sensitivity | close window = quit",
          flush=True)
    if args.exit_after:
        threading.Timer(args.exit_after, stop).start()
    th = start(pad)
    while th.is_alive():
        th.join(0.2)
    print("Stopped." if not S.error else f"Error: {S.error}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
