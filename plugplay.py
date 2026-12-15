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
    user32.MonitorFromWindow.restype = wintypes.HANDLE
    user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    user32.GetDC.restype = wintypes.HANDLE
    user32.GetDC.argtypes = [wintypes.HWND]
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HANDLE]
    user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
    user32.GetForegroundWindow.restype = wintypes.HWND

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


def run_installer(path, log_path, silent=True):
    """
    Installs over this copy and starts Tapsquatch again. A hidden helper waits
    until this Tapsquatch has fully closed first (a running program can't be
    replaced), then runs the installer, which writes log_path.
    """
    pid = os.getpid()
    q = lambda s: s.replace("'", "''")                     # PowerShell single-quoted text
    args = ["/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS", f'/LOG="{log_path}"']
    if silent:
        args.insert(0, "/VERYSILENT")
    arglist = ",".join(f"'{q(a)}'" for a in args)
    script = (f"try {{ Wait-Process -Id {pid} -Timeout 90 -ErrorAction SilentlyContinue }} catch {{}}; "
              f"Start-Sleep -Milliseconds 1500; "
              f"Start-Process -FilePath '{q(path)}' -ArgumentList {arglist}")
    flags = 0x08000000 | 0x00000200 if IS_WINDOWS else 0   # CREATE_NO_WINDOW | NEW_PROCESS_GROUP
    subprocess.Popen(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                      "-WindowStyle", "Hidden", "-Command", script], creationflags=flags, close_fds=True)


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
# Borderless window (so the button list can show over old full-screen games)
# =========================================================================

def find_display_inis(game_dir):
    """Unreal-engine screen settings: an .ini (not *User.ini) with [WinDrv.WindowsClient] StartupFullscreen."""
    out = []
    if not game_dir or not os.path.isdir(game_dir):
        return out
    base = os.path.abspath(game_dir).rstrip("\\/").count(os.sep)
    for d, dirs, files in os.walk(game_dir):
        depth = os.path.abspath(d).count(os.sep) - base
        if depth >= 2:
            dirs[:] = []
        if "localization" in d.lower():       # language master copies, not the ones the game reads
            continue
        for fn in files:
            low = fn.lower()
            if low.endswith(".ini") and not low.endswith("user.ini") and not low.startswith(("def", "default")):
                path = os.path.join(d, fn)
                try:
                    if os.path.getsize(path) > 300_000:
                        continue
                    with open(path, "rb") as f:
                        raw = f.read().decode("latin-1").replace("\x00", "")
                except OSError:
                    continue
                if "[WinDrv.WindowsClient]" in raw and "StartupFullscreen" in raw:
                    out.append(path)
    return out


def windowed_ini_text(text, width, height):
    """The same settings text, set to start in a window of width x height. None if already so."""
    lines = text.splitlines(keepends=True)
    start = next((i for i, l in enumerate(lines) if l.strip().lower() == "[windrv.windowsclient]"), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("[")), len(lines))
    want = {"startupfullscreen": "False", "windowedviewportx": str(width), "windowedviewporty": str(height)}
    names = {"startupfullscreen": "StartupFullscreen", "windowedviewportx": "WindowedViewportX",
             "windowedviewporty": "WindowedViewportY"}
    eol = "\r\n" if "\r\n" in text else "\n"
    seen, new = set(), list(lines)
    for i in range(start + 1, end):
        if "=" in lines[i]:
            k = lines[i].split("=", 1)[0].strip().lower()
            if k in want:
                seen.add(k)
                ending = lines[i][len(lines[i].rstrip("\r\n")):] or eol
                new[i] = f"{lines[i].split('=', 1)[0]}={want[k]}{ending}"
    extra = [f"{names[k]}={v}{eol}" for k, v in want.items() if k not in seen]
    new[start + 1:start + 1] = extra
    return None if new == lines else "".join(new)


def fullscreen_ini_text(text):
    """The same settings text, set back to start in full screen. None if already so."""
    new = __import__("re").sub(r"(?im)^(StartupFullscreen\s*=\s*)False", r"\1True", text)
    return None if new == text else new


def screen_pixels():
    """The main screen's real size in pixels (ignores display scaling)."""
    if not IS_WINDOWS:
        return None
    gdi32 = ctypes.windll.gdi32
    hdc = user32.GetDC(0)
    try:
        gdi32.GetDeviceCaps.argtypes = [wintypes.HANDLE, ctypes.c_int]
        return gdi32.GetDeviceCaps(hdc, 118), gdi32.GetDeviceCaps(hdc, 117)   # DESKTOPHORZRES / VERTRES
    finally:
        user32.ReleaseDC(0, hdc)


