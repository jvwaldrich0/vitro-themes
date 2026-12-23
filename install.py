#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Installs the Vitro themes for the current user and turns them on, or undoes it.

install.py [app...]           every app below that is installed, or only the ones named
install.py --remove [app...]  put back what was there

Apps: orca vscode zed konsole vlc qbittorrent obsidian opencode
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
DATA = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share")
UNDO = Path(os.environ.get("XDG_STATE_HOME") or HOME / ".local/state") / "vitro-themes/undo.json"
CODES = {"code": "Code", "code-insiders": "Code - Insiders", "codium": "VSCodium"}

undo = json.loads(UNDO.read_text()) if UNDO.exists() else {}


def write(path, text):
    """Replaces the file at once, so a failure can't leave half of it. Follows links, for dotfiles."""
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as new:
        new.write(text)
    if path.exists():
        shutil.copymode(path, new.name)
    os.replace(new.name, path)


def change(app, path, find, new, after):
    """Puts new in place of what find matches, or after what after matches, and remembers it for --remove."""
    text = path.read_text()
    found = re.search(find, text, re.M)
    if found:
        start, end, old = found.start(), found.end(), found[0]
    else:
        start = end = re.search(after, text, re.M).end()
        old = ""
        if after == OPEN and not re.match(r"\s*}", text[end:]):
            new += ","
        new = "\n" + new
    if old == new:
        return
    undo.setdefault(app, []).append([str(path), new, old])
    write(UNDO, json.dumps(undo, indent=1))
    write(path, text[:start] + new + text[end:])


OPEN = r"^\s*\{"


def json_key(app, path, key, value):
    if not path.exists() or not path.read_text().strip():
        write(path, "{\n}\n")
    change(app, path, rf'"{re.escape(key)}"\s*:\s*(\{{[^{{}}]*\}}|"[^"]*"|\w+)', f'"{key}": {json.dumps(value)}', OPEN)


def ini_key(app, path, group, key, value):
    text = path.read_text() if path.exists() else ""
    if f"[{group}]" not in text.splitlines():
        write(path, f"{text}\n[{group}]\n")
    change(app, path, rf"^{re.escape(key)}=.*$", f"{key}={value}", rf"^\[{re.escape(group)}\]$")


def running(name):
    return subprocess.run(["pgrep", "-x", "-u", str(os.getuid()), name], capture_output=True).returncode == 0


def dark():
    color = subprocess.run(["kreadconfig6", "--group", "Colors:Window", "--key", "BackgroundNormal", "--default", "0,0,0"],
                           capture_output=True, text=True).stdout.strip()
    return sum(int(part) for part in color.split(",")[:3]) < 384


def orca():
    done = subprocess.run(["orca", "plugin", "install", "jvwaldrich0/vitro-themes"], capture_output=True, text=True)
    if done.returncode:
        return "not installed: open Orca and run this again\n" + (done.stderr or done.stdout).strip()
    return "installed. Choose it in Orca: Settings, Appearance"


def vscode():
    for command, folder in CODES.items():
        if not shutil.which(command):
            continue
        with tempfile.TemporaryDirectory() as temp:
            package = Path(temp) / "vitro-themes.vsix"
            subprocess.run([sys.executable, ROOT / "build.py", "--vsix", package], check=True)
            subprocess.run([command, "--install-extension", package, "--force"], check=True, capture_output=True)
        settings = CONFIG / folder / "User/settings.json"
        json_key("vscode", settings, "window.autoDetectColorScheme", True)
        json_key("vscode", settings, "workbench.preferredDarkColorTheme", "Vitro Dark")
        json_key("vscode", settings, "workbench.preferredLightColorTheme", "Vitro Light")
    return "on, dark or light as the system"


def zed():
    target = CONFIG / "zed/themes/vitro.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "zed/vitro.json", target)
    json_key("zed", CONFIG / "zed/settings.json", "theme", {"mode": "system", "light": "Vitro Light", "dark": "Vitro Dark"})
    return "on, dark or light as the system"


def konsole():
    folder = DATA / "konsole"
    folder.mkdir(parents=True, exist_ok=True)
    for scheme in (ROOT / "konsole").iterdir():
        shutil.copy(scheme, folder)
    name = subprocess.run(["kreadconfig6", "--file", "konsolerc", "--group", "Desktop Entry", "--key", "DefaultProfile"],
                          capture_output=True, text=True).stdout.strip()
    if not name or not (folder / name).is_file():
        return "installed. Choose Vitro Dark Glass or Vitro Light Glass in your profile, under Appearance"
    ini_key("konsole", folder / name, "Appearance", "ColorScheme", "VitroDarkGlass" if dark() else "VitroLightGlass")
    return "on, in new windows"


