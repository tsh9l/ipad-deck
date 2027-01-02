"""iPad Deck: turns an old iPad (iOS 9 Safari) into a control panel for Windows.
Start it with "Start Deck.bat", or install it. Edit apps and buttons in deck.json, looks in page.html.
It runs hidden. Messages go to deck.log. "Stop Deck.bat" ends it."""
import asyncio, base64, ctypes, hashlib, ipaddress, json, math, os, queue, re, secrets, shutil, socket, sqlite3, struct
import subprocess, sys, threading, time, urllib.error, urllib.request, zlib
import email.utils
import xml.etree.ElementTree as ET
from concurrent.futures import Future
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from urllib.parse import parse_qs, quote, urlsplit
import extras

# Installed, the program's own files sit apart from yours, so an update leaves your settings alone.
INSTALLED = getattr(sys, "frozen", False)
HERE = sys._MEIPASS if INSTALLED else os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.environ["LOCALAPPDATA"], "iPad Deck") if INSTALLED else HERE
CONFIG = os.path.join(DATA, "deck.json")
PAGE_FILE = os.path.join(HERE, "page.html")
TOKEN_FILE = os.path.join(DATA, "deck-token.txt")
PORT = 8765
VERSION = "2.1.3"
KEY_LOCK = Lock()


# ---------------------------------------------------------------- key presses
VK = {"ctrl": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B, "enter": 0x0D, "tab": 0x09,
      "esc": 0x1B, "space": 0x20, "backspace": 0x08, "delete": 0x2E, "insert": 0x2D,
      "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22, "left": 0x25, "up": 0x26,
      "right": 0x27, "down": 0x28, "printscreen": 0x2C,
      "mute": 0xAD, "volumedown": 0xAE, "volumeup": 0xAF, "next": 0xB0, "previous": 0xB1,
      "stop": 0xB2, "playpause": 0xB3,
      ";": 0xBA, "=": 0xBB, ",": 0xBC, "-": 0xBD, ".": 0xBE, "/": 0xBF, "`": 0xC0,
      "[": 0xDB, "\\": 0xDC, "]": 0xDD, "'": 0xDE}
VK.update({"f%d" % n: 0x6F + n for n in range(1, 25)})
VK.update({c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"})
EXTENDED = {0x5B, 0x2C, 0x2D, 0x2E, *range(0x21, 0x29), *range(0xAD, 0xB4)}


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_uint16), ("wScan", ctypes.c_uint16), ("dwFlags", ctypes.c_uint32),
                ("time", ctypes.c_uint32), ("dwExtraInfo", ctypes.c_size_t)]


class MOUSEINPUT(ctypes.Structure):  # present so INPUT has the size Windows expects
    _fields_ = [("dx", ctypes.c_int32), ("dy", ctypes.c_int32), ("mouseData", ctypes.c_uint32),
                ("dwFlags", ctypes.c_uint32), ("time", ctypes.c_uint32), ("dwExtraInfo", ctypes.c_size_t)]


class _U(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", ctypes.c_uint32), ("u", _U)]


def key_event(vk, up):
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    event = INPUT(type=1)
    event.ki = KEYBDINPUT(vk, user32.MapVirtualKeyW(vk, 0),
                          (1 if vk in EXTENDED else 0) | (2 if up else 0), 0, 0)
    if user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(INPUT)) != 1:
        raise OSError("Windows blocked the key press")


def parse_combo(combo):
    names = [n.strip().lower() for n in combo.split("+")]
    bad = [n for n in names if n not in VK]
    if bad:
        raise ValueError("unknown key: %s" % ", ".join(bad))
    return [VK[n] for n in names]


def press(combo):
    keys, down = parse_combo(combo), []
    with KEY_LOCK:
        try:
            for vk in keys:
                key_event(vk, False)
                down.append(vk)
            time.sleep(0.015)
        finally:
            for vk in reversed(down):
                key_event(vk, True)


# ------------------------------------------------- volume (Windows mixer)
NAMES = {"chrome": "Chrome", "msedge": "Edge", "firefox": "Firefox", "brave": "Brave",
         "discord": "Discord", "steam": "Steam",
         "steamwebhelper": "Steam", "vlc": "VLC", "obs64": "OBS"}


class ComWorker(threading.Thread):
    """Windows COM objects must stay on one thread, so all audio calls run here."""

    def __init__(self):
        super().__init__(daemon=True)
        self.jobs, self.error, self.ready = queue.Queue(), None, threading.Event()
        self.paths, self.cache, self.cache_time = {}, None, 0
        self.groups, self.groups_time, self.speaker, self.speaker_time = {}, 0, None, 0
        self.inputs, self.inputs_time, self.silenced, self.heard = {}, 0, set(), {}
        self.start()

    def run(self):
        try:
            sys.coinit_flags = 0
            import comtypes, comtypes.client
            from pycaw.api.audiopolicy import IAudioSessionControl2, IAudioSessionManager2
            from pycaw.pycaw import AudioSession, AudioUtilities
            self.com, self.util, self.session = comtypes, AudioUtilities, AudioSession
            self.control2, self.manager2 = IAudioSessionControl2, IAudioSessionManager2
        except Exception as e:
            self.error = "%s: %s" % (type(e).__name__, e)
        self.ready.set()
        while True:
            fn, args, future = self.jobs.get()
            try:
                if self.error:
                    raise RuntimeError("Volume control isn't installed: " + self.error)
                future.set_result(fn(*args))
            except BaseException as e:
                future.set_exception(e)

    def call(self, fn, *args):
        future = Future()
        self.jobs.put((fn, args, future))
        return future.result(timeout=6)

    def sessions(self):
        """Every app with sound on any active output, so a headset-only app shows too."""
        groups = {}
        devices = self.util.GetDeviceEnumerator().EnumAudioEndpoints(0, 1)
        for d in range(devices.GetCount()):
            try:
                manager = devices.Item(d).Activate(self.manager2._iid_, self.com.CLSCTX_ALL, None)
                found = manager.QueryInterface(self.manager2).GetSessionEnumerator()
            except Exception:
                continue
            for i in range(found.GetCount()):
                try:
                    s = self.session(found.GetSession(i).QueryInterface(self.control2))
                    if s.State == 2:  # expired
                        continue
                    if s.ProcessId == 0:
                        key, name = "system", "System"
                    else:
                        stem = os.path.splitext(s.Process.name())[0]
                        key, name = stem.lower(), NAMES.get(stem.lower(), stem[:1].upper() + stem[1:])
                        if key not in self.paths:
                            try:
                                self.paths[key] = s.Process.exe()
                            except Exception:
                                self.paths[key] = None
                    groups.setdefault(key, (name, []))[1].append(s)
                except Exception:
                    continue
        return groups

    def master(self):
        """The default output. Looked up again every 2 seconds in case it was switched."""
        if not self.speaker or time.time() - self.speaker_time > 2:
            from pycaw.api.endpointvolume import IAudioEndpointVolume as Volume
            device = self.util.GetDeviceEnumerator().GetDefaultAudioEndpoint(0, 1)
            self.speaker = device.Activate(Volume._iid_, self.com.CLSCTX_ALL, None).QueryInterface(Volume)
            self.speaker_time = time.time()
        return self.speaker

    def mics(self):
        """Every microphone that is plugged in, by its id. Apps may each use a different one."""
        if time.time() - self.inputs_time > 2:
            from pycaw.api.endpointvolume import IAudioEndpointVolume as Volume
            found, devices = {}, self.util.GetDeviceEnumerator().EnumAudioEndpoints(1, 1)
            for i in range(devices.GetCount()):
                try:
                    device = devices.Item(i)
                    found[device.GetId()] = device.Activate(Volume._iid_, self.com.CLSCTX_ALL, None).QueryInterface(Volume)
                except Exception:
                    continue
            self.inputs, self.inputs_time = found, time.time()
        return self.inputs

    def mic_off(self):
        """True if every microphone is muted, False if one is live, None if there is none."""
        try:
            mics = self.mics()
            return all(bool(m.GetMute()) for m in mics.values()) if mics else None
        except Exception:
            self.inputs_time = 0
            return None

    def mic(self):
        """Mutes all microphones, or brings back the ones it muted. Ones you muted yourself stay muted."""
        self.cache, self.inputs_time = None, 0
        mics = self.mics()
        if not mics:
            raise ValueError("No microphone found on the PC")
        if self.mic_off():
            back = [k for k in mics if k in self.silenced] or list(mics)
            for k in back:
                mics[k].SetMute(False, None)
            self.silenced = set()
        else:
            self.silenced = {k for k, m in mics.items() if not m.GetMute()}
            for k in self.silenced:
                mics[k].SetMute(True, None)
        print(time.strftime("%H:%M:%S"), "Microphone", "muted" if self.mic_off() else "live", "(%d)" % len(mics))

    def snapshot(self):
        if self.cache and time.time() - self.cache_time < 0.5:
            return self.cache
        try:
            master = self.master()
            result = {"master": {"v": round(master.GetMasterVolumeLevelScalar(), 3),
                                 "m": bool(master.GetMute())}, "apps": [], "mic": self.mic_off()}
        except Exception:
            self.speaker = None
            return {"master": None, "apps": [], "mic": self.mic_off()}
        self.groups, self.groups_time = self.sessions(), time.time()
        for key, (name, group) in self.groups.items():
            volumes = [s.SimpleAudioVolume for s in group]
            result["apps"].append({"id": key, "name": name,
                                   "v": round(max(v.GetMasterVolume() for v in volumes), 3),
                                   "m": all(bool(v.GetMute()) for v in volumes), "on": self.sounding(key, group)})
        result["apps"].sort(key=lambda a: (a["id"] == "system", a["name"].lower()))
        self.cache, self.cache_time = result, time.time()
        return result

    def sounding(self, key, group):
        """Whether an app has made any sound in the last seconds. If Windows won't say, it counts as playing."""
        try:
            from pycaw.api.endpointvolume import IAudioMeterInformation
            if any(s._ctl.QueryInterface(IAudioMeterInformation).GetPeakValue() > 0.0005 for s in group):
                self.heard[key] = time.time()
            return time.time() - self.heard.get(key, 0) < 5
        except Exception as e:
            if key not in self.heard:
                print("Sound of", key, "unknown:", type(e).__name__)
            self.heard[key] = float("inf")
            return True

    def change(self, key, level=None, mute=None):
        self.cache = None
        # Reuse the app list while a slider moves. Looking it up each time adds delay.
        if key != "master" and (key not in self.groups or time.time() - self.groups_time > 3):
            self.groups, self.groups_time = self.sessions(), time.time()
        if key != "master" and key not in self.groups:
            raise ValueError("That app is no longer playing sound")
        try:
            self.apply(key, level, mute)
        except Exception:  # the output or app changed, so look again once
            self.speaker, self.groups, self.groups_time = None, self.sessions(), time.time()
            if key != "master" and key not in self.groups:
                raise ValueError("That app is no longer playing sound")
            self.apply(key, level, mute)

    def apply(self, key, level, mute):
        if key == "master":
            master = self.master()
            if level is not None:
                master.SetMasterVolumeLevelScalar(level, None)
            if mute is not None:
                master.SetMute(mute, None)
            return
        for s in self.groups[key][1]:
            if level is not None:
                s.SimpleAudioVolume.SetMasterVolume(level, None)
            if mute is not None:
                s.SimpleAudioVolume.SetMute(mute, None)

    def shortcut_icon(self, path):
        from comtypes.persist import IPersistFile
        from comtypes.shelllink import ShellLink
        link = self.com.client.CreateObject(ShellLink)
        link.QueryInterface(IPersistFile).Load(path, 0)
        icon, index = link.GetIconLocation()
        icon = os.path.expandvars(icon or "")
        return (icon, index) if os.path.exists(icon) else (os.path.expandvars(link.GetPath(4)), 0)


# ------------------------------------------------------- icons from your own PC
def png(size, bgra):
    rows = []
    for y in range(size):
        row = bytearray(b"\0")
        for x in range(size):
            b, g, r, a = bgra[(y * size + x) * 4:(y * size + x) * 4 + 4]
            if a and a < 255:  # Windows gives premultiplied colour, PNG wants plain
                r, g, b = (min(255, c * 255 // a) for c in (r, g, b))
            row += bytes((r, g, b, a))
        rows.append(bytes(row))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b""))


