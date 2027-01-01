"""Installs the real installer on a clean Windows PC, uses the deck, and removes it again."""
import ctypes, json, os, pathlib, re, subprocess, sys, time, urllib.error, urllib.request, winreg

setup = str(next(pathlib.Path("dist").glob("iPad-Deck-Setup-*.exe")).resolve())
local, roaming = pathlib.Path(os.environ["LOCALAPPDATA"]), pathlib.Path(os.environ["APPDATA"])
app, data = local / "Programs/iPad Deck", local / "iPad Deck"
menu = roaming / "Microsoft/Windows/Start Menu/Programs"
exe, log = app / "iPad Deck.exe", data / "deck.log"


def check(what, ok, detail=""):
    print(("ok    " if ok else "FAIL  ") + what, detail)
    if not ok:
        text = log.read_text("utf-8", "replace") if log.exists() else "no log"
        text = re.sub(r"(:8765/)\w+", r"\1***", text)
        print("::error::%s %s | %s" % (what, detail, text[-1500:].replace("\n", "%0A")))
        sys.exit(1)


def get(path, data=None):
    body = None if data is None else json.dumps(data).encode()
    return urllib.request.urlopen(urllib.request.Request(base + path, data=body), timeout=15).read()


def window(what="state", **data):
    return json.loads(get("window/" + what, data))


def soon(test, seconds=40):
    end = time.time() + seconds
    while time.time() < end:
        try:
            if test():
                return True
        except (OSError, ValueError):
            pass
        time.sleep(0.5)
    return False


def at_sign_in():
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as key:
        try:
            return winreg.QueryValueEx(key, "iPad Deck")[0]
        except OSError:
            return ""


def picture(name):
    try:
        from PIL import ImageGrab
        pathlib.Path("shots").mkdir(exist_ok=True)
        ImageGrab.grab().save("shots/%s.png" % name)
    except Exception as e:
        print("no picture:", e)


def up():
    try:
        urllib.request.urlopen("http://127.0.0.1:8765/", timeout=2)
    except urllib.error.HTTPError:
        return True
    except OSError:
        return False
    return True


def wait(wanted, seconds=60):
    end = time.time() + seconds
    while up() != wanted and time.time() < end:
        time.sleep(0.5)
    return up() == wanted


def install():
    return subprocess.run([setup, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], timeout=300).returncode


check("installs", install() == 0 and exe.exists())
check("start menu", len(list((menu / "iPad Deck").glob("*.lnk"))) == 3)
check("starts with Windows", at_sign_in().endswith('iPad Deck.exe" --hidden'), at_sign_in())
subprocess.Popen([exe, "--hidden"])
check("deck starts", wait(True))
base = "http://127.0.0.1:8765/"
check("starts hidden, with a tray icon", soon(lambda: window()["tray"]) and not window()["visible"], str(window()))
subprocess.run([exe], timeout=30)
check("opening it again shows the window", soon(lambda: window()["window"] and window()["visible"]), str(window()))
check("the window shows the settings", soon(lambda: "Settings opened" in log.read_text("utf-8", "replace")))
time.sleep(4)
picture("window")
user32 = ctypes.windll.user32
user32.PostMessageW(user32.FindWindowW(None, "iPad Deck"), 0x10, 0, 0)  # the same as clicking the X
time.sleep(3)
picture("close")
check("the X asks first", up() and window()["visible"])
window("hide")
check("hides in the tray", soon(lambda: not window()["visible"]) and up())
window("show")
check("comes back", soon(lambda: window()["visible"]))
for _ in range(3):  # hiding and showing quickly must not get stuck
    window("hide")
    window("show")
time.sleep(5)
picture("back")
apps = json.loads(get("settings/apps"))["apps"]
check("finds apps", len(apps) > 5 and any("open" in a for a in apps), str([a["name"] for a in apps if "open" in a] or apps)[:300])
config = json.loads(get("settings/data"))["config"]
get("settings/save", {"look": {"accent": "mint"}, "buttons": sum(config["pages"].values(), []) + [{"label": "Mine", "open": "https://example.com"}]})
check("saves changes", json.loads(get("config"))["look"]["accent"] == "mint" and json.loads(get("config"))["pages"]["Shortcuts"][-1]["label"] == "Mine")
check("turns sign-in start off and on", not window("autostart", on=False)["autostart"] and not at_sign_in() and window("autostart", on=True)["autostart"] and at_sign_in())
approved = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
with winreg.CreateKey(winreg.HKEY_CURRENT_USER, approved) as key:  # what Task Manager's Disable does
    winreg.SetValueEx(key, "iPad Deck", 0, winreg.REG_BINARY, b"\x03" + bytes(11))
