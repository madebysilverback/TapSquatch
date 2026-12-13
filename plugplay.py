"""
Tapsquatch - the "just works" parts (Made by Silverback)

  * MenuWatcher  - learns, per game, how to tell menus from gameplay by
                   watching the mouse pointer, then switches controls itself
  * updates      - checks GitHub for a newer Tapsquatch and installs it
  * autostart    - start with Windows (current user only, no admin)
  * Tray         - a tray icon so closing the window keeps Tapsquatch running
  * steam_input_hint - spots Steam turning the DualSense into an Xbox pad

Nothing here is needed for a game to work: every piece fails quietly.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

IS_WINDOWS = sys.platform == "win32"
RELEASES_API = "https://api.github.com/repos/madebysilverback/TapSquatch/releases/latest"
AGENT = "Tapsquatch-Updater (+https://tapsquatch.madebysilverback.com)"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

if IS_WINDOWS:
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32

    class _CURSORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD),
                    ("hCursor", wintypes.HANDLE), ("ptScreenPos", wintypes.POINT)]


# =========================================================================
# Versions and updates
# =========================================================================

def version_tuple(text):
    """'v0.9.5.1' -> (0, 9, 5, 1); '0.9.5' -> (0, 9, 5, 0)."""
    nums = [int(n) for n in re.findall(r"\d+", text or "")][:4]
    return tuple(nums + [0] * (4 - len(nums)))


def check_for_update(current, timeout=15):
    """(version, download_url) of a newer release, or None."""
    req = urllib.request.Request(RELEASES_API, headers={"User-Agent": AGENT,
                                                        "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        rel = json.loads(r.read().decode("utf-8"))
    if rel.get("draft") or rel.get("prerelease"):
        return None
    tag = rel.get("tag_name", "")
    if version_tuple(tag) <= version_tuple(current):
        return None
    for a in rel.get("assets", []):
        url = a.get("browser_download_url", "")
        if a.get("name", "").lower() == "tapsquatch-setup.exe" and \
                url.startswith("https://github.com/madebysilverback/TapSquatch/releases/download/"):
            return tag.lstrip("v"), url
    return None


def download_update(version, url, timeout=120):
    """Saves the installer in the temp folder and returns its path."""
    path = os.path.join(tempfile.gettempdir(), f"Tapsquatch-Setup-{version}.exe")
    if os.path.isfile(path) and os.path.getsize(path) > 1_000_000:
        return path
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    part = path + ".part"
    with urllib.request.urlopen(req, timeout=timeout) as r, open(part, "wb") as f:
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            f.write(chunk)
    if os.path.getsize(part) < 1_000_000:          # an error page, not an installer
        os.remove(part)
        raise RuntimeError("download was incomplete")
    os.replace(part, path)
    return path


def run_installer(path):
    """Installs over this copy with no questions; the installer starts Tapsquatch again."""
    flags = 0x00000008 | 0x00000200 if IS_WINDOWS else 0     # DETACHED_PROCESS | NEW_PROCESS_GROUP
    subprocess.Popen([path, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS",
                      "/TAPSQUATCHUPDATE=1"], creationflags=flags, close_fds=True)


# =========================================================================
# Start with Windows
# =========================================================================

def _launch_command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --tray'
    return f'"{sys.executable}" "{os.path.abspath(sys.argv[0])}" --tray'


def autostart_enabled():
    if not IS_WINDOWS:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, "Tapsquatch")
            return True
    except OSError:
        return False


def set_autostart(on):
    if not IS_WINDOWS:
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, "Tapsquatch", 0, winreg.REG_SZ, _launch_command())
        else:
            try:
                winreg.DeleteValue(k, "Tapsquatch")
            except OSError:
                pass


# =========================================================================
# Tray icon
# =========================================================================

class Tray:
    """Tray icon with Open / Quit. Calls back on the Tk thread via root.after."""

    def __init__(self, root, icon_path, on_open, on_quit):
        self.icon = None
        try:
            import pystray
            from PIL import Image
            img = Image.open(icon_path)
            menu = pystray.Menu(
                pystray.MenuItem("Open Tapsquatch", lambda: root.after(0, on_open), default=True),
                pystray.MenuItem("Quit", lambda: root.after(0, on_quit)))
            self.icon = pystray.Icon("Tapsquatch", img, "Tapsquatch", menu)
            self.icon.run_detached()
        except Exception:  # noqa: BLE001
            self.icon = None               # no tray: closing the window quits, as before

    @property
    def ok(self):
        return self.icon is not None

    def notify(self, text):
        try:
            if self.icon:
                self.icon.notify(text, "Tapsquatch")
        except Exception:  # noqa: BLE001
            pass

    def stop(self):
        try:
            if self.icon:
                self.icon.stop()
        except Exception:  # noqa: BLE001
            pass


# =========================================================================
# Steam Input
# =========================================================================

def steam_input_hint(pad_name):
    """A warning when Steam has turned the DualSense into a pretend Xbox controller."""
    n = (pad_name or "").lower()
    if any(w in n for w in ("xbox", "xinput", "x-box", "steam virtual", "steam controller")):
        return ("Steam is changing your DualSense into an Xbox controller, so the PS button and "
                "some buttons won't work here. In Steam: right-click the game, Properties, "
                "Controller, and choose 'Disable Steam Input'.")
    return None


# =========================================================================
# Menu detection
# =========================================================================

def pointer_signals():
    """
    (showing, clipped, centred) for the window in front, or None.
      showing - Windows is drawing the mouse pointer
      clipped - the pointer is held inside an area smaller than the screen
      centred - the pointer sits in the middle of the game window (games
                that steer the camera with the mouse keep pulling it there)
    """
    if not IS_WINDOWS:
        return None
    try:
        ci = _CURSORINFO()
        ci.cbSize = ctypes.sizeof(_CURSORINFO)
        if not user32.GetCursorInfo(ctypes.byref(ci)):
            return None
        showing = bool(ci.flags & 1)
        clip = wintypes.RECT()
        user32.GetClipCursor(ctypes.byref(clip))
        sw, sh = user32.GetSystemMetrics(78), user32.GetSystemMetrics(79)   # whole desktop
        clipped = (clip.right - clip.left) < sw - 2 or (clip.bottom - clip.top) < sh - 2
        hwnd = user32.GetForegroundWindow()
        win = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(win))
        cx, cy = (win.left + win.right) // 2, (win.top + win.bottom) // 2
        p = ci.ptScreenPos
        centred = abs(p.x - cx) <= 6 and abs(p.y - cy) <= 6
        return showing, clipped, centred
    except Exception:  # noqa: BLE001
        return None


class MenuWatcher:
    """
    Learns one game at a time. Every sample is (pointer signals, which
    controls are on). Samples taken soon after the player or the game chose
    the controls (Options, PS + Options, Triangle to continue) are trusted
    most. Once one combination of signals has been seen for a few seconds
    and nearly always means the same thing, it becomes a rule: when it
    shows up, the matching controls switch on by themselves.

    A player switching by hand straight after an automatic switch tells
    the watcher that rule was wrong, and it's forgotten.
    """

    SAMPLE = 0.2          # seconds between looks
    TRUST = 20.0          # seconds after a chosen switch during which samples count
    NEED = 15             # samples (3 s) before a combination can become a rule
    SURE = 0.95
    STEADY = 0.4          # a combination must last this long before switching

    def __init__(self, store):
        self.store = store                  # {"combo": [game_count, menu_count]} (saved per game)
        self.next = 0.0
        self.trusted_until = 0.0
        self.combo = None
        self.combo_since = 0.0
        self.last_auto = (None, 0.0)        # (combo, time) of the last automatic switch
        self.log = []

    @staticmethod
    def key(sig):
        return "".join("1" if v else "0" for v in sig)

    def chosen(self, now):
        """The controls were just chosen by the player or a known game screen."""
        combo, t = self.last_auto
        if combo is not None and now - t < 4.0:
            self.store.pop(combo, None)     # they undid our switch: that rule was wrong
            self.last_auto = (None, 0.0)
        self.trusted_until = now + self.TRUST

    def rule(self, combo):
        g, m = self.store.get(combo, [0, 0])
        if g + m < self.NEED:
            return None
        if m / (g + m) >= self.SURE:
            return True
        if g / (g + m) >= self.SURE:
            return False
        return None

    def update(self, now, menu_on, sig=None):
        """Returns True/False to switch menu controls on/off, or None to leave them."""
        if now < self.next:
            return None
        self.next = now + self.SAMPLE
        sig = sig if sig is not None else pointer_signals()
        if sig is None:
            return None
        combo = self.key(sig)
        if combo != self.combo:
            self.combo, self.combo_since = combo, now
        if len(self.log) < 3000:
            self.log.append((round(now, 1), combo, int(menu_on), int(now < self.trusted_until)))
        if now < self.trusted_until:
            c = self.store.setdefault(combo, [0, 0])
            c[1 if menu_on else 0] += 1
            if sum(c) > 600:                # keep it light and able to change its mind
                c[0], c[1] = c[0] // 2, c[1] // 2
            return None
        want = self.rule(combo)
        if want is None or want == menu_on or now - self.combo_since < self.STEADY:
            return None
        self.last_auto = (combo, now)
        return want

    def save_log(self, path):
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("time,signals(showing clipped centred),menu_controls,trusted\n")
                for row in self.log:
                    f.write(",".join(str(x) for x in row) + "\n")
        except OSError:
            pass