def icon_png(path, index=0, size=128):
    from ctypes import wintypes as w
    user32, gdi32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    user32.PrivateExtractIconsW.argtypes = [w.LPCWSTR, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                            ctypes.POINTER(w.HICON), ctypes.POINTER(w.UINT), w.UINT, w.UINT]
    user32.DrawIconEx.argtypes = [w.HDC, ctypes.c_int, ctypes.c_int, w.HICON, ctypes.c_int,
                                  ctypes.c_int, w.UINT, w.HBRUSH, w.UINT]
    user32.DestroyIcon.argtypes = [w.HICON]
    gdi32.CreateCompatibleDC.argtypes, gdi32.CreateCompatibleDC.restype = [w.HDC], w.HDC
    gdi32.CreateDIBSection.argtypes = [w.HDC, ctypes.c_void_p, w.UINT, ctypes.POINTER(ctypes.c_void_p),
                                       w.HANDLE, w.DWORD]
    gdi32.CreateDIBSection.restype = w.HBITMAP
    gdi32.SelectObject.argtypes, gdi32.SelectObject.restype = [w.HDC, w.HANDLE], w.HANDLE
    gdi32.DeleteObject.argtypes, gdi32.DeleteDC.argtypes = [w.HANDLE], [w.HDC]
    icon, ident, bits = w.HICON(), w.UINT(), ctypes.c_void_p()
    if user32.PrivateExtractIconsW(path, index, size, size, icon, ident, 1, 0) != 1 or not icon:
        return None
    header = struct.pack("<IiiHHIIiiII", 40, size, -size, 1, 32, 0, 0, 0, 0, 0, 0)
    dc = gdi32.CreateCompatibleDC(None)
    bitmap = gdi32.CreateDIBSection(dc, header, 0, bits, None, 0)
    old = gdi32.SelectObject(dc, bitmap)
    try:
        user32.DrawIconEx(dc, 0, 0, icon, size, size, 0, None, 3)
        gdi32.GdiFlush()
        data = bytearray(ctypes.string_at(bits, size * size * 4))
    finally:
        gdi32.SelectObject(dc, old)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(dc)
        user32.DestroyIcon(icon)
    if not any(data[3::4]):  # old-style icon without transparency data
        for i in range(0, len(data), 4):
            data[i + 3] = 255 if any(data[i:i + 3]) else 0
    return png(size, bytes(data))


ICONS = {}


def get_icon(kind, key):
    """kind 'app' = a shortcut name from deck.json, 'mix' = an app in the mixer."""
    if (kind, key) not in ICONS:
        image = None
        try:
            if kind == "app":
                link = find_shortcut(key)
                path, index = AUDIO.call(AUDIO.shortcut_icon, link) if link else (None, 0)
            else:
                path, index = (WINDOWS if kind == "win" else AUDIO).paths.get(key), 0
            image = icon_png(path, index) if path else None
        except Exception as e:
            print("No icon for %s: %s" % (key, e))
        ICONS[(kind, key)] = image
    return ICONS[(kind, key)]


# ---------------------------------------------------------------- buttons
SHORTCUTS = {}


def find_shortcut(name):
    """Finds <name>.lnk in the Start menu or on the desktop, and remembers it."""
    if not os.path.exists(SHORTCUTS.get(name) or ""):
        SHORTCUTS[name] = search_shortcut(name)
    return SHORTCUTS[name]


def search_shortcut(name):
    env = os.environ.get
    roots = [os.path.join(env("APPDATA", ""), r"Microsoft\Windows\Start Menu"),
             os.path.join(env("PROGRAMDATA", ""), r"Microsoft\Windows\Start Menu"),
             os.path.join(env("USERPROFILE", ""), "Desktop"),
             os.path.join(env("OneDrive", ""), "Desktop") if env("OneDrive") else "",
             os.path.join(env("PUBLIC", ""), "Desktop")]
    for root in roots:
        if root and os.path.isdir(root):
            for folder, _, files in os.walk(root):
                for f in files:
                    if f.lower() == name.lower() + ".lnk":
                        return os.path.join(folder, f)
    return None


def file_description(path):
    """The name a program gives itself, such as "Notepad" for notepad.exe."""
    api = ctypes.WinDLL("version")
    size = api.GetFileVersionInfoSizeW(path, None)
    data = ctypes.create_string_buffer(size or 1)
    if not size or not api.GetFileVersionInfoW(path, 0, size, data):
        return ""
    value, length = ctypes.c_void_p(), ctypes.c_uint()
    if not api.VerQueryValueW(data, "\\VarFileInfo\\Translation", ctypes.byref(value), ctypes.byref(length)):
        return ""
    language, codepage = struct.unpack("<HH", ctypes.string_at(value, 4))
    if not api.VerQueryValueW(data, "\\StringFileInfo\\%04x%04x\\FileDescription" % (language, codepage),
                              ctypes.byref(value), ctypes.byref(length)) or not length.value:
        return ""
    return ctypes.wstring_at(value).strip()


class Windows(threading.Thread):
    """The programs open on the PC: the same windows Alt+Tab shows."""
    HIDE = {"textinputhost", "searchhost", "searchapp", "startmenuexperiencehost", "shellexperiencehost",
            "lockapp", "nvidia overlay", "nvidia share", "widgets", "pythonw", "ipad deck"}
    HIDE_CLASS = {"Progman", "WorkerW", "Shell_TrayWnd", "Windows.UI.Core.CoreWindow"}
    BROWSERS = {"chrome": " - Google Chrome", "msedge": " - Microsoft\u200b Edge", "brave": " - Brave"}
    LABEL = dict(NAMES, explorer="Files")

    def __init__(self):
        super().__init__(daemon=True)
        from ctypes import wintypes as w
        self.w, self.items, self.order, self.paths, self.programs = w, [], [], {}, {}
        self.alive, self.unwanted, self.checked = set(), set(), 0
        self.user = u = ctypes.WinDLL("user32")
        for name in ("GetForegroundWindow", "GetWindow"):
            getattr(u, name).restype = w.HWND
        u.GetWindow.argtypes = [w.HWND, w.UINT]
        u.GetWindowLongW.argtypes = [w.HWND, ctypes.c_int]
        u.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
        for name in ("IsWindow", "IsWindowVisible", "IsIconic", "SetForegroundWindow"):
            getattr(u, name).argtypes = [w.HWND]
        u.GetWindowTextW.argtypes = u.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
        u.ShowWindow.argtypes = u.ShowWindowAsync.argtypes = [w.HWND, ctypes.c_int]
        self.proto = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        u.EnumWindows.argtypes = [self.proto, w.LPARAM]
        self.start()

    def run(self):
        last = None
        while True:
            try:
                self.items = self.look()
                if time.time() - self.checked > 1:
                    self.checked = time.time()
                    self.unwanted = {str(n).lower() for n in (load_config().get("windows") or {}).get("hide", [])}
            except Exception as e:
                if str(e) != last:
                    last = str(e)
                    print("Open windows:", e)
            time.sleep(0.4)

    def path_of(self, pid):
        kernel, w = ctypes.WinDLL("kernel32", use_last_error=True), self.w
        kernel.OpenProcess.restype = w.HANDLE
        kernel.CloseHandle.argtypes = [w.HANDLE]
        kernel.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD)]
        handle = kernel.OpenProcess(0x1000, False, pid)  # basic information only
        if not handle:
            raise OSError("no access to program %d" % pid)
        try:
            path, size = ctypes.create_unicode_buffer(1024), w.DWORD(1024)
            if not kernel.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size)):
                raise OSError("no path for program %d" % pid)
            return path.value
        finally:
            kernel.CloseHandle(handle)

    def program(self, pid):
        if pid not in self.programs:
            path = self.path_of(pid)
            stem = os.path.splitext(os.path.basename(path))[0]
            key = stem.lower()
            self.paths[key] = path
            self.programs[pid] = (key, self.LABEL.get(key) or file_description(path) or stem)
        return self.programs[pid]

    def look(self):
        u, found = self.user, []

        def check(hwnd, _):
            if not u.IsWindowVisible(hwnd):
                return True
            style = u.GetWindowLongW(hwnd, -20)
            if style & 0x80 or (u.GetWindow(hwnd, 4) and not style & 0x40000):  # tool or child window
                return True
            text = ctypes.create_unicode_buffer(300)
            u.GetWindowTextW(hwnd, text, 300)
            title = text.value.strip()
            u.GetClassNameW(hwnd, text, 300)
            if title and text.value not in self.HIDE_CLASS:
                hidden = ctypes.c_int(0)  # Windows keeps some Store apps "open" but invisible
                try:
                    ctypes.WinDLL("dwmapi").DwmGetWindowAttribute(self.w.HWND(hwnd), 14, ctypes.byref(hidden), 4)
                except (OSError, AttributeError):
                    pass
                if not hidden.value:
                    found.append((hwnd, title))
            return True
        u.EnumWindows(self.proto(check), 0)
        front, apps = u.GetForegroundWindow(), {}
        self.programs = {p: v for p, v in self.programs.items() if p in self.alive}
        self.alive = set()
        for hwnd, title in found:
            pid = self.w.DWORD()
            u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            try:
                self.alive.add(pid.value)
                key, name = self.program(pid.value)
            except Exception:
                continue
            if key in self.HIDE:
                continue
            kind, icon = "win", key
            if key == "applicationframehost":  # Store apps share one program
                name = title.split(" - ")[-1]
            elif key in self.BROWSERS and not title.endswith((self.BROWSERS[key], "Edge")):
                name = "YouTube Music" if "YouTube Music" in title else title  # a site installed as an app
                if find_shortcut(name):
                    kind, icon = "app", name
            waiting = re.match(r"\((\d{1,3})\+?\) ", title) if key not in self.BROWSERS else None
            apps[hwnd] = {"id": str(hwnd), "name": name, "k": kind, "n": icon, "title": title,
                          "count": int(waiting[1]) if waiting else 0,  # Discord and others put it in the title
                          "on": hwnd == front and not u.IsIconic(hwnd)}
        names = [a["name"] for a in apps.values()]
        for app in apps.values():
            title = app.pop("title")
            if names.count(app["name"]) > 1:  # several windows of one program: tell them apart
                for end in (" - " + app["name"], " \u2013 " + app["name"], *self.BROWSERS.values()):
                    if title.lower().endswith(end.lower()):
                        title = title[:-len(end)]
                app["name"] = title or app["name"]
            app["name"] = app["name"][:60]
        # New windows join at the front. Switching between windows doesn't move them around.
        self.order = [h for h in apps if h not in self.order] + [h for h in self.order if h in apps]
        return [apps[h] for h in self.order[:40]]

    def switch(self, ident):
        """Like clicking it on the taskbar: brings it forward, or minimises it if it's in front."""
        if ident not in [i["id"] for i in self.items]:
            raise ValueError("That window has closed")
        hwnd, u = int(ident), self.user
        if u.IsIconic(hwnd):
            u.ShowWindowAsync(hwnd, 9)
        elif u.GetForegroundWindow() == hwnd:
            u.ShowWindowAsync(hwnd, 6)
            return
        press("alt")  # Windows only lets a program change focus right after input
        u.SetForegroundWindow(hwnd)


def focus_window(title):
    """Brings an open window to the front. True if one was found."""
    from ctypes import wintypes as w
    user32, found = ctypes.WinDLL("user32"), []
    proto = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)

    def check(hwnd, _):
        text = ctypes.create_unicode_buffer(300)
        user32.GetWindowTextW(w.HWND(hwnd), text, 300)
        if user32.IsWindowVisible(w.HWND(hwnd)) and title.lower() in text.value.lower():
            found.append(hwnd)
            return False
        return True
    user32.EnumWindows(proto(check), 0)
    if not found:
        return False
    hwnd = w.HWND(found[0])
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)
    press("alt")  # Windows only lets a program change focus right after input
    user32.SetForegroundWindow(hwnd)
    return True


def browser_path():
    import winreg
    for exe in ("chrome.exe", "msedge.exe"):
        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths" + "\\" + exe
                path = winreg.QueryValue(root, key).strip('"')
                if os.path.exists(path):
                    return path
            except OSError:
                pass
    return None


def launch_behind(button):
    """Opens an app without leaving it in front of what you are doing."""
    from ctypes import wintypes as w
    user32 = ctypes.WinDLL("user32")
    user32.GetForegroundWindow.restype = w.HWND
    user32.SetForegroundWindow.argtypes = [w.HWND]
    before, link, browser = user32.GetForegroundWindow(), find_shortcut(button["app"]), browser_path()
    if link:
        os.startfile(link)
    elif browser:
        subprocess.Popen([browser, "--app=" + button["open"]])
    else:
        os.startfile(button["open"])

    def put_back():
        end = time.time() + 10
        while before and time.time() < end:
            time.sleep(0.1)
            now = user32.GetForegroundWindow()
            if now and now != before:
                name = ctypes.create_unicode_buffer(80)
                user32.GetClassNameW(w.HWND(now), name, 80)
                if name.value.startswith("Chrome_WidgetWin"):
                    press("alt")
                    user32.SetForegroundWindow(before)
                    return
    threading.Thread(target=put_back, daemon=True).start()