check("notices when Task Manager turned it off", not json.loads(get("settings/data"))["autostart"])
check("turning it on again wins", window("autostart", on=True)["autostart"] and json.loads(get("settings/data"))["autostart"])
before = json.loads(get("state"))["design"]
window("refresh")
check("refresh reaches the pages", json.loads(get("state"))["design"] != before)
check("the address is the same as before", json.loads(get("settings/data"))["moved"] == "")
(data / "deck-address.txt").write_text("192.0.2.9")
check("notices a new address", json.loads(get("settings/data"))["moved"] == "192.0.2.9")
get("settings/address", {})
check("until it's been seen", json.loads(get("settings/data"))["moved"] == "")
get("pet", {"mode": "cat", "fam": {"cat": {"a": 91, "g": 0, "k": 1}}})
check("keeps the pets", json.loads(get("pet"))["fam"]["cat"] == {"a": 91, "g": 0, "k": 1})
pc = json.loads(get("pc"))
print("PC readings", {k: v for k, v in pc.items()})
check("reads processor, memory and network", pc["total"] > 1 and 0 <= pc["mem"] <= 100 and soon(lambda: "down" in json.loads(get("pc"))))
check("no game yet, no beat in silence", json.loads(get("state"))["game"] is None and not json.loads(get("state"))["beat"])
import shutil
pretend = pathlib.Path(os.environ["TEMP"]) / "dota2.exe"
shutil.copy(sys.executable, pretend)
game = subprocess.Popen([str(pretend), "-c", "import ctypes; ctypes.windll.user32.MessageBoxW(None, 'x', 'Pretend game', 0)"],
                        env=dict(os.environ, PYTHONHOME=sys.base_prefix, PATH=sys.base_prefix + ";" + os.environ["PATH"]))
check("notices a game", soon(lambda: json.loads(get("state"))["game"], 20), str([w["n"] for w in json.loads(get("state"))["windows"]]))
game.kill()
check("notices it closed", soon(lambda: json.loads(get("state"))["game"] is None, 20))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import extras
try:  # only for the log: the library may be down, and that must not stop a release
    found = extras.Lyrics("test").ask("search", track_name="Greensleeves", artist_name="Traditional")
    print("lyrics library answers", type(found).__name__, len(found), sorted(found[0])[:12] if found else "")
except Exception as e:
    print("lyrics library:", e)
lan = subprocess.run(["powershell", "-c", "(Get-NetIPAddress -AddressFamily IPv4 | ? {$_.InterfaceAlias -notmatch 'Loopback'})[0].IPAddress"], capture_output=True, text=True).stdout.strip()
for path, wanted in (("state", 401), ("settings", 401), ("", 200)):
    try:
        got = urllib.request.urlopen("http://%s:8765/%s" % (lan, path), timeout=10).status
    except urllib.error.HTTPError as e:
        got = e.code
    check("another address gets %d for /%s" % (wanted, path), got == wanted, str(got))
away = "http://%s:8765/" % lan
ticket = json.loads(urllib.request.urlopen(urllib.request.Request(away + "pair", data=b""), timeout=10).read())
time.sleep(2)
picture("allow")
question = next((w for w in (user32.FindWindowW("#32770", None),) if w), 0)
check("the PC asks about a new device", question)
user32.PostMessageW(question, 0x111, 6, 0)  # Yes
time.sleep(2)
answer = urllib.request.urlopen(away + "pair?t=" + ticket["ticket"], timeout=10)
key = (answer.headers.get("Set-Cookie") or "").split(";")[0]
check("a device that was allowed gets in", urllib.request.urlopen(urllib.request.Request(away + "state", headers={"Cookie": key}), timeout=10).status == 200)
check("page", b"iPad Deck" in get("") or b"<div id=\"stage\"" in get(""))
check("settings", len(json.loads(get("config"))["pages"]["Shortcuts"]) >= 6)
check("clip", get("awake.mp4")[4:8] == b"ftyp")
time.sleep(12)
state = json.loads(get("state"))
check("state", {"windows", "notes", "badges", "mix", "peace", "news"} <= set(state), str(sorted(state)))
# The microphone button. A build machine may have no microphone, and then it has to say so.
def mic():
    config = json.loads(get("config"))
    try:
        get("press?p=Shortcuts&i=0&v=" + config["version"], {})
        time.sleep(1.5)
        return (json.loads(get("state"))["mix"] or {}).get("mic")
    except urllib.error.HTTPError as e:
        return json.loads(e.read())["error"]


