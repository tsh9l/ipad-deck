"""Installs the real installer on a clean Windows PC, uses the deck, and removes it again."""
import json, os, pathlib, re, subprocess, sys, time, urllib.error, urllib.request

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


def get(path, how=None):
    return urllib.request.urlopen(urllib.request.Request(base + path, method=how, data=b"" if how else None), timeout=15).read()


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
check("start menu", len(list((menu / "iPad Deck").glob("*.lnk"))) == 6)
check("starts with Windows", (menu / "Startup/iPad Deck.lnk").exists())
subprocess.Popen([exe, "--quiet"])
check("deck starts", wait(True))
base = "http://127.0.0.1:8765/%s/" % (data / "deck-token.txt").read_text().strip()
check("page", b"iPad Deck" in get("") or b"<div id=\"stage\"" in get(""))
check("settings", len(json.loads(get("config"))["pages"]["Shortcuts"]) >= 6)
check("clip", get("awake.mp4")[4:8] == b"ftyp")
time.sleep(12)
state = json.loads(get("state"))
check("state", {"windows", "notes", "badges", "mix", "peace", "news"} <= set(state), str(sorted(state)))
text = log.read_text("utf-8", "replace")
check("news", json.loads(get("news"))["items"] or "Too Many Requests" in text)  # Google limits busy build machines
check("nothing missing", not re.search(r"No module|ModuleNotFound|ImportError|cannot import|DLL load|taskbar can't be read|flashes are off", text))
print(re.sub(r"(:8765/)\w+", r"\1***", text))
print("::notice::Log: " + re.sub(r"https?://\S+", "", text)[-900:].replace("\n", "%0A"))
settings = (data / "deck.json").read_text()
(data / "deck.json").write_text(settings.replace('"Mute mic"', '"My mic"'))
check("updates over itself", install() == 0 and wait(False, 10))
subprocess.Popen([exe, "--quiet"])
check("starts after the update", wait(True))
check("keeps settings", json.loads(get("config"))["pages"]["Shortcuts"][0]["label"] == "My mic")
subprocess.run([exe, "--stop"], timeout=30)
check("stops", wait(False, 10))
subprocess.Popen([exe, "--quiet"])
check("starts again", wait(True))
subprocess.run([next(app.glob("unins*.exe")), "/VERYSILENT", "/SUPPRESSMSGBOXES"], timeout=120)
time.sleep(5)
check("uninstalls", not exe.exists() and not up() and not (menu / "Startup/iPad Deck.lnk").exists())
check("leaves your settings", (data / "deck.json").exists())