def launch_app(button):
    if button.get("background"):
        return None if MUSIC.here() else launch_behind(button)
    if button.get("focus") and focus_window(button["focus"]):
        return
    link = find_shortcut(button["app"])
    if link:
        return os.startfile(link)
    if button.get("open"):
        return os.startfile(os.path.expandvars(button["open"]))
    raise ValueError("Couldn't find %s on this PC" % button["app"])


def act(button):
    if button.get("card") == "mic":
        AUDIO.call(AUDIO.mic)
    elif "app" in button:
        launch_app(button)
    elif "keys" in button:
        press(button["keys"])
    elif "open" in button:
        os.startfile(os.path.expandvars(button["open"]))
    elif "run" in button:
        subprocess.Popen([os.path.expandvars(a) for a in button["run"]])


def load_config():
    with open(CONFIG, encoding="utf-8-sig") as f:
        config = json.load(f)
    for name, buttons in config["pages"].items():
        for b in buttons:
            where = "%s, button '%s'" % (name, b.get("label", "?"))
            if b.get("label") == "Mute mic" and b.get("keys") == "ctrl+shift+f9":  # before 1.8.2 it only pressed keys
                del b["keys"]
                b["card"] = "mic"
            if "keys" in b:
                try:
                    parse_combo(b["keys"])
                except ValueError as e:
                    raise ValueError("%s: %s" % (where, e))
            if "run" in b and not isinstance(b["run"], list):
                raise ValueError(where + ": run must be a list")
    return config


class Devices:
    """Who may use the deck. This PC always may. Anything else asks once, and a person at the
    PC says yes or no; after that the device shows a secret it was given, kept here as a hash."""
    FILE = os.path.join(DATA, "deck-devices.json")

    def __init__(self):
        self.lock, self.asking, self.refused, self.known, self.saved_at = Lock(), {}, {}, {}, 0
        try:
            with open(self.FILE, encoding="utf-8") as f:
                self.known = dict(json.load(f))
        except (OSError, ValueError, TypeError):
            pass
        # Decks before 1.1 had a secret word in the address. An iPad that has it is let in.
        self.old = ""
        if os.path.exists(TOKEN_FILE):
            with open(TOKEN_FILE) as f:
                self.old = f.read().strip()

    def save(self):
        self.saved_at = time.time()
        with open(self.FILE, "w", encoding="utf-8") as f:
            json.dump(self.known, f, indent=1)

    @staticmethod
    def mark(secret):
        return hashlib.sha256(secret.encode()).hexdigest()

    @staticmethod
    def kind(agent):
        return next((n for k, n in (("iPad", "iPad"), ("iPhone", "iPhone"), ("Android", "Android device"),
                                    ("Macintosh", "Mac or iPad"), ("Windows", "Windows PC")) if k in agent), "Device")

    def add(self, name):
        secret = secrets.token_urlsafe(32)
        with self.lock:
            self.known[self.mark(secret)] = {"name": name, "added": int(time.time()), "seen": int(time.time())}
            self.save()
        return secret

    def allowed(self, secret):
        device = self.known.get(self.mark(secret)) if secret else None
        if not device:
            return False
        if time.time() - device["seen"] > 40:  # for the log: when it went quiet, and when it came back
            print(time.strftime("%H:%M:%S"), device["name"], "connected. Last here", time.strftime("%d %b %H:%M:%S", time.localtime(device["seen"])))
        device["seen"] = int(time.time())
        if time.time() - self.saved_at > 3600:
            with self.lock:
                self.save()
        return True

    def forget(self, mark):
        with self.lock:
            self.known.pop(mark, None)
            self.save()

    def ask(self, where, agent):
        """A new device wants in: puts a question on the PC's screen."""
        now = time.time()
        with self.lock:
            self.asking = {k: v for k, v in self.asking.items() if now - v["at"] < 600}
            if now - self.refused.get(where, 0) < 60:
                raise ValueError("The PC said no. Wait a minute, then try again.")
            if any(v["state"] == "waiting" for v in self.asking.values()):
                raise ValueError("The PC is already asking about a device. Answer that one first.")
            ticket, code = secrets.token_urlsafe(24), "%04d" % secrets.randbelow(10000)
            self.asking[ticket] = {"state": "waiting", "at": now, "name": self.kind(agent)}
        threading.Thread(target=self.question, args=(ticket, code, where), daemon=True).start()
        return {"ticket": ticket, "code": code}

    def question(self, ticket, code, where):
        yes = self.on_screen("Allow this device to control your PC?\n\n%s at %s\nCode on its screen: %s\n\n"
                             "Choose Yes only if you see the same code on your own device."
                             % (self.asking[ticket]["name"], where, code))
        with self.lock:
            if ticket in self.asking:
                self.asking[ticket]["state"] = "yes" if yes else "no"
            if not yes:
                self.refused[where] = time.time()

    @staticmethod
    def on_screen(text):  # yes or no, with no chosen first, on top of other windows
        return ctypes.windll.user32.MessageBoxW(None, text, "iPad Deck", 0x4 | 0x20 | 0x100 | 0x10000 | 0x40000) == 6

    def answer(self, ticket):
        """(state, secret). The secret is handed over once."""
        with self.lock:
            asked = self.asking.get(ticket)
            if not asked:
                return "gone", None
            if asked["state"] != "yes":
                return asked["state"], None
            del self.asking[ticket]
        return "yes", self.add(asked["name"])


# ------------------------------------------------------------- what's playing
class NowPlaying(threading.Thread):
    """Asks Windows what is playing: the same source as the volume pop-up."""

    def __init__(self):
        super().__init__(daemon=True)
        self.info, self.art, self.error, self.hurry, self.sharp, self.tried = None, None, None, 0, None, None
        self.loop = self.session = None
        self.start()

    def run(self):
        try:
            from winrt.runtime import MTA, init_apartment
            init_apartment(MTA)
            from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager
            self.manager = GlobalSystemMediaTransportControlsSessionManager
            asyncio.run(self.watch())
        except Exception as e:
            self.error = "%s: %s" % (type(e).__name__, e)
            print("Song info is off:", self.error)

    async def watch(self):
        self.loop = asyncio.get_running_loop()
        manager = await self.manager.request_async()
        key, covers = None, []
        while True:
            try:
                sessions = list(manager.get_sessions())
                playing = [s for s in sessions if int(s.get_playback_info().playback_status) == 4]
                session = playing[0] if playing else manager.get_current_session()
                self.session = session
                props = await session.try_get_media_properties_async() if session else None
                if not props or not props.title:
                    self.info, key = None, None
                else:
                    if key != (props.title, props.artist):
                        key, self.art = (props.title, props.artist), None
                        covers = [time.time() + t for t in (0, 0.4, 1, 2, 4)]
                    if covers and time.time() >= covers[0]:  # browsers often deliver the cover late
                        covers.pop(0)
                        self.art = await self.cover(props.thumbnail) or self.art
                    self.sharpen(key)
                    t = session.get_timeline_properties()
                    art = self.art
                    self.info = {"title": props.title, "artist": props.artist, "playing": bool(playing),
                                 "pos": t.position.total_seconds(), "dur": t.end_time.total_seconds(),
                                 "at": t.last_updated_time.timestamp(),
                                 "art": hashlib.md5(art).hexdigest() if art else ""}
            except Exception as e:
                self.info = None
                if str(e) != self.error:
                    self.error = str(e)
                    print("Song info:", e)
            await asyncio.sleep(0.05 if time.time() < self.hurry else 0.25)

    def sharpen(self, key):
        """Windows gives small covers, often 120 pixels. YouTube Music's own page knows where the large one is."""
        if self.sharp and self.sharp[0] == key:
            self.art = self.sharp[1]
            return
        found = getattr(globals().get("MUSIC"), "cover", None)  # the add-on may not be there
        if not found or found["title"] != key[0] or self.tried == (key, found["url"]):
            return
        self.tried = (key, found["url"])

        def fetch():
            try:
                import io
                from PIL import Image
                data = get_picture(found["url"], 544)[0]
                with Image.open(io.BytesIO(data)) as image:
                    if min(image.size) >= 160:
                        self.sharp = (key, data)
            except Exception as e:
                print("Large cover:", type(e).__name__, e)
        threading.Thread(target=fetch, daemon=True).start()

    async def cover(self, reference):
        if not reference:
            return None
        from winrt.windows.storage.streams import DataReader
        stream = await reference.open_read_async()
        size = min(int(stream.size), 8000000)
        if not size:
            return None
        reader = DataReader(stream.get_input_stream_at(0))
        await reader.load_async(size)
        data = bytearray(size)
        reader.read_bytes(data)
        return bytes(data)

    def seek(self, seconds):
        async def move():
            if not self.session:
                return False
            return await self.session.try_change_playback_position_async(int(seconds * 10000000))
        if not self.loop or not self.info:
            raise ValueError("Nothing is playing")
        self.hurry = time.time() + 2
        if not asyncio.run_coroutine_threadsafe(move(), self.loop).result(timeout=4):
            raise ValueError("This player doesn't allow skipping to a time")

    def state(self):
        info = self.info
        if not info:
            return None
        info = dict(info)
        at = info.pop("at")
        if info["playing"] and at > 0:
            info["pos"] += max(0, time.time() - at)
        info["pos"] = min(info["pos"], info["dur"]) if info["dur"] > 0 else 0
        return info


# ------------------------------------------------- video from the browser add-on
class Video:
    def __init__(self):
        self.cond, self.frame, self.seq = threading.Condition(), None, 0
        self.ready_at = self.watched_at = 0
        self.width = 320

    def receive(self, data):
        with self.cond:
            if data.get("ready"):
                self.ready_at = time.time()
            if data.get("image"):
                image = base64.b64decode(data["image"])
                if image[:2] == b"\xff\xd8":
                    self.frame, self.seq = image, self.seq + 1
                    self.cond.notify_all()
        return {"want": time.time() - self.watched_at < 3, "width": self.width}

    def available(self):
        return time.time() - self.ready_at < 3

    def next(self, after, width=320):
        self.width = width
        self.watched_at = time.time()
        with self.cond:
            self.cond.wait_for(lambda: self.seq > after, timeout=2)
            return self.frame if self.seq > after else None


# ---------------------------------------------- YouTube Music, through the add-on
class Music:
    """The iPad asks, the add-on in your signed-in YouTube Music page answers."""

    def __init__(self):
        self.cond, self.jobs, self.count, self.cache = threading.Condition(), {}, 0, {}
        self.session, self.seen_at, self.waiting = None, 0, 0
        self.volume, self.want, self.set_at, self.cover = None, None, 0, None

    def here(self):
        return self.waiting > 0 or time.time() - self.seen_at < 4

    def sound(self):
        """The volume slider inside YouTube Music itself: {"v": 0 to 1, "m": muted}."""
        return self.volume if self.volume and self.here() else None

    def change(self, **what):
        with self.cond:
            if not self.volume:
                raise RuntimeError("YouTube Music isn't open on your PC")
            self.volume = dict(self.volume, **what)
            self.want, self.set_at = dict(self.want or {}, **what), time.time()
            self.cond.notify_all()

    def poll(self, data):
        """The add-on waits here for the next job. A reloaded page takes over unfinished ones."""
        with self.cond:
            session = str(data.get("session"))
            if "volume" in data:
                if session == self.session and time.time() - self.set_at > 1:
                    self.volume = {"v": max(0.0, min(1.0, float(data["volume"]["v"]))), "m": bool(data["volume"]["m"])}
                return {}
            if "cover" in data:
                if session == self.session:
                    self.cover = {k: str(data["cover"].get(k) or "")[:600] for k in ("title", "url")}
                return {}
            answer = data.get("answer")
            if answer and answer.get("id") in self.jobs:
                self.jobs[answer["id"]]["result"] = answer
            self.session, self.seen_at = session, time.time()
            self.cond.notify_all()
            if data.get("last"):
                return {}
            self.waiting += 1
            try:
                end = time.time() + 15
                while self.session == session and time.time() < end:
                    if self.want:
                        want, self.want = self.want, None
                        return dict(want, do="volume")
                    for job in self.jobs.values():
                        if job["result"] is None and job["sent"] != session:
                            job["sent"] = session
                            return job["ask"]
                    self.cond.wait(end - time.time())
                return {}
            finally:
                self.waiting -= 1
                if self.session == session:
                    self.seen_at = time.time()

    def ask(self, **ask):
        with self.cond:
            self.count += 1
            job = self.jobs[self.count] = {"ask": dict(ask, id=self.count), "result": None, "sent": None}
            self.cond.notify_all()
            try:
                self.cond.wait_for(lambda: job["result"] is not None, timeout=10)
            finally:
                del self.jobs[job["ask"]["id"]]
        if job["result"] is None:
            raise RuntimeError("YouTube Music on your PC didn't answer")
        if job["result"].get("error"):
            raise RuntimeError(job["result"]["error"])
        return job["result"]

    def page(self, kind, key):
        cached = self.cache.get((kind, key))
        if cached and time.time() - cached[0] < 300:
            return cached[1]
        result = self.ask(do="page", kind=kind, key=key)
        if result.get("shelves"):
            if len(self.cache) > 60:
                self.cache.clear()
            self.cache[(kind, key)] = (time.time(), result)
        return result