was = (state["mix"] or {}).get("mic")
pressed = mic()
print("microphone: before %s, pressed %s" % (was, pressed))
print("::notice::Microphone: before %s, pressed %s" % (was, pressed))
check("microphone button", pressed == "No microphone found on the PC" if was is None else pressed is (not was) and mic() is was, str((was, pressed, state.get("mixError"))))
text = log.read_text("utf-8", "replace")
check("news", json.loads(get("news"))["items"] or "Google News wants a break" in text or "Too Many Requests" in text)  # Google limits busy build machines
check("nothing missing", not re.search(r"No module|ModuleNotFound|ImportError|cannot import|DLL load|No tray|No app window|can't be listed|can't be heard|PC readings|Games:|Window looks|Sound of|taskbar can't be read|flashes are off", text))
print(re.sub(r"(:8765/)\w+", r"\1***", text))
print("::notice::Log: " + re.sub(r"https?://\S+", "", text)[-900:].replace("\n", "%0A"))
settings = (data / "deck.json").read_text()
(data / "deck.json").write_text(settings.replace('"Mute mic"', '"My mic"'))
check("updates over itself", install() == 0 and wait(False, 10))
check("still starts with Windows", at_sign_in())
subprocess.Popen([exe, "--hidden"])
check("starts after the update", wait(True))
check("keeps settings", json.loads(get("config"))["pages"]["Shortcuts"][0]["label"] == "My mic")
window("quit")
check("closes fully", wait(False, 10))
subprocess.Popen([exe])
check("starts again", wait(True))
# Shutting the PC down: Windows asks every window, hidden ones too, and one "no" blocks it
check("window for the shutdown test", soon(lambda: window()["visible"] and user32.FindWindowW(None, "iPad Deck")))
time.sleep(4)
pid = ctypes.c_ulong()
user32.GetWindowThreadProcessId(user32.FindWindowW(None, "iPad Deck"), ctypes.byref(pid))


def tell(message, yes):
    """Sends it to all windows of the deck. Gives the names of those that said no or nothing."""
    bad, seen, handle = [], [], ctypes.c_void_p

    @ctypes.WINFUNCTYPE(ctypes.c_bool, handle, handle)
    def each(w, _):
        owner, answer, name = ctypes.c_ulong(), ctypes.c_size_t(), ctypes.create_unicode_buffer(80)
        user32.GetWindowThreadProcessId(handle(w), ctypes.byref(owner))
        if owner.value == pid.value:
            user32.GetClassNameW(handle(w), name, 80)
            seen.append(name.value)
            if not user32.SendMessageTimeoutW(handle(w), message, handle(yes), handle(0), 2, 5000, ctypes.byref(answer)) or not answer.value:
                bad.append(name.value)
        return True
    user32.EnumWindows(each, None)
    return bad, len(seen)


bad, count = tell(0x11, 0)
check("lets the PC shut down", count and not bad, "%s of %d windows" % (bad, count))
tell(0x16, 0)  # somebody else stopped the shutdown
time.sleep(1)
check("stays if the shutdown is called off", up() and window()["visible"])
user32.PostMessageW(user32.FindWindowW(None, "iPad Deck"), 0x112, 0xF060, 0)  # what the X itself sends
time.sleep(3)
check("the X still asks after that", up() and window()["visible"])
window("hide")
time.sleep(1)
bad, count = tell(0x11, 0)
check("lets the PC shut down from the tray", count and not bad, "%s of %d windows" % (bad, count))
check("says nothing is wrong with closing", "Window closing" not in log.read_text("utf-8", "replace"))
tell(0x16, 1)
check("ends with the PC", wait(False, 5))
pid.value = subprocess.Popen([exe, "--hidden"]).pid
check("starts after a shutdown", wait(True) and soon(lambda: window()["tray"]))
time.sleep(3)
bad, count = tell(0x11, 0)  # as after signing in, with only the tray icon
check("lets the PC shut down when its window was never opened", count and not bad, "%s of %d windows" % (bad, count))
tell(0x16, 1)
check("ends with the PC from the tray", wait(False, 5))
subprocess.Popen([exe])
check("starts once more", wait(True))
subprocess.run([next(app.glob("unins*.exe")), "/VERYSILENT", "/SUPPRESSMSGBOXES"], timeout=120)
time.sleep(5)
check("uninstalls", not exe.exists() and not up() and not at_sign_in())
check("leaves your settings", (data / "deck.json").exists())
