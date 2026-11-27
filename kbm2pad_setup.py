"""kbm2pad-Setup: kopiert kbm2pad.exe, installiert den ViGEmBus-Treiber und legt Verknuepfungen an."""
import ctypes
import ctypes.wintypes as wt
import os
import shutil
import subprocess
import sys
import threading
import winreg

import customtkinter as ctk

RES = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
NOWIN = 0x08000000        # CREATE_NO_WINDOW


def _folder(csidl):
    buf = ctypes.create_unicode_buffer(wt.MAX_PATH)
    ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf)
    return buf.value


DEST = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "Programs", "kbm2pad")
START_DIR = _folder(0x02)     # Startmenue > Programme
DESK_DIR = _folder(0x10)      # Desktop
REG_NAME = "kbm2pad"
UNINST = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"

BG, CARD, ACCENT, ACCENT_H = "#0F1117", "#1A1E2B", "#7C5CFF", "#6747F0"
TEXT, MUTED, GREEN, RED = "#E9EBF2", "#8990A3", "#3DDC97", "#FF5C7A"


def res(name):
    return os.path.join(RES, name)


def driver_installed():
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\ViGEmBus"))
        return True
    except OSError:
        return False


def make_shortcut(lnk, target):
    # WScript.Shell kann nicht in Ordner mit Sonderzeichen (z.B. kyrillischer Desktop-Name) speichern.
    # Deshalb die Verknuepfung neben der EXE erzeugen und danach an den Zielort verschieben.
    tmp = os.path.join(os.path.dirname(target), "_shortcut.lnk")
    q = lambda s: s.replace("'", "''")
    ps = (f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{q(tmp)}');"
          f"$s.TargetPath='{q(target)}';$s.WorkingDirectory='{q(os.path.dirname(target))}';"
          f"$s.IconLocation='{q(target)}';$s.Save()")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                   check=True, capture_output=True, creationflags=NOWIN)
    os.makedirs(os.path.dirname(lnk), exist_ok=True)
    os.replace(tmp, lnk) if os.path.splitdrive(tmp)[0].lower() == os.path.splitdrive(lnk)[0].lower() \
        else shutil.move(tmp, lnk)


def install(want_driver, want_desktop, status=lambda s: None):
    """Fuehrt die Installation aus. Gibt eine Warnung (Text) zurueck oder ''."""
    warn = ""
    status("Programm wird kopiert …")
    subprocess.run(["taskkill", "/im", "kbm2pad.exe", "/f"], capture_output=True, creationflags=NOWIN)
    os.makedirs(DEST, exist_ok=True)
    exe = os.path.join(DEST, "kbm2pad.exe")
    shutil.copy2(res("kbm2pad.exe"), exe)

    if want_driver:
        status("Treiber wird installiert – bitte die Windows-Abfrage bestätigen …")
        rc = subprocess.run(["msiexec", "/i", res("ViGEmBusSetup_x64.msi"), "/passive", "/norestart"]).returncode
        if rc == 3010:
            warn = "Der Treiber braucht einen Neustart von Windows."
        elif rc != 0:
            warn = ("Der Treiber wurde nicht installiert (abgebrochen oder Fehler %d). "
                    "Du kannst ihn später in kbm2pad nachinstallieren." % rc)

    status("Verknüpfungen werden angelegt …")
    links = [os.path.join(START_DIR, "kbm2pad.lnk")]
    if want_desktop:
        links.append(os.path.join(DESK_DIR, "kbm2pad.lnk"))
    made = []
    for lnk in links:
        try:
            make_shortcut(lnk, exe)
            made.append(lnk)
        except Exception:          # eine fehlende Verknuepfung soll die Installation nicht abbrechen
            warn = (warn + " " if warn else "") + f"Verknüpfung konnte nicht angelegt werden: {lnk}"
    links = made

    # Eintrag unter "Installierte Apps" inkl. Deinstallation
    key_path = UNINST + "\\" + REG_NAME
    un = ('cmd.exe /c taskkill /im kbm2pad.exe /f >nul 2>&1 & '
          + " & ".join(f'del "{lnk}"' for lnk in links)
          + f' & reg delete "HKCU\\{key_path}" /f & rmdir /s /q "{DEST}"')
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as k:
        for name, val in (("DisplayName", "kbm2pad"), ("DisplayVersion", "1.0"), ("DisplayIcon", exe),
                          ("InstallLocation", DEST), ("UninstallString", un)):
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, val)
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)
    return warn