# ------------------------------------------------- Peace, the equalizer program
def ini_text(path):
    with open(path, "rb") as f:
        data = f.read()
    for code in ("utf-16",) if data[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "mbcs"):
        try:
            return data.decode(code)
        except (UnicodeDecodeError, LookupError):
            pass
    return data.decode("latin-1")


def eq_curve(text):
    """The shape of a saved equalizer: how much it lifts or lowers, from 20 Hz to 20 kHz."""
    parts, now = {}, {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("["):
            now = parts.setdefault(line.strip("[]").lower(), {})
        elif "=" in line:
            key, value = line.split("=", 1)
            now[re.sub(r"\D", "", key)] = value.strip()
    bands = []
    for n, gain in parts.get("gains", {}).items():
        try:
            bands.append((float(parts["frequencies"][n]), float(gain),
                          float(parts.get("qualities", {}).get(n, 1.41)), parts.get("filters", {}).get(n)))
        except (KeyError, ValueError):
            continue
    curve = []
    for i in range(28):
        level = 0.0
        for centre, gain, q, kind in bands:
            s, a = 1j * 20 * 1000 ** (i / 27) / max(centre, 1), 10 ** (gain / 40)
            k = a ** 0.5 / 0.7
            if kind == "14":    # low shelf
                h = a * (s * s + k * s + a) / (a * s * s + k * s + 1)
            elif kind == "15":  # high shelf
                h = a * (a * s * s + k * s + 1) / (s * s + k * s + a)
            else:
                h = (s * s + s * a / q + 1) / (s * s + s / (a * q) + 1)
            level += 20 * math.log10(max(abs(h), 1e-6))
        curve.append(round(level, 1))
    return curve


class Peace(threading.Thread):
    """Lists the saved equalizer configurations and tells Peace to switch between them."""

    def __init__(self):
        super().__init__(daemon=True)
        from ctypes import wintypes as w
        self.w, self.state, self.count, self.curves = w, None, 0, {}
        self.folder = os.path.expandvars(r"%ProgramFiles%\EqualizerAPO\config")
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\EqualizerAPO", 0,
                                winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
                self.folder = winreg.QueryValueEx(key, "ConfigPath")[0]
        except (OSError, ImportError):
            pass
        self.user = u = ctypes.WinDLL("user32", use_last_error=True)
        u.FindWindowW.restype, u.FindWindowW.argtypes = w.HWND, [w.LPCWSTR, w.LPCWSTR]
        u.SendMessageTimeoutW.argtypes = [w.HWND, w.UINT, w.WPARAM, ctypes.c_void_p, w.UINT, w.UINT,
                                          ctypes.POINTER(ctypes.c_size_t)]
        self.start()

    def run(self):
        while True:
            self.look()
            time.sleep(0.5)

    def look(self):
        try:
            names = []
            for f in os.scandir(self.folder):
                name, kind = os.path.splitext(f.name)
                if kind.lower() == ".peace" and name != "Last Configuration":
                    stamp = f.stat().st_mtime_ns
                    if self.curves.get(name, (0,))[0] != stamp:
                        self.curves[name] = (stamp, eq_curve(ini_text(f.path)))
                    names.append(name)
            on = re.search(r"(?m)^Selected Configuration=(.*?)\s*$", ini_text(os.path.join(self.folder, "peace.ini")))
            names.sort(key=str.lower)
            self.state = {"list": [{"n": n, "c": self.curves[n][1]} for n in names], "on": on.group(1) if on else ""}
        except OSError:  # not installed, or a file was being written just now
            if not os.path.exists(os.path.join(self.folder, "Peace.exe")):
                self.state = None

    def send(self, message, number, data=None):
        """Peace's own remote control. None: Peace isn't running, 0: Windows blocked the message."""
        window = self.user.FindWindowW(None, "Peace window messages")
        if not window:
            return None
        answer = ctypes.c_size_t()
        done = self.user.SendMessageTimeoutW(window, message, number, data, 2, 4000, ctypes.byref(answer))
        return ctypes.c_int(answer.value & 0xFFFFFFFF).value if done else 0

    def switch(self, name):
        class Copy(ctypes.Structure):
            _fields_ = [("kind", ctypes.c_size_t), ("size", self.w.DWORD), ("text", ctypes.c_void_p)]
        text = ctypes.create_unicode_buffer(name)
        copy = Copy(0, ctypes.sizeof(text), ctypes.cast(text, ctypes.c_void_p))
        return self.send(0x4A, 0, ctypes.addressof(copy))

    def command(self, *words):
        os.startfile(os.path.join(self.folder, "Peace.exe"), "open", " ".join('"%s"' % x for x in words), self.folder)

    def choose(self, name):
        if name not in [x["n"] for x in (self.state or {"list": []})["list"]]:
            raise ValueError("That equalizer isn't saved in Peace any more")
        self.count += 1
        mine, end, asked = self.count, time.time() + 11, False
        while time.time() < end and mine == self.count:  # a newer tap takes over
            if asked:
                self.look()
                if self.state and self.state["on"] == name:
                    return
                time.sleep(0.2)
                continue
            answer = self.switch(name)
            if answer == 1:
                return self.look()
            if answer in (None, 0):  # start Peace in the tray with this one, or pass it on
                self.command(name, "start", "hide", "silent")
                asked = True
            elif answer == -2:
                raise RuntimeError("Close Peace's settings window on the PC first")
            elif answer == -6:
                raise RuntimeError("Peace couldn't find " + name)
            else:
                time.sleep(0.15)  # still busy with the last switch
        if mine == self.count:
            raise RuntimeError("Peace on your PC didn't answer")

    def show(self):
        for _ in range(25):
            answer = self.send(0x8001, 0)
            if answer in (1, 2):
                return
            if answer in (None, 0):
                break
            time.sleep(0.15)
        os.startfile(os.path.join(self.folder, "Peace.exe"), "open", "", self.folder)


# --------------------------------------------------------------- news headlines
class News(threading.Thread):
    """Headlines for the topics in deck.json, from Google News, checked every 10 minutes."""
    SECTIONS = {"world": "WORLD", "nation": "NATION", "business": "BUSINESS", "technology": "TECHNOLOGY",
                "entertainment": "ENTERTAINMENT", "sport": "SPORTS", "science": "SCIENCE", "health": "HEALTH"}
    # Stories nobody would call news: puzzle answers, codes, shopping and listicles.
    SKIP = re.compile(r"\b(wordle|answers?|quiz|horoscope|promo|coupon|codes?|deals?|"
                      r"how to watch|odds|giveaway)\b", re.I)

    def __init__(self):
        super().__init__(daemon=True)
        self.items, self.version, self.used, self.next_at = [], "", None, 0
        self.start()

    def run(self):
        while True:
            try:
                setting = load_config().get("news") or {}
                if setting != self.used or time.time() > self.next_at:
                    self.used = setting
                    self.update(setting)
            except Exception as e:
                print("News:", e)
                self.next_at = time.time() + 60
            time.sleep(3)

    def update(self, setting):
        topics, lists, failed = [] if setting.get("on") is False else setting.get("topics") or [], [], False
        for topic in topics[:12]:
            try:
                if failed == 2400:
                    raise urllib.error.HTTPError("", 429, "", None, None)
                lists.append(self.fetch(topic, setting.get("region", "US")))
            except Exception as e:  # keep that topic's last headlines
                failed = failed or 300
                if getattr(e, "code", 0) == 429:  # asked too often: leave it alone for a while
                    if failed != 2400:
                        print("Google News wants a break. Trying again in 40 minutes.")
                    failed = 2400
                else:
                    print("News, %s: %s" % (self.name(topic), e))
                lists.append([i for i in self.items if i["topic"] == self.name(topic)])
        items, seen = [], set()
        for turn in range(5):  # take turns, so one busy topic can't fill the rail
            for stories in lists:
                if turn < len(stories):
                    key = re.sub(r"\W+", "", stories[turn]["title"].lower())[:60]
                    if key not in seen:
                        seen.add(key)
                        items.append(stories[turn])
        self.items = items
        self.version = hashlib.md5(json.dumps(items).encode()).hexdigest()[:10] if items else ""
        self.next_at = time.time() + (failed or 600)

    @staticmethod
    def name(topic):
        return topic["name"] if isinstance(topic, dict) else topic

    def fetch(self, topic, region):
        name = self.name(topic)
        words = topic.get("search") if isinstance(topic, dict) else None
        section = None if words else self.SECTIONS.get(name.lower())
        path = ("headlines/section/topic/%s?" % section if section else
                "search?q=%s&" % quote((words or '"%s"' % name) + " when:2d"))
        url = "https://news.google.com/rss/%shl=en-%s&gl=%s&ceid=%s:en" % (path, region, region, region)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}),
                                    timeout=12) as answer:
            root = ET.fromstring(answer.read(3000000))
        stories = []
        for item in root.iter("item"):
            title, source = item.findtext("title", "").strip(), item.findtext("source", "").strip()
            if source and title.endswith(" - " + source):
                title = title[:-len(source) - 3].strip()
            at = email.utils.mktime_tz(email.utils.parsedate_tz(item.findtext("pubDate")))
            if title and not self.SKIP.search(title) and time.time() - at < 172800:
                stories.append({"topic": name, "title": title[:180], "source": source, "at": int(at)})
        today = [i for i in stories if time.time() - i["at"] < 86400]
        return (today or stories)[:5]


class Weather(threading.Thread):
    """Temperature for the place in deck.json, from Open-Meteo, every 10 minutes."""

    def __init__(self):
        super().__init__(daemon=True)
        self.now = None
        self.start()

    def run(self):
        used, next_at, good_at = None, 0, 0
        while True:
            try:
                place = load_config().get("weather")
                if place != used or time.time() > next_at:
                    used, next_at = place, time.time() + 600
                    if place:
                        self.now, good_at = self.fetch(place), time.time()
                    else:
                        self.now = None
            except Exception as e:
                print("Weather:", e)
                next_at = time.time() + 60
                if time.time() - good_at > 7200:  # an old temperature is worse than none
                    self.now = None
            time.sleep(3)

    def fetch(self, place):
        url = ("https://api.open-meteo.com/v1/forecast?latitude=%.4f&longitude=%.4f&timezone=auto&forecast_days=1"
               "&current=temperature_2m,weather_code,is_day&daily=temperature_2m_max,temperature_2m_min,sunrise,sunset"
               % (float(place["latitude"]), float(place["longitude"])))
        with urllib.request.urlopen(url, timeout=12) as answer:
            data = json.loads(answer.read(100000))
        code, now, day = data["current"]["weather_code"], data["current"], data["daily"]
        sky = ("clear" if code <= 1 else "partly" if code == 2 else "cloud" if code == 3 else "fog" if code < 50
               else "storm" if code >= 95 else "rain")
        rise, sets = (int(day[k][0][11:13]) * 60 + int(day[k][0][14:16]) for k in ("sunrise", "sunset"))
        if sets - rise < 120:  # near the poles there may be no sunrise at all
            rise, sets = 360, 1110
        lat = float(place["latitude"])  # the page only learns which half of the world, for seasons and the moon
        return {"south": lat < 0, "cold": abs(lat) > 42, "rise": rise, "set": sets, "t": round(now["temperature_2m"]), "sky": sky, "day": bool(now["is_day"]),
                "hi": round(day["temperature_2m_max"][0]), "lo": round(day["temperature_2m_min"][0])}


WALLS = {}


def calm(image, most):
    """Keeps a cover's colours but not their shout: 'most' is how far a colour may be from grey."""
    from PIL import ImageChops, ImageEnhance
    r, g, b = image.split()
    spread = ImageChops.subtract(ImageChops.lighter(ImageChops.lighter(r, g), b), ImageChops.darker(ImageChops.darker(r, g), b))
    counts, seen, strong = spread.histogram(), 0, 0
    for strong, n in enumerate(counts):  # what the strongest tenth starts at
        seen += n
        if seen > 0.9 * image.width * image.height:
            break
    return ImageEnhance.Color(image).enhance(min(1, most / max(1, strong)))