def vlc():
    if running("vlc"):
        return "skipped: close VLC, which would write over the change, and run this again"
    for key, value in {"MainToolbar1": '"43;33;44"', "InputToolbar": "",
                       "MainToolbar2": '"35;65;19-1;20-1;64;3-1;16-1;0-2;17-1;4-1;64;10-1;9-1;65;7-1"'}.items():
        ini_key("vlc", CONFIG / "vlc/vlc-qt-interface.conf", "MainWindow", key, value)
    return "on"


def qbittorrent():
    if running("qbittorrent"):
        return "skipped: close qBittorrent, which would write over the change, and run this again"
    target = DATA / "vitro-themes/qbittorrent"
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(ROOT / "qbittorrent", target)
    settings = CONFIG / "qBittorrent/qBittorrent.conf"
    ini_key("qbittorrent", settings, "Preferences", r"General\CustomUIThemePath", target / "config.json")
    ini_key("qbittorrent", settings, "Preferences", r"General\UseCustomUITheme", "true")
    return "on"


def vaults():
    listed = CONFIG / "obsidian/obsidian.json"
    paths = [Path(v["path"]) for v in json.loads(listed.read_text()).get("vaults", {}).values()] if listed.exists() else []
    return [path for path in paths if (path / ".obsidian").is_dir()]


def obsidian():
    for vault in vaults():
        shutil.copytree(ROOT / "obsidian/Vitro", vault / ".obsidian/themes/Vitro", dirs_exist_ok=True)
        json_key("obsidian", vault / ".obsidian/appearance.json", "cssTheme", "Vitro")
    return "on, once Obsidian is reopened" if vaults() else "no vault found"


def opencode():
    target = CONFIG / "opencode/themes"
    target.mkdir(parents=True, exist_ok=True)
    for file in (ROOT / "opencode").iterdir():
        shutil.copy(file, target)
    return "installed. Choose it in OpenCode: Settings, Appearance"


def remove(app):
    if app in ("vlc", "qbittorrent") and running(app):
        return "skipped: close it and run this again"
    for path, new, old in reversed(undo.pop(app, [])):
        # what you changed afterwards is left alone
        if Path(path).exists() and new in (text := Path(path).read_text()):
            write(Path(path), text.replace(new, old, 1))
    write(UNDO, json.dumps(undo, indent=1))
    if app == "orca":
        subprocess.run(["orca", "plugin", "uninstall", "jvwaldrich0.vitro-themes"], capture_output=True)
    if app == "vscode":
        for command in filter(shutil.which, CODES):
            subprocess.run([command, "--uninstall-extension", "jvwaldrich0.vitro-themes"], capture_output=True)
    ours = {"zed": [CONFIG / "zed/themes/vitro.json"], "qbittorrent": [DATA / "vitro-themes/qbittorrent"],
            "konsole": [DATA / "konsole" / f.name for f in (ROOT / "konsole").iterdir()],
            "opencode": [CONFIG / "opencode/themes" / f.name for f in (ROOT / "opencode").iterdir()],
            "obsidian": [vault / ".obsidian/themes/Vitro" for vault in vaults()] if app == "obsidian" else []}
    for path in ours.get(app, []):
        shutil.rmtree(path) if path.is_dir() else path.unlink(missing_ok=True)
    return "removed"


APPS = {"orca": (orca, ["orca"]), "vscode": (vscode, list(CODES)), "zed": (zed, ["zeditor", "zed", "zed-editor"]),
        "konsole": (konsole, ["konsole"]), "vlc": (vlc, ["vlc"]), "qbittorrent": (qbittorrent, ["qbittorrent"]),
        "obsidian": (obsidian, ["obsidian"]), "opencode": (opencode, ["opencode-desktop"])}

if __name__ == "__main__":
    names = [arg for arg in sys.argv[1:] if arg != "--remove"]
    if set(names) - set(APPS):
        sys.exit(__doc__)
    for name in names or APPS:
        install, commands = APPS[name]
        if "--remove" in sys.argv:
            print(f"{name}: {remove(name)}")
        elif any(map(shutil.which, commands)):
            print(f"{name}: {install()}")
        elif names:
            print(f"{name}: not found")
