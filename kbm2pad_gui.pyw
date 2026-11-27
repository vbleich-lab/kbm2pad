"""kbm2pad - Oberflaeche. Start per Doppelklick auf diese Datei (oder: pythonw kbm2pad_gui.pyw)."""
import ctypes
import os
import queue
import subprocess
import sys
import time
import tkinter as tk

import customtkinter as ctk

HERE = os.path.dirname(os.path.abspath(__file__))
RES = getattr(sys, "_MEIPASS", HERE)          # in der EXE liegen Icon und Treiber im entpackten Paket
sys.path.insert(0, HERE)
import kbm2pad as eng  # noqa: E402
from kbm2pad_i18n import LANGS, T, set_lang  # noqa: E402


def driver_msi():
    """Pfad zum mitgelieferten ViGEmBus-Installer (nur in der EXE vorhanden), sonst None."""
    p = os.path.join(RES, "vgamepad", "win", "vigem", "install", "x64", "ViGEmBusSetup_x64.msi")
    return p if os.path.exists(p) else None

# ---------- Farben ----------
BG, SIDE, CARD, CARD2 = "#0F1117", "#141722", "#1A1E2B", "#232838"
ACCENT, ACCENT_H = "#7C5CFF", "#6747F0"
TEXT, MUTED = "#E9EBF2", "#8990A3"
GREEN, AMBER, RED, GREY = "#3DDC97", "#FFB454", "#FF5C7A", "#5B6275"
FONT = "Segoe UI"
# "Play via" choice -> parts of the EXE name (None = custom program). Texts are translated when shown.
APPS = {"chiaki-ng and PS Remote Play": "chiaki, RemotePlay", "chiaki-ng only": "chiaki",
        "PS Remote Play only (official app)": "RemotePlay", "Custom program": None}

SECTIONS = [
    ("Vehicle", [("ENTER_VEH", "Enter / exit", "△ · hold = drive"),
                 ("EXIT_VEH", "Exit", "△, then always on foot")]),
    ("Minigames", [("STICK_MODE", "Stick mode on/off", "Mouse holds both sticks")]),
    ("Movement", [("LS_UP", "Forward", "LS ↑"), ("LS_DOWN", "Backward", "LS ↓"),
                  ("LS_LEFT", "Left", "LS ←"), ("LS_RIGHT", "Right", "LS →"),
                  ("LS_SLOW", "Walk slowly", "LS ½")]),
    ("Face buttons", [("CROSS", "Cross", "✕"), ("CIRCLE", "Circle", "○"),
                      ("SQUARE", "Square", "□"), ("TRIANGLE", "Triangle", "△ without switching")]),
    ("Shoulder buttons & sticks", [("L1", "L1", ""), ("R1", "R1", ""), ("L2", "L2", ""),
                                   ("R2", "R2", ""), ("L3", "L3", "Press left stick"),
                                   ("R3", "R3", "Press right stick")]),
    ("D-pad", [("DPAD_UP", "D-pad up", "↑"), ("DPAD_DOWN", "D-pad down", "↓"),
               ("DPAD_LEFT", "D-pad left", "←"), ("DPAD_RIGHT", "D-pad right", "→")]),
    ("System", [("OPTIONS", "Options", "Menu"), ("SHARE", "Create", "Share"),
                ("TOUCHPAD", "Touchpad", "Click"), ("PS", "PS button", "")]),
]

KEY_LABELS = {
    "MOUSE_LEFT": "Left mouse button", "MOUSE_RIGHT": "Right mouse button", "MOUSE_MIDDLE": "Middle mouse button",
    "MOUSE_X1": "Mouse button 4", "MOUSE_X2": "Mouse button 5", "WHEEL_UP": "Wheel ↑", "WHEEL_DOWN": "Wheel ↓",
    "SPACE": "Space", "LSHIFT": "Left Shift", "RSHIFT": "Right Shift", "LCTRL": "Left Ctrl",
    "RCTRL": "Right Ctrl", "LALT": "Alt", "RALT": "Alt Gr", "ESC": "Esc", "TAB": "Tab", "ENTER": "Enter",
    "BACKSPACE": "Backspace", "CAPSLOCK": "Caps Lock", "UP": "Arrow ↑", "DOWN": "Arrow ↓",
    "LEFT": "Arrow ←", "RIGHT": "Arrow →", "HOME": "Home", "END": "End", "PAGEUP": "Page ↑",
    "PAGEDOWN": "Page ↓", "INSERT": "Insert", "DELETE": "Delete",
}


def key_label(name):
    if not name:
        return "—"
    if name in KEY_LABELS:
        return T(KEY_LABELS[name])
    if name.startswith("NUM"):
        return T("Numpad ") + name[3:]
    if name.startswith("VK_"):
        ch = eng.user32.MapVirtualKeyW(int(name[3:], 16), 2) & 0xFFFF
        return chr(ch).upper() if ch > 32 else T("Key ") + name[3:]
    return name