def flow(art, n, light):
    """One of two soft, stirred discs of the cover's colours, the second upside down. The iPad only has to turn them."""
    key = "%s %d %d" % (hashlib.md5(art).hexdigest(), n, light)
    if key not in WALLS:
        import io
        from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageStat
        image = Image.open(io.BytesIO(art)).convert("RGB")
        side = min(image.size)
        left, top = (image.width - side) // 2, (image.height - side) // 2
        image = image.crop((left, top, left + side, top + side)).resize((64, 64), Image.Resampling.BOX)
        r, g, b = image.split()  # dark yellow looks like mud, so it leans to amber
        yellow = ImageChops.subtract(ImageChops.darker(r, g), b)
        image = Image.merge("RGB", (r, ImageChops.subtract(g, yellow.point(lambda v: int(v * 0.34))), b))
        if n:
            image = image.transpose(Image.Transpose.ROTATE_180)
        size = 256
        image = image.filter(ImageFilter.GaussianBlur(3)).resize((size, size), Image.Resampling.BICUBIC)
        stirred = image.copy()
        for ring in range(12):  # each ring is turned a little further than the one around it
            r = size // 2 * (12 - ring) // 12
            mask = Image.new("L", (size, size), 0)
            ImageDraw.Draw(mask).ellipse((size // 2 - r, size // 2 - r, size // 2 + r, size // 2 + r), fill=255)
            stirred.paste(image.rotate((ring + 1) * (17 if n else -15), Image.Resampling.BICUBIC), (0, 0), mask.filter(ImageFilter.GaussianBlur(7)))
        image = stirred.filter(ImageFilter.GaussianBlur(9))
        if light:
            image = calm(Image.blend(image, Image.new("RGB", image.size, "#ffffff"), 0.5), 74)
        else:
            mean = ImageStat.Stat(image.convert("L")).mean[0]
            image = calm(ImageEnhance.Brightness(image).enhance(min(1.5, 68 / max(1, mean))), 72)
        fade = Image.new("L", (size, size), 0)
        ImageDraw.Draw(fade).ellipse((46, 46, size - 46, size - 46), fill=225)
        image.putalpha(fade.filter(ImageFilter.GaussianBlur(20)))
        out = io.BytesIO()
        image.save(out, "PNG")
        if len(WALLS) > 14:
            WALLS.clear()
        WALLS[key] = out.getvalue()
    return WALLS[key]


def wallpaper(art):
    """The cover as a soft, dark wallpaper. Blurred here, since that's too much work for an old iPad."""
    key = hashlib.md5(art).hexdigest()
    if key not in WALLS:
        import io
        from PIL import Image, ImageEnhance, ImageFilter, ImageStat
        image = Image.open(io.BytesIO(art)).convert("RGB")
        side = min(image.size)  # the middle, without the bars beside a square cover
        left, top = (image.width - side) // 2, (image.height - side) // 2
        image = image.crop((left, top, left + side, top + side)).resize((24, 24), Image.Resampling.BOX)
        image = image.filter(ImageFilter.GaussianBlur(2.2)).resize((384, 384), Image.Resampling.BICUBIC)
        image = image.filter(ImageFilter.GaussianBlur(14))
        light = ImageStat.Stat(image.convert("L"))
        bright = max(light.mean[0], light.extrema[0][1] * 0.6)
        image = ImageEnhance.Brightness(image).enhance(min(1, 52 / max(1, bright)))
        image = calm(image, 52)
        out = io.BytesIO()
        image.save(out, "JPEG", quality=90)
        if len(WALLS) > 14:
            WALLS.clear()
        WALLS[key] = out.getvalue()
    return WALLS[key]


PICTURES = {}


def get_picture(url, size=160):
    """Fetches cover art for the iPad as JPEG. Only from Google's picture servers."""
    if not re.match(r"https://(lh3\.googleusercontent\.com|yt3\.(ggpht|googleusercontent)\.com|"
                    r"i\.ytimg\.com|www\.gstatic\.com)/", url):
        raise ValueError("not a cover picture")
    name, url = (url, size), url
    if name not in PICTURES:
        small = re.sub(r"=[wsh]\d+[^/]*$", "=w%d-h%d-l85-rj" % (size, size), url)
        with urllib.request.urlopen(urllib.request.Request(small, headers={"Accept": "image/jpeg,image/png"}),
                                    timeout=8) as answer:
            data, kind = answer.read(2000000), answer.headers.get_content_type()
        if len(PICTURES) > 500:
            PICTURES.clear()
        PICTURES[name] = (data, kind if kind.startswith("image/") else "image/jpeg")
    return PICTURES[name]


# ------------------------------------------------------------- notifications
class Flashes(threading.Thread):
    """Hears when a program flashes its taskbar button, as chat programs do for a new message."""

    def __init__(self, tell):
        super().__init__(daemon=True)
        self.tell = tell
        self.start()

    def run(self):
        try:
            self.listen()
        except Exception as e:
            print("Taskbar flashes are off:", type(e).__name__, e)

    def listen(self):
        from ctypes import wintypes as w
        u, k = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("kernel32", use_last_error=True)
        result = ctypes.c_ssize_t
        proc = ctypes.WINFUNCTYPE(result, w.HWND, w.UINT, w.WPARAM, w.LPARAM)

        class WindowClass(ctypes.Structure):
            _fields_ = [("style", w.UINT), ("proc", proc), ("extra", ctypes.c_int), ("more", ctypes.c_int),
                        ("instance", w.HINSTANCE), ("icon", w.HANDLE), ("cursor", w.HANDLE), ("brush", w.HANDLE),
                        ("menu", w.LPCWSTR), ("name", w.LPCWSTR)]
        u.DefWindowProcW.restype, u.DefWindowProcW.argtypes = result, [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        u.CreateWindowExW.restype = w.HWND
        u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD] + [ctypes.c_int] * 4 + [
            w.HWND, w.HANDLE, w.HINSTANCE, w.LPVOID]
        u.RegisterShellHookWindow.argtypes = [w.HWND]
        u.GetMessageW.argtypes = [ctypes.POINTER(w.MSG), w.HWND, w.UINT, w.UINT]
        u.DispatchMessageW.argtypes = [ctypes.POINTER(w.MSG)]
        k.GetModuleHandleW.restype, k.GetModuleHandleW.argtypes = w.HMODULE, [w.LPCWSTR]
        hook = u.RegisterWindowMessageW("SHELLHOOK")

        def hear(hwnd, message, what, which):
            if message == hook and what == 0x8006:
                try:
                    self.tell(str(which & 0xFFFFFFFFFFFFFFFF))
                except Exception as e:
                    print("Taskbar flash:", type(e).__name__)
                return 0
            return u.DefWindowProcW(hwnd, message, what, which)
        self.keep = proc(hear)  # Windows calls this for as long as the deck runs
        home = k.GetModuleHandleW(None)
        kind = WindowClass(proc=self.keep, instance=home, name="iPadDeckNotices")
        if not u.RegisterClassW(ctypes.byref(kind)):
            raise ctypes.WinError(ctypes.get_last_error())
        window = u.CreateWindowExW(0, "iPadDeckNotices", "iPad Deck notices", 0, 0, 0, 0, 0, None, None, home, None)
        if not window:
            raise ctypes.WinError(ctypes.get_last_error())
        if not u.RegisterShellHookWindow(window):
            print("Windows won't report taskbar flashes")
        message = w.MSG()
        while u.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            u.DispatchMessageW(ctypes.byref(message))


class Taskbar(threading.Thread):
    """Reads what the taskbar says about each button. Programs such as Discord put their unread
    number there, and Windows offers it as text for screen readers."""
    WAITING = re.compile(r"(\d+)\+?\s*(?:new|unread|mention|message|notification|badge)", re.I)

    def __init__(self):
        super().__init__(daemon=True)
        self.counts, self.said, self.ready = {}, {}, False
        self.start()

    @classmethod
    def number(cls, name, hint="", status=""):
        """How many are waiting: the number, 1 for "new notification" without one, or 0."""
        # In "Name - 2 running windows, 3 unread" only the end counts; the name may hold numbers too.
        name = re.sub(r"^.*?(running windows?|$)", "", name, flags=re.I)
        # The hint is the program's own note about its badge, such as "3 unread messages".
        found = re.search(r"(?<![\d.])(\d{1,4})(?![\d.:%]|\s*%)", hint or "") or cls.WAITING.search("%s %s" % (name, status or ""))
        if found:
            return min(int(found[1]), 999)
        text = " ".join((name, hint or "", status or ""))
        return 1 if re.search(r"\b(unread|new (?:message|notification|mention)s?|needs? attention|request\w* attention)\b", text, re.I) else 0

    def run(self):
        try:
            import comtypes.client
            comtypes.CoInitialize()
            from comtypes.typeinfo import LoadTypeLibEx
            ui = comtypes.client.GetModule(LoadTypeLibEx(os.path.expandvars(r"%SystemRoot%\System32\UIAutomationCore.dll")))
            reader = comtypes.client.CreateObject("{ff48dba4-60ef-4201-aa87-54103eef594e}", interface=ui.IUIAutomation)
            find = ctypes.WinDLL("user32").FindWindowW
            find.restype = ctypes.c_void_p
            button = reader.CreatePropertyCondition(30003, 50000)  # control type: button
            wanted = reader.CreateCacheRequest()
            for what in (30005, 30011, 30013, 30026):  # name, id, help text, item status
                wanted.AddProperty(what)
        except Exception as e:
            return print("The taskbar can't be read:", type(e).__name__, str(e)[:150])
        failed = 0
        while True:
            try:
                bar = reader.ElementFromHandle(find("Shell_TrayWnd", None))
                all_ = bar.FindAllBuildCache(4, button, wanted)
                self.take([[all_.GetElement(i).GetCachedPropertyValue(p) or "" for p in (30011, 30005, 30013, 30026)]
                           for i in range(all_.Length)])
                failed = 0
            except Exception as e:  # Explorer restarts now and then
                failed += 1
                if failed == 20:
                    print("The taskbar isn't answering:", type(e).__name__, str(e)[:150])
            time.sleep(1.5 if failed < 20 else 15)

    def take(self, buttons):
        counts = {}
        for ident, name, hint, status in buttons:
            if not re.match(r"appid:", str(ident), re.I):
                continue  # the clock, the Start button and so on
            ident = re.sub(r"^appid:\s*", "", ident, flags=re.I)
            if "discord" in (ident + name).lower():
                line = " | ".join(t for t in (name, hint, status) if t)
                if self.said.get(ident) != line:  # to see how Discord words it on this PC
                    self.said[ident] = line
                    print("Taskbar, Discord:", line[:120])
            waiting = self.number(name, hint, status)
            if waiting:
                counts[ident] = (re.split(r" - | \u2013 ", name)[0], waiting)
        if any(re.match(r"appid:", str(b[0]), re.I) for b in buttons):  # nothing at all means Explorer is restarting
            self.counts, self.ready = counts, True


class Notices(threading.Thread):
    """Reads the notifications Windows keeps for its notification centre. It only looks: clearing
    on the iPad doesn't touch the ones on the PC. The log gets program names, never the text."""
    FILE = r"%LOCALAPPDATA%\Microsoft\Windows\Notifications\wpndatabase.db"
    MEMORY = os.path.join(DATA, "deck-seen.json")  # when each program was last looked at
    VAGUE = {"files", "file", "explorer", "settings", "windows", "microsoft", "program", "desktop", "store"}

    def __init__(self, path=None):
        super().__init__(daemon=True)
        self.path = path or os.path.expandvars(self.FILE)
        self.state, self.items, self.badges = None, [], {}
        self.db, self.said, self.names = None, None, {}
        self.seen, self.cleared, self.saved_at, self.kept, self.known = {}, 0, 0, {}, None
        self.flashes, self.lock, self.taskbar = {}, Lock(), None
        self.looked, self.told, self.last = {}, {}, {}  # programs' own numbers: already looked at, announced, last there
        try:
            with open(self.MEMORY, encoding="utf-8") as f:
                memory = json.load(f)
            self.seen, self.cleared = dict(memory["seen"]), float(memory["cleared"])
            self.looked = {k: int(v) for k, v in memory.get("looked", {}).items()}
        except (OSError, ValueError, KeyError, TypeError):
            pass
        self.start()
        if os.name == "nt":
            Flashes(self.flash)
            self.taskbar = Taskbar()

    def save(self, now=False):
        if now or time.time() - self.saved_at > 60:
            self.saved_at = time.time()
            with open(self.MEMORY, "w", encoding="utf-8") as f:
                json.dump({"seen": self.seen, "cleared": self.cleared, "looked": self.looked}, f)

    def flash(self, hwnd):
        window = next((w for w in WINDOWS.items if w["id"] == hwnd), None)
        if window and not window["on"] and window["n"] not in self.flashes:
            self.flashes[window["n"]] = time.time()
            print("Flashed:", window["n"])

    def raised(self, ident, name):
        """The number on a taskbar button went up."""
        window = self.window(ident, name)
        if window and not window["on"]:
            self.flashes.setdefault(window["n"], time.time())

    def numbers(self):
        """The numbers programs show themselves, on the taskbar or in a window title."""
        found = {"title:" + w["n"]: (w["name"], w["count"]) for w in WINDOWS.items if w["count"]}
        if self.taskbar:
            found.update(self.taskbar.counts)
        return found

    def follow(self):
        """Discord says "Unread messages" for as long as any channel has some. So a number only
        counts until its program is looked at, and again when it goes up or comes back."""
        now, found, before = time.time(), self.numbers(), dict(self.looked)
        for ident, (name, n) in found.items():
            self.last[ident] = now
            window = next((w for w in WINDOWS.items if ident == "title:" + w["n"]), None) or self.window(ident, name)
            if window and window["on"]:
                self.looked[ident] = n
            elif self.looked.get(ident, 0) > n:
                self.looked[ident] = n
            if ident.startswith("title:"):
                continue
            if n > max(self.looked.get(ident, 0), self.told.get(ident, 0)):
                self.raised(ident, name)
            self.told[ident] = n
        if self.taskbar and not self.taskbar.ready:
            return
        for ident in (set(self.looked) | set(self.told)) - set(found):
            if now - self.last.setdefault(ident, now) < 6:  # programs blank it for a moment while changing it
                continue
            self.looked.pop(ident, None)
            if self.told.pop(ident, 0):  # everything was read, perhaps on a phone
                for i in self.items:
                    if self.matches(i["sender"], i["app"], re.split(r"[.!_]", ident)[-1]) or i["sender"] == ident:
                        self.seen[i["sender"]] = now
        if self.looked != before:
            self.save(now=True)

    def rows(self):
        """What Windows holds now, plus any that vanished by themselves: Discord removes its own
        after a few seconds. One that goes later than that was dismissed on the PC."""
        now, rows = time.time(), {(r[0], r[1]): r for r in self.read()}
        for key, row in rows.items():
            self.kept[key] = (row, now)
        for key, (row, last) in list(self.kept.items()):
            at = row[1] / 1e7 - 11644473600
            if key not in rows and (last - at > 25 or now - at > 43200):
                del self.kept[key]
        fresh = [r for k, (r, _) in self.kept.items() if self.known is not None and k not in self.known]
        for row in fresh:
            print("Notification from", self.name_of(row[3]))
        self.known = set(self.kept)
        return sorted((r for r, _ in self.kept.values()), key=lambda r: -r[1])[:60]

    def run(self):
        while True:
            try:
                self.look()
                pause = 0.8
            except Exception as e:
                pause, self.db = 5, None
                if type(e) is not self.said:
                    self.said, self.state = type(e), None
                    print("Notifications are off:", type(e).__name__, str(e)[:200])
            time.sleep(pause)

    def read(self):
        if not self.db:
            if not os.path.exists(self.path):
                raise FileNotFoundError("Windows has no notification store at the usual place")
            uri = "file:" + quote(self.path.replace("\\", "/"), safe="/:") + "?mode=ro"
            self.db = sqlite3.connect(uri, uri=True, timeout=2, check_same_thread=False)
        return self.db.execute(
            "SELECT n.Id, n.ArrivalTime, n.Payload, h.PrimaryId FROM Notification n "
            "JOIN NotificationHandler h ON n.HandlerId = h.RecordId "
            "WHERE n.Type = 'toast' ORDER BY n.ArrivalTime DESC LIMIT 60").fetchall()

    @staticmethod
    def words(payload):
        """The lines of text a notification shows."""
        if isinstance(payload, bytes):
            payload = payload.decode("utf-16" if payload[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "replace")
        try:
            root = ET.fromstring(re.sub(r"^\s*<\?xml.*?\?>", "", (payload or "").strip("\0 \r\n\t\ufeff")))
        except ET.ParseError:
            return []
        lines = [" ".join("".join(t.itertext()).split()) for t in root.iterfind(".//binding//text")
                 if t.get("placement") != "attribution"]
        return [t for t in lines if t and not t.startswith("{")]

    @staticmethod
    def plain(text):
        return re.sub(r"[\W_]+", "", text).lower()

    def matches(self, ident, name, *labels):
        """Does a window or shortcut belong to the program that sent the notification?"""
        whole, name = self.plain(ident), self.plain(name)
        for label in map(self.plain, labels):
            if label and (label == name or label == whole or (len(label) > 4 and label not in self.VAGUE and label in whole)):
                return True
        return False

    def window(self, ident, name):
        return next((w for w in WINDOWS.items if self.matches(ident, name, w["n"], w["name"])), None)

    def name_of(self, ident):
        kept = self.names.get(ident)
        if kept and time.time() < kept[1]:
            return kept[0]
        name = ""
        try:
            import winreg
            for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                try:
                    with winreg.OpenKey(root, "SOFTWARE\\Classes\\AppUserModelId\\" + ident) as key:
                        name = str(winreg.QueryValueEx(key, "DisplayName")[0])
                        break
                except OSError:
                    pass
        except ImportError:
            pass
        if not name or name.startswith(("ms-resource", "@")):
            window = self.window(ident, "")
            if window:
                name = window["n"] if window["k"] == "app" else Windows.LABEL.get(window["n"], window["name"])
            elif ident.lower().startswith(("windows.", "microsoft.windows.")):
                name = "Windows"
            else:  # "5319275A.WhatsAppDesktop_cv1g!App" or "C:\\Tools\\thing.exe"
                part = re.split(r"[\\/]", ident)[-1].split("!")[0].split("_")[0]
                part = re.sub(r"\.exe$", "", part, flags=re.I).split(".")[-1]
                name = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", part) or "Notification"
                name = {"Whats App Desktop": "WhatsApp", "MSTeams": "Teams", "Outlook For Windows": "Outlook"}.get(name, re.sub(r" (Desktop|App)$", "", name))
        self.names[ident] = (name[:40], time.time() + 600)
        return name[:40]

    def look(self):
        setting = load_config().get("notifications") or {}
        hide = [self.plain(h) for h in setting.get("hide", [])]
        items = []
        self.follow()
        for ident, arrival, payload, sender in self.rows():
            at = arrival / 1e7 - 11644473600
            if at <= self.cleared:
                continue
            lines, name = self.words(payload), self.name_of(sender)
            if not lines or self.plain(name) in hide:
                continue
            window = self.window(sender, name)
            if window and window["on"]:  # that program is in front, so it's being read
                self.seen[sender] = time.time()
            kind, icon = (window["k"], window["n"]) if window else ("app", name)
            if setting.get("preview", True):
                title, text = lines[0], " ".join(lines[1:])
            else:
                title, text = "New notification", ""
            items.append({"id": "%s-%d" % (ident, arrival), "app": name, "title": title[:120], "text": text[:300],
                          "at": int(at), "k": kind, "n": icon, "sender": sender,
                          "new": at > self.seen.get(sender, 0)})
        # A flash stands in for programs that tell Windows nothing else.
        for key, at in list(self.flashes.items()):
            window = next((w for w in WINDOWS.items if w["n"] == key), None)
            told = any(i["new"] and i["at"] > at - 15 and window and
                       self.matches(i["sender"], i["app"], window["n"], window["name"]) for i in items)
            if not window or window["on"] or told or at <= self.cleared or at <= self.seen.get("flash:" + key, 0):
                del self.flashes[key]
            elif time.time() - at > 1.5 and self.plain(window["name"]) not in hide:
                items.append({"id": "f-%d-%s" % (at * 1000, key), "app": window["name"], "title": "New activity",
                              "text": "", "at": int(at), "k": window["k"], "n": key, "sender": "flash:" + key, "new": True})
        items.sort(key=lambda i: -i["at"])
        with self.lock:
            self.items = items[:40]
        self.save()
        if setting.get("on") is False:
            self.items, self.state, self.badges = [], None, {}
            return
        self.badges = {b["app"].lower(): self.badge(b["app"]) for page in load_config()["pages"].values()
                       for b in page if "app" in b}
        shown = [(i["id"], i["new"], i["k"], i["n"], i["app"]) for i in self.items]
        self.state = {"v": hashlib.md5(repr(shown).encode()).hexdigest()[:10],
                      "n": sum(i["new"] for i in self.items)}

    def badge(self, *labels):
        """The number on an icon: unread notifications, or the program's own count if that is higher."""
        own = [n for ident, (name, n) in self.numbers().items() if n > self.looked.get(ident, 0)
               and (self.matches(ident, name, *labels) or ident[6:] in map(str.lower, labels))]
        return max([sum(i["new"] for i in self.items if self.matches(i["sender"], i["app"], *labels))] + own)

    def list(self):
        with self.lock:
            return [{k: v for k, v in i.items() if k != "sender"} for i in self.items]

    def clear(self):
        self.cleared = time.time()
        self.looked.update({ident: n for ident, (_, n) in self.numbers().items()})
        with self.lock:
            self.items = []
        self.save(now=True)

    def open(self, ident):
        item = next((i for i in self.items if i["id"] == ident), None)
        if not item:
            raise ValueError("That notification is gone")
        self.seen[item["sender"]] = time.time()
        for ident, (name, n) in self.numbers().items():
            if self.matches(item["sender"], item["app"], name):
                self.looked[ident] = n
        self.save(now=True)
        for i in self.items:
            i["new"] = i["new"] and i["sender"] != item["sender"]
        window = self.window(item["sender"], item["app"])
        if window:
            if not window["on"]:
                WINDOWS.switch(window["id"])
        elif find_shortcut(item["app"]):
            os.startfile(find_shortcut(item["app"]))


# ------------------------------------------------------------- settings window
APPS = {"at": 0, "list": []}
KEEP = {"label": str, "icon": str, "keys": str, "open": str, "app": str, "card": str, "background": bool,
        "run": list, "focus": str}


def installed_apps():
    """Everything in the Start menu. Those without a shortcut file, such as Calculator, open by their id."""
    if time.time() - APPS["at"] > 120:
        names, env = {}, os.environ.get
        for root in (env("APPDATA", ""), env("PROGRAMDATA", "")):
            for _, _, files in os.walk(os.path.join(root, r"Microsoft\Windows\Start Menu")):
                for f in files:
                    if f.lower().endswith(".lnk"):
                        names.setdefault(f[:-4].lower(), {"name": f[:-4]})
        try:
            import comtypes.client
            comtypes.CoInitialize()
            try:
                items = comtypes.client.CreateObject("Shell.Application", dynamic=True).NameSpace("shell:AppsFolder").Items()
                for i in range(items.Count):
                    item = items.Item(i)
                    if "!" in item.Path:  # a Store app
                        names.setdefault(item.Name.lower(), {"name": item.Name, "open": "shell:AppsFolder\\" + item.Path})
                item = items = None
            finally:
                comtypes.CoUninitialize()
        except Exception as e:
            print("Store apps can't be listed:", type(e).__name__, e)
        dull = re.compile(r"uninstall|\breadme\b|release notes|documentation|\bmanuals?\b|\bhelp\b|website|home page", re.I)
        APPS["list"] = sorted((a for a in names.values() if not dull.search(a["name"])), key=lambda a: a["name"].lower())
        APPS["at"] = time.time()
    return APPS["list"]


def clean_buttons(buttons):
    """Checks what the settings window sends before it becomes the deck's buttons."""
    if not isinstance(buttons, list) or len(buttons) > 12:
        raise ValueError("The deck holds up to 12 shortcuts")
    clean = []
    for b in buttons:
        kept = {k: b[k] for k in KEEP if isinstance(b.get(k), KEEP[k]) and b[k]}
        kept["label"] = " ".join(kept.get("label", "").split())[:24]
        if not kept["label"]:
            raise ValueError("Every shortcut needs a name")
        if kept.get("card") not in ("focus", "mic") and not any(k in kept for k in ("keys", "open", "app", "run")):
            raise ValueError("%s has nothing to do yet" % kept["label"])
        if "keys" in kept:
            parse_combo(kept["keys"])
        clean.append(kept)
    return clean


def change_settings(what, data):
    if what == "forget":
        DEVICES.forget(str(data.get("id")))
        return {"ok": True}
    if what == "address":  # the new address has been seen
        with open(os.path.join(DATA, "deck-address.txt"), "w", encoding="utf-8") as f:
            f.write(lan_ip())
        return {"ok": True}
    if what != "save":
        raise ValueError("Unknown setting")
    config = load_config()
    for part in ("look", "news", "weather", "notifications", "windows", "app", "game"):
        if part in data:
            if not isinstance(data[part], (dict, type(None))):
                raise ValueError("Those settings don't look right")
            if data[part] is None:
                config.pop(part, None)
            else:
                config[part] = data[part]
    if config.get("weather"):
        float(config["weather"]["latitude"]), float(config["weather"]["longitude"])
    if "buttons" in data:
        config["pages"] = {next(iter(config["pages"]), "Shortcuts"): clean_buttons(data["buttons"])}
    # Written beside the old file first, so a crash can't leave half of one.
    with open(CONFIG + ".new", "w", encoding="utf-8") as f:
        f.write(json.dumps(config, indent=2, ensure_ascii=False))
    os.replace(CONFIG + ".new", CONFIG)
    return {"ok": True}


# ------------------------------------------------------- the app window and tray icon
RUN_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"


def starts_with_windows(change=None):
    """Whether the deck starts at sign-in. Pass True or False to change it."""
    def switched_off(forget=False):
        """Task Manager and Windows Settings keep their own off switch, which would win over ours."""
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY.replace("Run", "Explorer\\StartupApproved\\Run"), 0,
                                winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
                if forget:
                    winreg.DeleteValue(key, "iPad Deck")
                    return False
                return bool(winreg.QueryValueEx(key, "iPad Deck")[0][0] & 1)
        except (OSError, IndexError, TypeError):
            return False
    import winreg
    program = '"%s"' % sys.executable + ("" if INSTALLED else ' "%s"' % os.path.abspath(__file__)) + " --hidden"
    if change is not None:  # version 1.0 used the Startup folder instead
        for name in ("iPad Deck.lnk", "iPad Deck.bat"):
            try:
                os.remove(os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\\" + name))
            except OSError:
                pass
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if change:
            winreg.SetValueEx(key, "iPad Deck", 0, winreg.REG_SZ, program)
            switched_off(forget=True)
        elif change is not None:
            try:
                winreg.DeleteValue(key, "iPad Deck")
            except OSError:
                pass
        try:
            return bool(winreg.QueryValueEx(key, "iPad Deck")[0]) and not switched_off()
        except OSError:
            return False


class Window:
    """The app on this PC: a window with the settings page in it, and an icon near the clock.
    The window is only made when somebody opens it. Its page stops the preview while hidden."""

    def __init__(self):
        self.wanted, self.view, self.tray, self.visible, self.leaving = threading.Event(), None, None, False, False
        self.handle, self.ending = 0, False
        self.url = "http://127.0.0.1:%d/settings" % PORT

    def start_tray(self):
        try:
            import pystray
            from PIL import Image
            item = pystray.MenuItem
            self.tray = pystray.Icon("iPad Deck", Image.open(os.path.join(HERE, "icon.png")), "iPad Deck", pystray.Menu(
                item("Open iPad Deck", lambda: self.show(), default=True),
                item(lambda _: "On the iPad: " + address().replace("http://", ""), None, enabled=False),
                pystray.Menu.SEPARATOR,
                item("Close iPad Deck", lambda: self.quit())))
            # pystray answers 0 to messages it does not know, and to "may the PC shut down?" that is a no
            self.tray._message_handlers.update({0x11: lambda w, l: 1, 0x16: lambda w, l: os._exit(0) if w else 0})
            def show():
                for _ in range(120):  # at sign-in the deck can be ready before the taskbar is
                    if ctypes.windll.user32.FindWindowW("Shell_TrayWnd", None):
                        break
                    time.sleep(0.5)
                self.tray.run()
            threading.Thread(target=show, daemon=True).start()
        except Exception as e:
            print("No tray icon:", type(e).__name__, e)

    def loop(self):
        """Runs on the main thread, where Windows wants its windows."""
        self.wanted.wait()
        try:
            import webview
            area = ctypes.wintypes.RECT()  # the screen without the taskbar
            ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(area), 0)
            scale = ctypes.windll.user32.GetDpiForSystem() / 96
            width, height = (int(n / scale) for n in (area.right - area.left, area.bottom - area.top))
            self.view = webview.create_window("iPad Deck", self.url, width=min(1260, width), height=min(860, height),
                                              min_size=(min(1000, width), min(620, height)),
                                              background_color="#14161B", text_select=False)
            self.view.events.closing += self.closing
            self.view.events.shown += self.dress
            self.visible = True
            webview.start(gui="edgechromium", icon=os.path.join(HERE, "icon.ico"))
        except Exception as e:
            print("No app window, using the browser:", type(e).__name__, e)
            self.view = None
            self.browser()
            while True:
                self.wanted.clear()
                self.wanted.wait()
                self.browser()
        self.quit()

    def browser(self):
        path = browser_path()
        if path:
            subprocess.Popen([path, "--app=" + self.url, "--window-size=1260,860"])
        else:
            os.startfile(self.url)

    def show(self):
        if not self.view:
            self.wanted.set()
            return
        self.visible = True
        self.view.show()
        user32, window = ctypes.windll.user32, ctypes.c_void_p(self.handle)
        if user32.IsIconic(window):
            user32.ShowWindow(window, 9)
        for place in (-1, -2):  # in front once, then like any other window
            user32.SetWindowPos(window, ctypes.c_void_p(place), 0, 0, 0, 0, 0x4000 | 0x3)
        user32.SetForegroundWindow(window)

    def dress(self):
        """Once the window exists: remembers it for Windows calls, and makes its title bar dark."""
        try:
            self.handle = self.view.native.Handle.ToInt64()
            on = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(self.handle), 20, ctypes.byref(on), 4)
        except Exception as e:
            print("Window looks:", type(e).__name__, e)
        try:
            self.view.native.FormClosing += self.ask_to_end
            self.view.native.FormClosed += self.ended
        except Exception as e:
            print("Window closing:", type(e).__name__, e)

    # Windows closes every window when the PC shuts down, restarts or signs out. That is not the X: nothing may stop it.
    def ask_to_end(self, _, event):
        """Runs right after closing(), which cannot tell the two apart, and has the last word."""
        self.ending = str(event.CloseReason) == "WindowsShutDown"
        if self.ending:
            event.Cancel = False

    def ended(self, *_):
        if self.ending:
            os._exit(0)

    def hide(self):
        if self.view:
            self.visible = False
            self.view.hide()

    def closing(self):
        """The X was clicked. Returning False keeps the window."""
        if self.leaving or ctypes.windll.user32.GetSystemMetrics(0x2000):  # the PC is shutting down
            return True
        self.ending = False
        threading.Timer(0.15, self.clicked).start()
        return False

    def clicked(self):
        if not self.ending:  # see ask_to_end
            choice = (load_config().get("app") or {}).get("close", "ask")
            {"tray": self.hide, "quit": self.quit}.get(choice, self.ask)()

    def ask(self):
        try:
            if self.view.evaluate_js("window.askClose ? (askClose(), 1) : 0"):
                return
        except Exception as e:
            print("Close question:", type(e).__name__)
        answer = ctypes.windll.user32.MessageBoxW(
            None, "Keep iPad Deck running in the tray?\n\nYes: the iPad keeps working.\nNo: close it fully.",
            "iPad Deck", 0x3 | 0x20 | 0x10000)
        if answer in (6, 7):
            (self.hide if answer == 6 else self.quit)()

    def quit(self):
        self.leaving = True
        try:
            if self.tray:
                self.tray.stop()
                time.sleep(0.2)
        finally:
            os._exit(0)

    def act(self, what, data):
        if what == "show":
            self.show()
        elif what == "hide" or what == "quit":
            if data.get("remember"):
                change_settings("save", {"app": dict(load_config().get("app") or {}, close="tray" if what == "hide" else "quit")})
            if what == "hide":
                self.hide()
            else:
                threading.Timer(0.15, self.quit).start()
        elif what == "autostart":
            return {"ok": True, "autostart": starts_with_windows(bool(data.get("on")))}
        elif what == "refresh":  # every page showing the deck loads itself again
            Handler.refreshed += 1
        elif what != "state":
            raise ValueError("Unknown action")
        return {"ok": True, "visible": self.visible, "window": bool(self.view), "tray": bool(self.tray)}


# ---------------------------------------------------------------- web server
def read_state():
    state = {"version": str(os.stat(CONFIG).st_mtime_ns), "design": "%d-%d" % (os.stat(PAGE_FILE).st_mtime_ns, Handler.refreshed),
             "now": NOW.state(), "video": VIDEO.available(), "awake": True, "music": MUSIC.here(), "news": NEWS.version, "weather": WEATHER.now, "windows": [dict(w, b=NOTICES.badge(w["name"], w["n"])) for w in WINDOWS.items
                         if w["name"].lower() not in WINDOWS.unwanted],
             "notes": NOTICES.state, "badges": NOTICES.badges,
             "peace": PEACE.state, "ytm": MUSIC.sound(), "game": GAMES.now}
    try:
        state["mix"] = AUDIO.call(AUDIO.snapshot)
    except Exception as e:
        state["mix"], state["mixError"] = None, str(e)
    # The tag changes when anything worth redrawing does. The iPad counts seconds by itself.
    beat = BEAT.state()
    still = dict(state, now={k: v for k, v in (NOW.info or {}).items()}, beat=beat and beat["v"])
    state["beat"], state["clock"] = beat, time.time()
    state["tag"] = hashlib.md5(json.dumps(still, sort_keys=True).encode()).hexdigest()[:12]
    return state


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 65
    disable_nagle_algorithm = True
    seen, refreshed = {}, 0

    def reply(self, code, body, kind="application/json; charset=utf-8", cache="no-store", secret=None, to=None):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        if secret:
            self.send_header("Set-Cookie", "deck=%s; Path=/; Max-Age=315360000; HttpOnly; SameSite=Lax" % secret)
        if to:
            self.send_header("Location", to)
        self._headers_buffer.append(b"\r\n")  # headers and body in one packet
        self.wfile.write(b"".join(self._headers_buffer) + data)
        self._headers_buffer = []

    def here(self):
        return ipaddress.ip_address(self.client_address[0]).is_loopback

    def route(self):
        """The path without its first slash, or None if this caller isn't allowed."""
        url = urlsplit(self.path)
        path, q = url.path.strip("/"), {k: v[0] for k, v in parse_qs(url.query).items()}
        self.old = False
        # Only answer to this PC's own names, and to pages it served itself. That keeps a website
        # open on some device from reaching the deck behind your back.
        host = self.headers.get("Host", "")
        name = (urlsplit("//" + host).hostname or "").lower()
        try:
            ipaddress.ip_address(name)
        except ValueError:
            mine = socket.gethostname().lower()
            if name not in ("localhost", mine, mine + ".local"):
                return None, {}
        origin = self.headers.get("Origin")
        if self.command == "POST" and origin and urlsplit(origin).netloc != host:
            return None, {}
        first, _, rest = path.partition("/")
        if DEVICES.old and secrets.compare_digest(first.encode(), DEVICES.old.encode()):
            self.old = True
            return rest, q
        cookie = re.search(r"(?:^|;\s*)deck=([\w-]+)", self.headers.get("Cookie") or "")
        if self.here() or path in ("pair", "awake.mp4") or DEVICES.allowed(cookie and cookie[1]):
            return path, q
        return ("connect" if not path and self.command == "GET" else None), {}

    def clip(self):
        """The silent clip that keeps the iPad awake. Safari asks for it in pieces."""
        with open(os.path.join(HERE, "awake.mp4"), "rb") as f:
            data = f.read()
        part = re.match(r"bytes=(\d+)-(\d*)$", self.headers.get("Range") or "")
        first = min(int(part[1]), len(data) - 1) if part else 0
        last = min(int(part[2]), len(data) - 1) if part and part[2] else len(data) - 1
        self.send_response(206 if part else 200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(last - first + 1))
        if part:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (first, last, len(data)))
        self.end_headers()
        self.wfile.write(data[first:last + 1])

    def settings(self, path, q):
        """The settings window. It works on this PC only."""
        if not self.here():
            return self.reply(403, {"error": "Settings open on the PC only"})
        if path == "":
            with open(os.path.join(HERE, "settings.html"), "rb") as f:
                return self.reply(200, f.read(), "text/html; charset=utf-8")
        if path == "data":
            if not Handler.seen.get("settings"):
                Handler.seen["settings"] = True
                print("Settings opened")
            return self.reply(200, {
                "config": load_config(), "address": address(), "moved": moved(), "version": VERSION, "autostart": starts_with_windows(), "keys": sorted(VK), "equalizer": bool(PEACE.state),
                "devices": [dict(d, id=k) for k, d in sorted(DEVICES.known.items(), key=lambda x: -x[1]["seen"])],
                "windows": sorted({w["name"] for w in WINDOWS.items}, key=str.lower),
                "senders": sorted({i["app"] for i in NOTICES.items}, key=str.lower)})
        if path == "icon.png":
            with open(os.path.join(HERE, "icon.png"), "rb") as f:
                return self.reply(200, f.read(), "image/png", "max-age=86400")
        if path == "apps":
            return self.reply(200, {"apps": installed_apps()})
        if path == "places":
            with urllib.request.urlopen("https://geocoding-api.open-meteo.com/v1/search?count=6&language=en&name="
                                        + quote(q.get("q", "")[:80]), timeout=10) as answer:
                found = json.loads(answer.read(200000)).get("results") or []
            return self.reply(200, {"places": [
                {"place": f["name"], "latitude": f["latitude"], "longitude": f["longitude"],
                 "where": ", ".join(x for x in (f.get("admin1"), f.get("country")) if x)} for f in found]})
        self.reply(404, {"error": "not found"})

    def do_GET(self):
        path, q = self.route()
        try:
            if path is None:
                self.reply(401, {"error": "This device isn't connected to the PC"})
            elif path == "connect":
                with open(os.path.join(HERE, "connect.html"), "rb") as f:
                    self.reply(200, f.read(), "text/html; charset=utf-8")
            elif path == "" and self.old:  # an address with the old secret word: move it to the plain one
                self.reply(302, b"", secret=DEVICES.add(DEVICES.kind(self.headers.get("User-Agent", ""))), to="/")
            elif path == "pair":
                state, secret = DEVICES.answer(q.get("t", ""))
                self.reply(200, {"state": state}, secret=secret)
            elif path == "settings" or path.startswith("settings/"):
                self.settings(path[9:], q)
            elif path == "":
                with open(PAGE_FILE, "rb") as f:
                    self.reply(200, f.read(), "text/html; charset=utf-8")
            elif path == "pet":
                try:
                    with open(PET_FILE, encoding="utf-8") as f:
                        self.reply(200, json.load(f))
                except (OSError, ValueError):
                    self.reply(200, {})
            elif path == "config":
                pages = {n: [{k: b[k] for k in ("label", "icon", "app", "background", "card") if k in b} for b in bs]
                         for n, bs in load_config()["pages"].items()}
                self.reply(200, {"pages": pages, "look": load_config().get("look") or {}, "version": str(os.stat(CONFIG).st_mtime_ns)})
            elif path == "state":
                # Hold the request until something changes, so the iPad hears at once.
                end = time.time() + 6
                state = read_state()
                while q.get("since") == state["tag"] and time.time() < end:
                    time.sleep(0.05)
                    state = read_state()
                self.reply(200, state)
            elif path == "awake.mp4":
                self.clip()
            elif path == "awake":  # an empty answer: the iPad stays on the page it has
                self.reply(204, b"")
            elif path == "pc":
                self.reply(200, STATS.get())
            elif path == "lyrics":
                song = NOW.info or {}
                wanted = song and (load_config().get("look") or {}).get("lyrics") is not False
                self.reply(200, {"lines": LYRICS.get(song["title"], song.get("artist"), song.get("dur") or 0) if wanted else []})
            elif path == "news":
                self.reply(200, {"version": NEWS.version, "items": NEWS.items, "now": int(time.time())})
            elif path == "notes":
                self.reply(200, {"items": NOTICES.list(), "now": int(time.time())})
            elif path == "music":
                self.reply(200, MUSIC.page(q["k"], q.get("q", "")))
            elif path == "pic":
                data, kind = get_picture(q["u"])
                self.reply(200, data, kind, "max-age=86400")
            elif path == "art" and NOW.art and "flow" in q:
                self.reply(200, flow(NOW.art, q.get("n") == "1", "light" in q), "image/png")
            elif path == "art" and NOW.art and "wall" in q:
                self.reply(200, wallpaper(NOW.art), "image/jpeg")
            elif path == "art" and NOW.art:
                self.reply(200, NOW.art, "image/png" if NOW.art[:4] == b"\x89PNG" else "image/jpeg")
            elif path == "frame":
                who = self.client_address[0]
                frame = VIDEO.next(self.seen.get(who, 0), 640 if q.get("w") == "640" else 320)
                self.seen[who] = VIDEO.seq
                self.reply(200, frame, "image/jpeg") if frame else self.reply(404, {"error": "no video"})
            elif path == "icon" and (image := get_icon(q.get("k"), q.get("n"))):
                self.reply(200, image, "image/png", "max-age=86400")
            else:
                self.reply(404, {"error": "not found"})
        except (ConnectionError, TimeoutError):
            self.close_connection = True
        except Exception as e:
            self.reply(500, {"error": str(e)})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > 3000000:
            self.close_connection = True
            return self.reply(413, {"error": "too big"})
        body = self.rfile.read(length)
        try:
            # The browser add-on. Only this PC, and only an extension: websites can't fake Origin.
            if self.path in ("/local/video", "/local/music"):
                if (self.client_address[0] != "127.0.0.1"
                        or not self.headers.get("Origin", "").startswith("chrome-extension://")):
                    return self.reply(403, {"error": "not allowed"})
                return self.reply(200, (VIDEO.receive if self.path == "/local/video" else MUSIC.poll)(json.loads(body)))
            path, q = self.route()
            if path is None:
                return self.reply(401, {"error": "This device isn't connected to the PC"})
            if path == "pair":
                return self.reply(200, DEVICES.ask(self.client_address[0], self.headers.get("User-Agent", "")))
            if path.startswith("settings/") and self.here():
                return self.reply(200, change_settings(path[9:], json.loads(body or b"{}")))
            if path.startswith("window/") and self.here():
                return self.reply(200, WINDOW.act(path[7:], json.loads(body or b"{}")))
            if path == "quit" and self.here():
                self.reply(200, {"ok": True})
                threading.Timer(0.2, WINDOW.quit).start()
                return
            if path == "pet":  # how old the pets are and who is out, so every device agrees
                pet = json.loads(body or b"{}")
                family = {str(k)[:12]: {n: max(0, min(10 ** 6, int(v.get(n) or 0))) for n in "agk"}
                          for k, v in list(dict(pet["fam"]).items())[:12]}
                with open(PET_FILE + "~", "w", encoding="utf-8") as f:
                    json.dump({"mode": str(pet.get("mode", ""))[:12], "fam": family}, f)
                os.replace(PET_FILE + "~", PET_FILE)
                return self.reply(200, {"ok": True})
            if path == "press":
                if q["v"] != str(os.stat(CONFIG).st_mtime_ns):
                    return self.reply(409, {"error": "Buttons changed, tap again"})
                index = int(q["i"])
                if index < 0:
                    raise IndexError("bad button")
                act(load_config()["pages"][q["p"]][index])
            elif path == "media" and q.get("k") in ("previous", "playpause", "next"):
                NOW.hurry = time.time() + 2
                press(q["k"])
            elif path == "play":
                if not all(re.fullmatch(r"[\w-]{0,100}", q.get(k, "")) for k in "vl"):
                    raise ValueError("bad song")
                NOW.hurry = time.time() + 6
                MUSIC.ask(do="play", video=q.get("v", ""), list=q.get("l", ""))
            elif path == "window":
                WINDOWS.switch(q["id"])
            elif path == "seek":
                NOW.seek(max(0.0, float(q["t"])))
            elif path == "volume" and q["id"] == "ytmusic":
                MUSIC.change(v=max(0.0, min(1.0, float(q["v"]))), **({"m": False} if float(q["v"]) else {}))
            elif path == "mute" and q["id"] == "ytmusic":
                MUSIC.change(m=q["on"] == "1")
            elif path == "notes":
                NOTICES.open(q["open"]) if q.get("open") else NOTICES.clear()
            elif path == "peace":
                PEACE.choose(q["n"]) if q.get("n") else PEACE.show()
            elif path == "awake":  # how the iPad is being kept awake, for the log
                print(time.strftime("%H:%M:%S"), "iPad screen:", re.sub(r"[^\w .:;,()/-]", "", q.get("s", ""))[:200])
            elif path == "volume":
                AUDIO.call(AUDIO.change, q["id"], max(0.0, min(1.0, float(q["v"]))), None)
            elif path == "mute":
                AUDIO.call(AUDIO.change, q["id"], None, q["on"] == "1")
            else:
                return self.reply(404, {"error": "not found"})
            self.reply(200, {"ok": True})
        except (ConnectionError, TimeoutError):
            self.close_connection = True
        except Exception as e:
            print("Button failed:", e)
            self.reply(500, {"error": str(e)})

    def log_message(self, *args):
        pass


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 80))  # sends nothing, just picks the active adapter
        return s.getsockname()[0]
    except OSError:
        return "YOUR-PC-IP"
    finally:
        s.close()