def sharp_on_scaled_screens(exe_path):
    """Windows' 'Override high DPI scaling: Application' for an old game, so it isn't blurry."""
    if not IS_WINDOWS or not exe_path:
        return
    import winreg
    key = r"Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as k:
        try:
            current = winreg.QueryValueEx(k, exe_path)[0]
        except OSError:
            current = ""
        if "HIGHDPIAWARE" not in current:
            flags = " ".join(x for x in ["~", current.replace("~", "").strip(), "HIGHDPIAWARE"] if x).strip()
            winreg.SetValueEx(k, exe_path, 0, winreg.REG_SZ, flags)


def make_borderless(hwnd):
    """Strip the window's frame and fill its screen. Returns True if it changed anything."""
    if not IS_WINDOWS or not hwnd:
        return False
    GWL_STYLE = -16
    style = user32.GetWindowLongW(hwnd, GWL_STYLE) & 0xFFFFFFFF
    frame = 0x00C00000 | 0x00040000            # caption | sizing border
    mon = user32.MonitorFromWindow(hwnd, 2)

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if not user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
        return False
    r = mi.rcMonitor
    win = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(win))
    covers = (win.left, win.top, win.right, win.bottom) == (r.left, r.top, r.right, r.bottom)
    if not (style & frame) and covers:
        return False                            # already borderless and full size
    user32.SetWindowLongW(hwnd, GWL_STYLE, ctypes.c_long((style & ~frame) & 0xFFFFFFFF).value)
    user32.SetWindowPos(hwnd, 0, r.left, r.top, r.right - r.left, r.bottom - r.top,
                        0x0020 | 0x0040 | 0x0200)   # FRAMECHANGED | SHOWWINDOW | NOOWNERZORDER
    return True


# =========================================================================
# d3d8to9: old DirectX 8 games -> DirectX 9, so Windows can draw over them
# =========================================================================

ADDON_MARK = "tapsquatch-d3d8to9.txt"


def addon_source():
    base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(base, "addons", "d3d8to9", "d3d8.dll")
    return path if os.path.isfile(path) else None


def directx9_runtime_present():
    """d3d8to9 needs Microsoft's d3dx9_43.dll (32-bit copy for 32-bit games)."""
    win = os.environ.get("SystemRoot", r"C:\Windows")
    for folder in ("SysWOW64", "System32"):
        if os.path.isfile(os.path.join(win, folder, "d3dx9_43.dll")):
            return True
    return False


def find_exe_dirs(folder, exe_names):
    """Folders inside the game folder that hold one of the game's programs."""
    names = {e.lower() for e in exe_names}
    out = []
    if not folder or not os.path.isdir(folder):
        return out
    base = os.path.abspath(folder).rstrip("\\/").count(os.sep)
    for d, dirs, files in os.walk(folder):
        if os.path.abspath(d).count(os.sep) - base >= 3:
            dirs[:] = []
        if any(f.lower() in names for f in files):
            out.append(d)
    return out


def add_d3d8to9(exe_dir):
    """'added', 'updated', 'already', 'theirs' (another d3d8.dll: left alone), 'no-runtime' or 'missing'."""
    import shutil
    src = addon_source()
    if not src:
        return "missing"
    if not directx9_runtime_present():
        return "no-runtime"
    target = os.path.join(exe_dir, "d3d8.dll")
    mark = os.path.join(exe_dir, ADDON_MARK)
    if os.path.isfile(target) and not os.path.isfile(mark):
        return "theirs"                         # the player's own graphics fix: never replaced
    if os.path.isfile(target):
        with open(target, "rb") as a, open(src, "rb") as b:
            if a.read() == b.read():
                return "already"
        shutil.copy2(src, target)
        return "updated"
    shutil.copy2(src, target)
    with open(mark, "w", encoding="utf-8") as f:
        f.write("d3d8.dll in this folder was added by Tapsquatch (d3d8to9, BSD 2-Clause, by crosire)\n"
                "so its button list can show over this game. Tapsquatch Prompts, option 3, removes it.\n")
    return "added"


def remove_d3d8to9(folder):
    """Removes our d3d8.dll wherever we added one in this game folder. Returns how many."""
    n = 0
    if not folder or not os.path.isdir(folder):
        return n
    base = os.path.abspath(folder).rstrip("\\/").count(os.sep)
    for d, dirs, files in os.walk(folder):
        if os.path.abspath(d).count(os.sep) - base >= 3:
            dirs[:] = []
        if ADDON_MARK in files:
            for fn in ("d3d8.dll", ADDON_MARK):
                try:
                    os.remove(os.path.join(d, fn))
                except OSError:
                    pass
            n += 1
    return n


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