def font(size=13, weight="normal"):
    return ctk.CTkFont(family=FONT, size=size, weight=weight)


class Overlay:
    """Kleine Einblendung ueber dem Spielbild: zeigt, welche Belegung gerade gilt.
    Nimmt keine Klicks an und bekommt nie den Fokus."""

    def __init__(self, root):
        self.win = w = tk.Toplevel(root)
        w.overrideredirect(True)
        w.configure(bg=BG)
        w.attributes("-topmost", True)
        w.attributes("-alpha", 0.0)
        self.lbl = tk.Label(w, text="", font=(FONT, 13, "bold"), fg="white", bg=GREY, padx=16, pady=5)
        self.lbl.pack(fill="x")
        self.cv = tk.Canvas(w, bg=BG, highlightthickness=0)
        self.state = None
        w.update_idletasks()
        try:
            u = ctypes.windll.user32
            u.GetParent.restype = ctypes.c_void_p
            u.GetParent.argtypes = [ctypes.c_void_p]
            u.GetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int]
            u.SetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_long]
            self.hwnd = u.GetParent(w.winfo_id()) or w.winfo_id()
            # LAYERED | TRANSPARENT (klick-durchlaessig) | TOOLWINDOW | NOACTIVATE
            u.SetWindowLongW(self.hwnd, -20,
                             u.GetWindowLongW(self.hwnd, -20) | 0x80000 | 0x20 | 0x80 | 0x08000000)
        except Exception:
            self.hwnd = None

    def update(self):
        S = eng.S
        show = bool(eng.cfg["overlay"] and S.enabled and S.fg_ok and S.fg_rect)
        sticks = None
        if S.stick:
            text = T("STICK MODE   mouse = both sticks, mirrored · right mouse button = center"
                     if eng.cfg["stick_mirror"] else
                     "STICK MODE   mouse = R · hold left mouse button = L · right = center")
            color = "#1F6FEB"
            sticks = tuple(round(v, 2) for v in S.sl + S.sr)
        elif S.pending is not None:
            left = max(0.0, S.pending_at - time.perf_counter())
            text, color = (T("DRIVING in {s} s").format(s=f"{left:.1f}") if S.pending else T("ON FOOT …")), AMBER
        else:
            text, color = (T("DRIVING"), ACCENT) if S.drive else (T("ON FOOT"), "#2F8F68")
        state = (show, text, color, S.fg_rect, sticks)
        if state == self.state:
            return
        self.state = state
        if not show:
            self.win.attributes("-alpha", 0.0)
            return
        self.lbl.configure(text=text, bg=color, fg="#1A1205" if color == AMBER else "white")
        if sticks:
            self.draw_sticks(sticks)
            self.cv.pack()
        else:
            self.cv.pack_forget()
        self.win.update_idletasks()
        l, t, r, b = S.fg_rect
        x = (l + r - self.win.winfo_reqwidth()) // 2
        self.win.geometry(f"+{x}+{t + max(40, (b - t) // 14)}")
        self.win.attributes("-alpha", 0.88)

    def draw_sticks(self, sticks):
        k = self.win.winfo_fpixels("1i") / 96          # Bildschirm-Skalierung
        R, pad = 34 * k, 10 * k
        cv = self.cv
        cv.configure(width=int(4 * R + 3 * pad), height=int(2 * R + 2 * pad))
        cv.delete("all")
        for i, name in enumerate("LR"):
            cx, cy = pad + R + i * (2 * R + pad), pad + R
            x, y = sticks[2 * i], sticks[2 * i + 1]
            cv.create_oval(cx - R, cy - R, cx + R, cy + R, outline="#5B6275", width=max(1, int(2 * k)))
            cv.create_line(cx - R, cy, cx + R, cy, fill="#2E3447")
            cv.create_line(cx, cy - R, cx, cy + R, fill="#2E3447")
            cv.create_text(cx - R + 4 * k, cy - R + 2 * k, text=name, fill="#8990A3", anchor="nw",
                           font=(FONT, 9, "bold"))
            d = 7 * k
            px, py = cx + x * (R - d), cy + y * (R - d)
            cv.create_oval(px - d, py - d, px + d, py + d, fill="#FFB454" if (x or y) else "#E9EBF2", outline="")