def running():
    with socket.socket() as c:
        c.settimeout(1)
        return c.connect_ex(("127.0.0.1", PORT)) == 0


def stop_running():
    """Ends a deck that is already running. True once the port is free."""
    if not running():
        return True
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            opener.open("http://127.0.0.1:%d/quit" % PORT, b"", timeout=5).read()
        except urllib.error.HTTPError:  # a deck older than 1.1
            with open(TOKEN_FILE) as f:
                opener.open("http://127.0.0.1:%d/%s/quit" % (PORT, f.read().strip()), b"", timeout=5).read()
    except OSError:
        pass
    for _ in range(20):
        if not running():
            return True
        time.sleep(0.2)
    return False


def fail(message):
    """There is no window to print in, so problems get a pop-up."""
    print(message)
    ctypes.windll.user32.MessageBoxW(None, message, "iPad Deck", 0x10)
    os._exit(1)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False  # on Windows, reuse would let two decks run at once

    def handle_error(self, request, client):
        if not isinstance(sys.exc_info()[1], ConnectionError):  # a page that closed early is nothing to report
            super().handle_error(request, client)


PET_FILE = os.path.join(DATA, "deck-pet.json")


def moved(lasting=os.path.join(DATA, "deck-address.txt")):
    """The address from last time, if the PC has a new one: the router may give one after a restart."""
    try:
        with open(lasting, encoding="utf-8") as f:
            before = f.read().strip()
    except OSError:
        before = ""
    now = lan_ip()
    if now[:1].isdigit() and not before:
        with open(lasting, "w", encoding="utf-8") as f:
            f.write(now)
    return before if before and now[:1].isdigit() and before != now else ""