class Setup(ctk.CTk):
    def __init__(self):
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=BG)
        self.title("kbm2pad Setup")
        self.geometry("520x500")
        self.resizable(False, False)
        ico = res("icon.ico")
        if os.path.exists(ico):
            self.iconbitmap(ico)
            self.after(300, lambda: self.iconbitmap(ico))
        f = lambda size=13, weight="normal": ctk.CTkFont(family="Segoe UI", size=size, weight=weight)
        self.state_msg, self.result = "", None

        try:
            from PIL import Image
            img = ctk.CTkImage(Image.open(res("icon.png")), size=(72, 72))
            ctk.CTkLabel(self, image=img, text="").pack(pady=(30, 8))
        except Exception:
            pass
        ctk.CTkLabel(self, text="kbm2pad installieren", font=f(22, "bold"), text_color=TEXT).pack()
        ctk.CTkLabel(self, text="Tastatur und Maus für chiaki-ng", font=f(13), text_color=MUTED).pack(pady=(0, 16))

        card = ctk.CTkFrame(self, fg_color=CARD, corner_radius=16)
        card.pack(fill="x", padx=32)
        have = driver_installed()
        self.cb_driver = ctk.CTkCheckBox(
            card, font=f(13), text_color=TEXT, fg_color=ACCENT, hover_color=ACCENT_H,
            text="Controller-Treiber (ViGEmBus) – bereits installiert" if have
            else "Controller-Treiber (ViGEmBus) installieren")
        self.cb_driver.pack(anchor="w", padx=20, pady=(18, 8))
        if have:
            self.cb_driver.configure(state="disabled")
        else:
            self.cb_driver.select()
        self.cb_desk = ctk.CTkCheckBox(card, text="Verknüpfung auf dem Desktop", font=f(13), text_color=TEXT,
                                       fg_color=ACCENT, hover_color=ACCENT_H)
        self.cb_desk.select()
        self.cb_desk.pack(anchor="w", padx=20, pady=(8, 8))
        ctk.CTkLabel(card, text=f"Ziel: {DEST}", font=f(11), text_color=MUTED, wraplength=420,
                     justify="left").pack(anchor="w", padx=20, pady=(4, 16))

        self.status = ctk.CTkLabel(self, text="", font=f(12), text_color=MUTED, wraplength=450)
        self.status.pack(pady=(14, 6))
        self.btn = ctk.CTkButton(self, text="Installieren", height=44, width=220, corner_radius=12,
                                 font=f(15, "bold"), fg_color=ACCENT, hover_color=ACCENT_H, command=self.go)
        self.btn.pack(pady=(4, 0))

    def go(self):
        self.btn.configure(state="disabled", text="Wird installiert …")
        self.cb_driver.configure(state="disabled")
        self.cb_desk.configure(state="disabled")
        args = (bool(self.cb_driver.get()) and not driver_installed(), bool(self.cb_desk.get()))

        def work():
            try:
                self.result = ("ok", install(*args, status=lambda s: setattr(self, "state_msg", s)))
            except Exception as e:
                self.result = ("error", str(e))
        threading.Thread(target=work, daemon=True).start()
        self.after(100, self.poll)

    def poll(self):
        if not self.result:
            self.status.configure(text=self.state_msg)
            self.after(100, self.poll)
            return
        kind, msg = self.result
        if kind == "error":
            self.status.configure(text="Installation fehlgeschlagen: " + msg, text_color=RED)
            self.btn.configure(state="normal", text="Schließen", command=self.destroy)
        else:
            self.status.configure(text=msg or "Fertig – kbm2pad ist installiert.",
                                  text_color=RED if msg else GREEN)
            self.btn.configure(state="normal", text="kbm2pad starten", command=self.launch)

    def launch(self):
        subprocess.Popen([os.path.join(DEST, "kbm2pad.exe")], cwd=DEST)
        self.destroy()


if __name__ == "__main__":
    Setup().mainloop()
