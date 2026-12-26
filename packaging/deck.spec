# PyInstaller: turns deck.py into "iPad Deck.exe" with everything it needs beside it.
from PyInstaller.utils.hooks import collect_all, collect_submodules

files, libraries, modules = collect_all("winrt")
modules += ["pystray._win32"] + collect_submodules("comtypes") + collect_submodules("pycaw")
files += [("../page.html", "."), ("../awake.mp4", "."), ("../deck.json", "."),
          ("../settings.html", "."), ("../connect.html", "."), ("../icon.png", "."), ("../icon.ico", ".")]
code = Analysis(["../deck.py"], datas=files, binaries=libraries, hiddenimports=modules, excludes=["tkinter"])
exe = EXE(PYZ(code.pure), code.scripts, exclude_binaries=True, name="iPad Deck", icon="../icon.ico", console=False, upx=False)
COLLECT(exe, code.binaries, code.datas, name="iPad Deck", upx=False)