def address():
    return "http://%s:%d" % (lan_ip(), PORT)


def show_running(what="show"):
    """If the deck is already running, asks it to open its window. False if it can't."""
    try:
        ctypes.windll.user32.AllowSetForegroundWindow(-1)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        opener.open("http://127.0.0.1:%d/window/%s" % (PORT, what), b"{}", timeout=8).read()
        return True
    except OSError:  # not running, or a deck older than 1.1
        return False


def main():
    global DEVICES, WINDOW, AUDIO, NOW, VIDEO, MUSIC, NEWS, WEATHER, WINDOWS, PEACE, NOTICES, STATS, BEAT, LYRICS, GAMES
    os.makedirs(DATA, exist_ok=True)
    if not os.path.exists(CONFIG):
        shutil.copy(os.path.join(HERE, "deck.json"), CONFIG)
    quiet, hidden = "--quiet" in sys.argv, "--hidden" in sys.argv
    if not {"--stop", "--restart"} & set(sys.argv) and running() and show_running("state" if hidden else "show"):
        return
    stopped = stop_running()
    if "--stop" in sys.argv and (stopped or quiet):
        return
    if not stopped:
        fail("Another copy of the deck is still running.\n\nStop that one first, then start this one again.")
    sys.stdout = sys.stderr = open(os.path.join(DATA, "deck.log"), "w", encoding="utf-8", buffering=1)
    DEVICES, WINDOW = Devices(), Window()
    try:
        config = load_config()
    except Exception as e:
        fail("Problem in deck.json:\n\n%s: %s" % (type(e).__name__, e))
    AUDIO, NOW, VIDEO, MUSIC, NEWS, WEATHER, WINDOWS = ComWorker(), NowPlaying(), Video(), Music(), News(), Weather(), Windows()
    PEACE, NOTICES = Peace(), Notices()
    STATS, LYRICS = extras.Stats(), extras.Lyrics(VERSION)
    BEAT = extras.Beat(lambda: bool((NOW.info or {}).get("playing")))
    GAMES = extras.Games(lambda: WINDOWS.items, load_config)
    AUDIO.ready.wait(20)
    if AUDIO.error:
        print("Volume control is off:", AUDIO.error)
    server = Server(("0.0.0.0", PORT), Handler)
    for buttons in config["pages"].values():
        for b in buttons:
            if "app" in b:
                find_shortcut(b["app"])
    print("Deck running. On the iPad, open Safari at:\n\n   %s\n" % address())
    threading.Thread(target=server.serve_forever, daemon=True).start()
    WINDOW.start_tray()
    if not hidden:
        WINDOW.show()
    WINDOW.loop()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        fail("The deck could not start:\n\n%s: %s" % (type(e).__name__, e))