class App(ctk.CTk):
    def __init__(self):
        try:   # eigenes Taskleisten-Symbol statt des Python-Symbols
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("kbm2pad.app")
        except Exception:
            pass
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=BG)
        self.title("kbm2pad")
        self.geometry("1000x700")
        self.minsize(900, 620)
        self.ico = os.path.join(RES, "icon.ico")
        if os.path.exists(self.ico):
            self.iconbitmap(self.ico)
            self.after(300, lambda: self.iconbitmap(self.ico))

        eng.load_config()
        set_lang(eng.cfg["language"])
        eng.S.enabled = bool(eng.cfg["start_enabled"])
        self.pad_error = ""
        self.retry_at = 0
        self.err_card = None
        try:
            pad = eng.VPad()
        except Exception as e:
            pad, self.pad_error = eng.NullPad(), str(e) or type(e).__name__
        eng.start(pad)

        self.capturing = None          # (ziel, index, deadline)
        self.captured = queue.Queue()
        self.dirty_at = 0
        self.side = self.content = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_ui()

        self.overlay = Overlay(self)
        self.after(33, self.fast)
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(100, self.poll)

    # ---------------------------------------------------------------- Aufbau
    def _build_ui(self, page="home", tab=None):
        """Baut die ganze Oberflaeche (neu) auf - auch nach einem Sprachwechsel."""
        self.cancel_capture()
        for old in (self.side, self.content):
            if old is not None:
                old.destroy()
        self.mode = "keymap"
        self.bind_btns, self.sliders, self.pages, self.nav_btns, self.err_card = {}, {}, {}, {}, None
        self._build_sidebar()
        self.content = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)
        self.pages["home"] = self._build_home()
        self.pages["settings"] = self._build_settings()
        self.show(page)
        if tab:
            self.tabs.set(tab)
        if getattr(self, "overlay", None):
            self.overlay.state = None

    def _build_sidebar(self):
        self.side = side = ctk.CTkFrame(self, fg_color=SIDE, corner_radius=0, width=220)
        side.grid(row=0, column=0, sticky="nsw")
        side.grid_propagate(False)
        side.grid_rowconfigure(5, weight=1)

        head = ctk.CTkFrame(side, fg_color="transparent")
        head.grid(row=0, column=0, padx=20, pady=(24, 28), sticky="w")
        try:
            from PIL import Image
            img = ctk.CTkImage(Image.open(os.path.join(RES, "icon.png")), size=(44, 44))
            ctk.CTkLabel(head, image=img, text="").grid(row=0, column=0, rowspan=2, padx=(0, 12))
        except Exception:
            pass
        ctk.CTkLabel(head, text="kbm2pad", font=font(20, "bold"), text_color=TEXT).grid(row=0, column=1, sticky="w")
        ctk.CTkLabel(head, text=T("for PS5 Remote Play"), font=font(12), text_color=MUTED,
                     height=14).grid(row=1, column=1, sticky="w")

        for i, (key, label) in enumerate((("home", T("Overview")), ("settings", T("Settings")))):
            b = ctk.CTkButton(side, text=label, anchor="w", height=42, corner_radius=10, font=font(14),
                              fg_color="transparent", hover_color=CARD2, text_color=TEXT,
                              command=lambda k=key: self.show(k))
            b.grid(row=1 + i, column=0, padx=14, pady=3, sticky="ew")
            self.nav_btns[key] = b
        side.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(side, text=T("F8  on / off\nF9  driving mode\nF6 / F7  mouse speed"), justify="left",
                     font=font(12), text_color=MUTED).grid(row=6, column=0, padx=22, pady=22, sticky="sw")

    def card(self, parent, **grid):
        c = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=16)
        c.grid(sticky="ew", **grid)
        return c

    def _build_home(self):
        page = ctk.CTkFrame(self.content, fg_color="transparent")
        page.grid_columnconfigure((0, 1), weight=1, uniform="c")
        ctk.CTkLabel(page, text=T("Overview"), font=font(26, "bold"), text_color=TEXT).grid(
            row=0, column=0, columnspan=2, padx=32, pady=(28, 16), sticky="w")

        # Status
        st = self.card(page, row=1, column=0, columnspan=2, padx=32, pady=8)
        st.grid_columnconfigure(1, weight=1)
        self.dot = ctk.CTkLabel(st, text="●", font=font(34), text_color=GREY, width=40)
        self.dot.grid(row=0, column=0, rowspan=2, padx=(24, 10), pady=24)
        self.st_title = ctk.CTkLabel(st, text="", font=font(20, "bold"), text_color=TEXT)
        self.st_title.grid(row=0, column=1, sticky="sw", pady=(22, 0))
        self.st_sub = ctk.CTkLabel(st, text="", font=font(13), text_color=MUTED, height=16)
        self.st_sub.grid(row=1, column=1, sticky="nw", pady=(0, 22))
        self.sw_on = ctk.CTkSwitch(st, text="", width=52, switch_width=52, switch_height=28,
                                   progress_color=ACCENT, command=self.toggle_enabled)
        self.sw_on.grid(row=0, column=2, rowspan=2, padx=24)

        # Fahrmodus
        dr = self.card(page, row=2, column=0, padx=(32, 8), pady=8)
        dr.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(dr, text=T("Driving mode"), font=font(16, "bold"), text_color=TEXT).grid(
            row=0, column=0, padx=22, pady=(18, 0), sticky="w")
        self.drive_sub = ctk.CTkLabel(dr, text="", font=font(12), text_color=MUTED)
        self.drive_sub.grid(row=1, column=0, padx=22, pady=(0, 18), sticky="w")
        self.sw_drive = ctk.CTkSwitch(dr, text="", width=46, progress_color=ACCENT, command=self.toggle_drive)
        self.sw_drive.grid(row=0, column=1, rowspan=2, padx=22)

        # Controller
        co = self.card(page, row=2, column=1, padx=(8, 32), pady=8)
        ctk.CTkLabel(co, text=T("Virtual controller"), font=font(16, "bold"), text_color=TEXT).grid(
            row=0, column=0, padx=22, pady=(18, 0), sticky="w")
        self.pad_lbl = ctk.CTkLabel(co, text="", font=font(12), text_color=MUTED)
        self.pad_lbl.grid(row=1, column=0, padx=22, pady=(0, 18), sticky="w")

        # Hilfe
        hp = self.card(page, row=3, column=0, columnspan=2, padx=32, pady=8)
        ctk.CTkLabel(hp, text=T("How it works"), font=font(16, "bold"), text_color=TEXT).grid(
            row=0, column=0, padx=22, pady=(18, 6), sticky="w")
        steps = (T("1.  Start chiaki-ng or PS Remote Play and connect to your PS5"),
                 T("2.  Click into the game window – kbm2pad takes over automatically"),
                 T("3.  Press the Windows key or F8 to get mouse and keyboard back"))
        for i, s in enumerate(steps):
            ctk.CTkLabel(hp, text=s, font=font(13), text_color=MUTED).grid(
                row=1 + i, column=0, padx=22, pady=(0, 16 if i == 2 else 2), sticky="w")
        if self.pad_error:
            er = ctk.CTkFrame(page, fg_color="#3A1D27", corner_radius=16)
            er.grid(row=4, column=0, columnspan=2, padx=32, pady=8, sticky="ew")
            er.grid_columnconfigure(0, weight=1)
            self.err_card = er
            if driver_msi():
                ctk.CTkLabel(er, text=T("The controller driver (ViGEmBus) is missing."), font=font(13),
                             text_color="#FFC2CE").grid(row=0, column=0, padx=22, pady=18, sticky="w")
                ctk.CTkButton(er, text=T("Install driver"), height=36, corner_radius=10, font=font(13, "bold"),
                              fg_color=ACCENT, hover_color=ACCENT_H,
                              command=self.install_driver).grid(row=0, column=1, padx=22, pady=14)
            else:
                ctk.CTkLabel(er, text=T("The controller driver is missing. Run in PowerShell:"), font=font(13),
                             text_color="#FFC2CE").grid(row=0, column=0, padx=22, pady=(16, 4), sticky="w")
                e = ctk.CTkEntry(er, width=260, font=ctk.CTkFont(family="Consolas", size=13), fg_color=BG,
                                 border_width=0, text_color=TEXT)
                e.insert(0, "pip install vgamepad")
                e.configure(state="readonly")
                e.grid(row=1, column=0, padx=22, pady=(0, 16), sticky="w")
        return page

    def install_driver(self):
        subprocess.Popen(["msiexec", "/i", driver_msi(), "/passive", "/norestart"])

    def _build_settings(self):
        page = ctk.CTkFrame(self.content, fg_color="transparent")
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(page, text=T("Settings"), font=font(26, "bold"), text_color=TEXT).grid(
            row=0, column=0, padx=32, pady=(28, 4), sticky="w")
        tabs = ctk.CTkTabview(page, fg_color=CARD, corner_radius=16, segmented_button_fg_color=CARD2,
                              segmented_button_selected_color=ACCENT, segmented_button_selected_hover_color=ACCENT_H,
                              segmented_button_unselected_color=CARD2, text_color=TEXT)
        tabs.grid(row=1, column=0, padx=32, pady=(0, 24), sticky="nsew")
        self.tabs = tabs
        self._build_bindings(tabs.add(T("Key bindings")))
        self._build_mouse(tabs.add(T("Mouse")))
        self._build_drive(tabs.add(T("Driving mode")))
        self._build_general(tabs.add(T("General")))
        return page

    def _build_bindings(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(2, weight=1)
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=8, pady=(6, 2))
        top.grid_columnconfigure(1, weight=1)
        self.seg = ctk.CTkSegmentedButton(top, values=[T("On foot"), T("Driving mode")], font=font(13), height=34,
                                          fg_color=CARD2, selected_color=ACCENT, selected_hover_color=ACCENT_H,
                                          unselected_color=CARD2, command=self.set_mode)
        self.seg.set(T("On foot"))
        self.seg.grid(row=0, column=0)
        ctk.CTkButton(top, text=T("Restore defaults"), height=34, corner_radius=10, font=font(13),
                      fg_color=CARD2, hover_color="#2E3447", text_color=TEXT,
                      command=self.reset_mode).grid(row=0, column=2)
        self.hint = ctk.CTkLabel(tab, text=T("Click = rebind   ·   Right-click = clear"),
                                 font=font(12), text_color=MUTED)
        self.hint.grid(row=1, column=0, sticky="w", padx=12, pady=(4, 2))

        sc = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        sc.grid(row=2, column=0, sticky="nsew")
        sc.grid_columnconfigure(0, weight=1)
        r = 0
        for title, rows in SECTIONS:
            ctk.CTkLabel(sc, text=T(title).upper(), font=font(11, "bold"), text_color=ACCENT).grid(
                row=r, column=0, columnspan=3, sticky="w", padx=8, pady=(14, 4))
            r += 1
            for target, name, sub in rows:
                row = ctk.CTkFrame(sc, fg_color=CARD2, corner_radius=10)
                row.grid(row=r, column=0, sticky="ew", padx=4, pady=3)
                row.grid_columnconfigure(1, weight=1)
                ctk.CTkLabel(row, text=T(name), font=font(14), text_color=TEXT).grid(
                    row=0, column=0, padx=(16, 8), pady=9, sticky="w")
                ctk.CTkLabel(row, text=T(sub), font=font(12), text_color=MUTED).grid(row=0, column=1, sticky="w")
                for i in range(2):
                    b = ctk.CTkButton(row, text="—", width=170, height=32, corner_radius=8, font=font(13),
                                      fg_color=BG, hover_color="#2E3447", text_color=TEXT,
                                      border_width=1, border_color="#2E3447",
                                      command=lambda t=target, i=i: self.begin_capture(t, i))
                    b.grid(row=0, column=2 + i, padx=(0, 8), pady=6)
                    b.bind("<Button-3>", lambda e, t=target, i=i: self.set_binding(t, i, ""))
                    self.bind_btns[(target, i)] = b
                r += 1
        self.refresh_bindings()

    def _slider(self, tab, row, key, title, desc, lo, hi, fmt):
        ctk.CTkLabel(tab, text=title, font=font(14), text_color=TEXT).grid(
            row=row, column=0, padx=16, pady=(14, 0), sticky="w")
        val = ctk.CTkLabel(tab, text="", font=font(13, "bold"), text_color=ACCENT, width=60, anchor="e")
        val.grid(row=row, column=2, padx=16, pady=(14, 0), sticky="e")
        ctk.CTkLabel(tab, text=desc, font=font(12), text_color=MUTED, height=14).grid(
            row=row + 1, column=0, columnspan=3, padx=16, sticky="w")

        def changed(v):
            eng.cfg[key] = float(v)
            val.configure(text=fmt(float(v)))
            self.mark_dirty()
        s = ctk.CTkSlider(tab, from_=lo, to=hi, width=320, progress_color=ACCENT, button_color=ACCENT,
                          button_hover_color=ACCENT_H, fg_color=CARD2, command=changed)
        s.set(eng.cfg[key])
        s.grid(row=row, column=1, padx=8, pady=(14, 0), sticky="e")
        val.configure(text=fmt(eng.cfg[key]))
        self.sliders[key] = (s, val, fmt)

    def _build_mouse(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        pct = lambda v: f"{v * 100:.0f} %"
        self._slider(tab, 0, "mouse_sens", T("Sensitivity"), T("How strongly the camera reacts to the mouse (F6 / F7)"),
                     0.002, 0.1, lambda v: f"{v * 1000:.0f}")
        self._slider(tab, 2, "mouse_y_scale", T("Vertical"), T("Up/down relative to left/right"),
                     0.3, 2.0, pct)
        self._slider(tab, 4, "smooth", T("Smoothing"), T("Higher = smoother, but slightly slower"), 0.0, 0.9, pct)
        self._slider(tab, 6, "curve", T("Curve"), T("Below 100 %, small movements react more strongly"), 0.4, 1.5, pct)
        self._slider(tab, 8, "anti_deadzone", T("Dead zone compensation"),
                     T("Skips the game's stick dead zone (lower it if the camera jitters)"), 0.0, 0.5, pct)
        self._slider(tab, 10, "walk_factor", T("“Walk slowly” speed"), T("Stick tilt while the key is held"),
                     0.1, 0.9, pct)
        self._slider(tab, 14, "stick_sens", T("Stick mode speed"),
                     T("How far a stick moves per mouse movement (minigames)"), 0.001, 0.012,
                     lambda v: f"{v * 1000:.0f}")
        self._switch_row(tab, 16, "stick_mirror", T("Mirror sticks in stick mode"),
                         T("The left stick follows the right one mirrored. Off: left stick with the mouse button held."))
        ctk.CTkLabel(tab, text=T("Invert Y axis"), font=font(14), text_color=TEXT).grid(
            row=12, column=0, padx=16, pady=(22, 0), sticky="w")
        sw = ctk.CTkSwitch(tab, text="", width=46, progress_color=ACCENT,
                           command=lambda: self.set_cfg("invert_y", bool(sw.get())))
        sw.grid(row=12, column=2, padx=16, pady=(22, 0), sticky="e")
        if eng.cfg["invert_y"]:
            sw.select()

    def _switch_row(self, tab, row, key, title, desc):
        ctk.CTkLabel(tab, text=title, font=font(14), text_color=TEXT).grid(
            row=row, column=0, columnspan=2, padx=16, pady=(14, 0), sticky="w")
        ctk.CTkLabel(tab, text=desc, font=font(12), text_color=MUTED, height=14, justify="left").grid(
            row=row + 1, column=0, columnspan=3, padx=16, sticky="w")
        sw = ctk.CTkSwitch(tab, text="", width=46, progress_color=ACCENT,
                           command=lambda: self.set_cfg(key, bool(sw.get())))
        sw.grid(row=row, column=2, padx=16, pady=(14, 0), sticky="e")
        if eng.cfg[key]:
            sw.select()

    def _build_drive(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        self._switch_row(tab, 0, "auto_drive", T("Switch driving mode automatically"),
                         T("The keys under Key bindings → Vehicle switch the layout. F9 always works."))
        self._switch_row(tab, 2, "hold_enter", T("Hold = get in"),
                         T("Hold the enter key = driving mode, tap = on foot. "
                           "Off: every press = driving mode."))
        self._slider(tab, 4, "hold_time", T("Duration for “hold”"), T("How long you have to hold the key"),
                     0.2, 1.0, lambda v: f"{v:.2f} s")
        self._slider(tab, 6, "auto_drive_delay", T("Delay when getting in"),
                     T("The on-foot layout stays active this long after the key press (walk to the vehicle)"),
                     0.0, 5.0, lambda v: f"{v:.1f} s")
        self._switch_row(tab, 8, "mode_sound", T("Sound when switching"),
                         T("High tone = driving mode, low tone = on foot"))
        self._switch_row(tab, 10, "overlay", T("Show mode in the game window"),
                         T("Small overlay at the top of the game window: DRIVING or ON FOOT"))
        ctk.CTkLabel(
            tab, justify="left", font=font(12), text_color=MUTED, wraplength=560,
            text=T("The game runs on the PS5, so kbm2pad cannot see whether you are actually in a vehicle – "
                   "it only goes by how you press the key.")).grid(
            row=12, column=0, columnspan=3, padx=16, pady=(26, 0), sticky="w")

    def _build_general(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(tab, text=T("Play via"), font=font(14), text_color=TEXT).grid(
            row=0, column=0, padx=16, pady=(14, 0), sticky="w")
        ctk.CTkLabel(tab, text=T("kbm2pad takes over mouse and keyboard in these programs."),
                     font=font(12), text_color=MUTED, height=14).grid(row=1, column=0, columnspan=2, padx=16, sticky="w")
        self.app_menu = ctk.CTkOptionMenu(
            tab, values=[T(k) for k in APPS], width=300, height=34, corner_radius=8, font=font(13),
            dropdown_font=font(13), fg_color=CARD2, button_color=ACCENT, button_hover_color=ACCENT_H,
            dropdown_fg_color=CARD2, dropdown_hover_color=ACCENT, text_color=TEXT, command=self.pick_app)
        self.app_menu.grid(row=0, column=1, padx=16, pady=(14, 0), sticky="e")

        ctk.CTkLabel(tab, text=T("Program name"), font=font(14), text_color=TEXT).grid(
            row=2, column=0, padx=16, pady=(22, 0), sticky="w")
        ctk.CTkLabel(tab, text=T("Part of the EXE name, several separated by commas. Leave empty = active in every window."),
                     font=font(12), text_color=MUTED, height=14).grid(row=3, column=0, columnspan=2, padx=16, sticky="w")
        self.exe_entry = ctk.CTkEntry(tab, width=300, height=34, corner_radius=8, fg_color=BG,
                                      border_color="#2E3447", text_color=TEXT, font=font(13))
        self.exe_entry.insert(0, eng.cfg["foreground_exe"])
        self.exe_entry.grid(row=2, column=1, padx=16, pady=(22, 0), sticky="e")
        self.exe_entry.bind("<KeyRelease>", lambda e: self.exe_changed())
        self.sync_app_menu()

        ctk.CTkLabel(tab, text=T("Enable on startup"), font=font(14), text_color=TEXT).grid(
            row=4, column=0, padx=16, pady=(22, 0), sticky="w")
        ctk.CTkLabel(tab, text=T("Otherwise only with F8 or the switch on the overview."),
                     font=font(12), text_color=MUTED, height=14).grid(row=5, column=0, padx=16, sticky="w")
        sw = ctk.CTkSwitch(tab, text="", width=46, progress_color=ACCENT,
                           command=lambda: self.set_cfg("start_enabled", bool(sw.get())))
        sw.grid(row=4, column=1, rowspan=2, padx=16, pady=(22, 0), sticky="e")
        if eng.cfg["start_enabled"]:
            sw.select()
        ctk.CTkLabel(tab, text=T("Language"), font=font(14), text_color=TEXT).grid(
            row=6, column=0, padx=16, pady=(22, 0), sticky="w")
        ctk.CTkLabel(tab, text=T("Language of the interface."),
                     font=font(12), text_color=MUTED, height=14).grid(row=7, column=0, padx=16, sticky="w")
        self.lang_menu = ctk.CTkOptionMenu(
            tab, values=list(LANGS.values()), width=300, height=34, corner_radius=8, font=font(13),
            dropdown_font=font(13), fg_color=CARD2, button_color=ACCENT, button_hover_color=ACCENT_H,
            dropdown_fg_color=CARD2, dropdown_hover_color=ACCENT, text_color=TEXT, command=self.pick_lang)
        self.lang_menu.set(LANGS.get(eng.cfg["language"], LANGS["en"]))
        self.lang_menu.grid(row=6, column=1, padx=16, pady=(22, 0), sticky="e")
        ctk.CTkLabel(
            tab, justify="left", font=font(12), text_color=MUTED, wraplength=560,
            text=T("PS Remote Play: The official app detects kbm2pad as a DualShock 4 controller on a USB cable. "
                   "Start kbm2pad first, then PS Remote Play – and do not connect a real controller as well.")
        ).grid(row=8, column=0, columnspan=2, padx=16, pady=(26, 0), sticky="w")
        ctk.CTkLabel(tab, text=T("Settings are saved automatically:") + f"\n{eng.CONFIG_PATH}",
                     justify="left", font=font(12), text_color=MUTED, wraplength=600).grid(
            row=9, column=0, columnspan=2, padx=16, pady=(30, 0), sticky="w")

    # ---------------------------------------------------------------- Aktionen
    def show(self, key):
        for k, p in self.pages.items():
            if k == key:
                p.grid(row=0, column=0, sticky="nsew")
            else:
                p.grid_forget()
        for k, b in self.nav_btns.items():
            b.configure(fg_color=ACCENT if k == key else "transparent",
                        hover_color=ACCENT_H if k == key else CARD2)

    def mark_dirty(self):
        self.dirty_at = time.time() + 0.6

    def set_cfg(self, key, value):
        eng.cfg[key] = value
        self.mark_dirty()

    def sync_app_menu(self):
        cur = sorted(eng.fg_names())
        for label, names in APPS.items():
            if names is None or sorted(n.strip().lower() for n in names.split(",")) == cur:
                self.app_menu.set(T(label))
                return

    def pick_lang(self, label):
        code = next((c for c, n in LANGS.items() if n == label), "en")
        if code == eng.cfg["language"]:
            return
        eng.cfg["language"] = set_lang(code)
        self.mark_dirty()
        # erst nach dem Klick neu aufbauen (das Auswahlfeld loescht sich sonst selbst)
        self.after(60, lambda: self._build_ui("settings", T("General")))

    def pick_app(self, label):
        names = {T(k): v for k, v in APPS.items()}[label]
        if names is None:
            self.exe_entry.focus_set()
            return
        self.exe_entry.delete(0, "end")
        self.exe_entry.insert(0, names)
        self.set_cfg("foreground_exe", names)

    def exe_changed(self):
        self.set_cfg("foreground_exe", self.exe_entry.get().strip())
        self.sync_app_menu()

    def toggle_enabled(self):
        eng.S.enabled = bool(self.sw_on.get())

    def toggle_drive(self):
        eng.S.drive = bool(self.sw_drive.get())

    def set_mode(self, value):
        self.cancel_capture()
        self.mode = "drive_keymap" if value == T("Driving mode") else "keymap"
        self.refresh_bindings()

    def reset_mode(self):
        self.cancel_capture()
        eng.reset_keymap(self.mode)
        self.refresh_bindings()
        self.mark_dirty()

    def refresh_bindings(self):
        m = eng.cfg[self.mode]
        for (target, i), b in self.bind_btns.items():
            k = m[target][i]
            b.configure(text=key_label(k), text_color=TEXT if k else GREY, border_color="#2E3447", fg_color=BG)

    def set_binding(self, target, i, name):
        self.cancel_capture()
        m = eng.cfg[self.mode]
        if name:                                   # eine Taste gehoert immer nur zu einer Funktion
            for keys in m.values():
                for j, k in enumerate(keys):
                    if k == name:
                        keys[j] = ""
        m[target][i] = name
        eng.rebuild_maps()
        self.refresh_bindings()
        self.mark_dirty()

    def begin_capture(self, target, i):
        if self.capturing:
            return
        while not self.captured.empty():
            self.captured.get_nowait()
        self.capturing = (target, i, time.time() + 5)
        self.bind_btns[(target, i)].configure(border_color=ACCENT, fg_color="#241F45", text_color=TEXT)
        eng.capture = self.captured.put

    def cancel_capture(self):
        if self.capturing:
            eng.capture = None
            self.capturing = None
            self.refresh_bindings()

    # ---------------------------------------------------------------- Zyklus
    def poll(self):
        S = eng.S
        # Tastenbelegung aufnehmen
        if self.capturing:
            target, i, deadline = self.capturing
            try:
                name = self.captured.get_nowait()
                self.capturing = None
                self.set_binding(target, i, name)
            except queue.Empty:
                left = deadline - time.time()
                if left <= 0:
                    self.cancel_capture()
                else:
                    self.bind_btns[(target, i)].configure(text=T("Press a key …") + f"  {left:.0f}")

        # Treiber fehlte beim Start: regelmaessig neu versuchen (z.B. nach der Installation)
        if self.pad_error and time.time() >= self.retry_at:
            self.retry_at = time.time() + 3
            try:
                eng.PAD = eng.VPad()
                self.pad_error = S.error = ""
                if self.err_card:
                    self.err_card.grid_forget()
            except Exception:
                pass

        # Status
        if self.pad_error:
            col, title, sub = RED, T("No virtual controller"), T("The ViGEmBus driver is not installed")
        elif S.error:
            col, title, sub = RED, T("Error"), S.error
        elif not S.enabled:
            col, title, sub = GREY, T("Off"), T("Mouse and keyboard behave normally")
        elif S.fg_ok:
            col, title, sub = GREEN, T("Active"), T("Mouse and keyboard control the controller") + \
                (T(" · driving mode") if S.drive else "")
        else:
            want = {"chiaki": "chiaki-ng", "remoteplay": "PS Remote Play"}
            want = T(" or ").join(want.get(n, n) for n in eng.fg_names()) or "?"
            col, title, sub = AMBER, T("Ready"), T("Waiting for {want} in the foreground").format(want=want)
        self.dot.configure(text_color=col)
        self.st_title.configure(text=title)
        self.st_sub.configure(text=sub)
        km = eng.cfg["keymap"]
        ent, ext = (key_label(km[t][0] or km[t][1]) for t in eng.MODE_TARGETS)
        self.drive_sub.configure(
            text=T("Switch manually with F9") if not eng.cfg["auto_drive"]
            else T("Hold {k} = drive · tap {k} = on foot · F9").format(k=ent) if eng.cfg["hold_enter"]
            else T("{a} get in · {b} get out · F9").format(a=ent, b=ext))
        self.overlay.update()
        self.pad_lbl.configure(text=T("Driver missing") if self.pad_error else T("DualShock 4 connected"),
                               text_color=RED if self.pad_error else GREEN)
        for sw, state in ((self.sw_on, S.enabled), (self.sw_drive, S.drive)):
            if bool(sw.get()) != state:
                sw.select() if state else sw.deselect()

        # per F6/F7 geaenderte Empfindlichkeit uebernehmen
        if S.cfg_dirty:
            S.cfg_dirty = False
            s, val, fmt = self.sliders["mouse_sens"]
            s.set(eng.cfg["mouse_sens"])
            val.configure(text=fmt(eng.cfg["mouse_sens"]))
            self.mark_dirty()
        if self.dirty_at and time.time() >= self.dirty_at:
            self.dirty_at = 0
            try:
                eng.save_config()
            except OSError:
                pass
        self.after(100, self.poll)

    def fast(self):
        """Im Stick-Modus die Stick-Anzeige fluessig nachfuehren."""
        if eng.S.stick:
            self.overlay.update()
        self.after(33, self.fast)

    def on_close(self):
        eng.capture = None
        if self.dirty_at:
            try:
                eng.save_config()
            except OSError:
                pass
        eng.stop()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
