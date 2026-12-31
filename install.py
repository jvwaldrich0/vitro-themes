#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Installs the Vitro themes for the current user and turns them on, or undoes it.

install.py [app...]           every app below that is installed, or only the ones named
install.py --remove [app...]  put back what was there
install.py --follow           change the accent whenever waldrich-look does; --unfollow stops

With waldrich-look in use, the plain Vitro themes take its accent instead of blue.
Apps: orca vscode zed konsole warp vlc qbittorrent obsidian opencode pdfcraft wordcraft deckcraft gridcraft

The last four are Craft apps. They read no themes as they come, so naming one builds a modified one from source, which takes a while.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
import build as palette

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
DATA = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share")
UNDO = Path(os.environ.get("XDG_STATE_HOME") or HOME / ".local/state") / "vitro-themes/undo.json"
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or HOME / ".cache")
CODES = {"code": "Code", "code-insiders": "Code - Insiders", "codium": "VSCodium"}
# The source of each Craft app and what its releases are built with, by commit: a tag can move.
CRAFT = {"pdfcraft": {"pdfcraft": "1955e5635f37405e001a086eb00f06762d3296a7",  # v0.23.2
                      "craft-i18n": "866aff71dd63d8369eb100b9c432b5af1400c22a",
                      "craft-fonts": "b076417b5880bd4154bd22f00695b1d28c6bea83"},
         "wordcraft": {"wordcraft": "e059dd7ec2d5477a367195d7789ad085a39a8368",  # v0.22.0
                       "craft-i18n": "02f5956811881daad9ea25c87501671b1e140a97",
                       "craft-fonts": "b076417b5880bd4154bd22f00695b1d28c6bea83"},
         "deckcraft": {"deckcraft": "99f845c691382f9d6e38d224cd19b617ac49096d",  # v0.20.0
                       "craft-fonts": "37827adc41fd165f9a9234ac40f94dbad353aa69"},
         "gridcraft": {"gridcraft": "fc9fd456b70041e7beced6d295085b83349c3ea3",  # v0.20.0
                       "craft-fonts": "b076417b5880bd4154bd22f00695b1d28c6bea83"}}
WHERE = {"pdfcraft": "Preferences, Appearance", "wordcraft": "View, Interface Theme",
         "deckcraft": "View, Interface Theme", "gridcraft": "View, Display theme"}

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


def ini_key(app, path, group, key, value, equals="="):
    text = path.read_text() if path.exists() else ""
    if f"[{group}]" not in text.splitlines():
        write(path, f"{text}\n[{group}]\n")
    change(app, path, rf"^{re.escape(key)}{equals}.*$", f"{key}{equals}{value}", rf"^\[{re.escape(group)}\]$")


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


def warp():
    folder = DATA / "warp-terminal/themes"
    folder.mkdir(parents=True, exist_ok=True)
    for file in (ROOT / "warp").iterdir():
        shutil.copy(file, folder)
    settings = CONFIG / "warp-terminal/settings.toml"
    pair = ", ".join(f'{mode} = {{ custom = {{ name = "Vitro {mode.title()}", path = "vitro-{mode}.yaml" }} }}' for mode in ("dark", "light"))
    ini_key("warp", settings, "appearance.themes", "selected_system_themes", f"{{ {pair} }}", " = ")
    ini_key("warp", settings, "appearance.themes", "system_theme", "true", " = ")
    return "on, dark or light as the system. The other colors are in Settings, Appearance, Themes"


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


def craft_paths(app):
    return [DATA / "vitro-themes" / app, DATA / f"applications/ai.storyteller.{app}.desktop", HOME / ".local/bin" / app]


def download(url, sha256, path):
    # creativecommons.org refuses the name that Python gives itself
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "vitro-themes"}), timeout=60) as answer:
        body = answer.read()
    if hashlib.sha256(body).hexdigest() != sha256:
        sys.exit(f"{url} isn't the file it should be")
    path.write_bytes(body)


def build(app, source, target):
    """Builds in a box that sees the system and the source, and has no network, home or session."""
    rust = subprocess.run(["rustc", "--print", "sysroot"], check=True, capture_output=True, text=True).stdout.strip()
    env = os.environ | {"CARGO_HOME": str(source / "cargo")}
    subprocess.run([f"{rust}/bin/cargo", "fetch", "--locked"], cwd=source / app, env=env, check=True)
    settings = {"PATH": f"{rust}/bin:/usr/bin:/bin", "HOME": "/tmp", "CARGO_HOME": source / "cargo", "CARGO_TARGET_DIR": source / "target",
                # five at once needed over 8 GB of memory
                "CARGO_BUILD_JOBS": os.environ.get("CARGO_BUILD_JOBS", "2"), "PDFCRAFT_BUILD_LABEL": "vitro", "WORDCRAFT_BUILD_SHA": "vitro",
                "DECKCRAFT_BUILD_SHA": "vitro", "CARGO_PROFILE_RELEASE_STRIP": "symbols",
                "CRAFT_I18N_DIR": source / "craft-i18n", "CRAFT_I18N_REQUIRED": 1,
                "CRAFT_FONTS_DIR": source / "craft-fonts", "CRAFT_FONTS_REQUIRED": 1}
    box = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv", "--ro-bind", "/usr", "/usr"]
    for folder in ("/bin", "/sbin", "/lib", "/lib64", "/etc/alternatives", "/etc/ld.so.cache"):
        box += ["--ro-bind-try", folder, folder]
    box += ["--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", "--ro-bind", rust, rust, "--bind", source, source, "--chdir", source / app]
    for key, value in settings.items():
        box += ["--setenv", key, str(value)]
    subprocess.run([*box, "cargo", "build", "--release", "--locked", "--offline", "-p", app], check=True)
    (target / "bin").mkdir(parents=True)
    shutil.copy(source / "target/release" / app, target / "bin")


def craft(app):
    """The app built from its source with our patch, which makes it read the themes, and the themes."""
    home, entry, command = craft_paths(app)
    patch = ROOT / f"craft/{app}.patch"
    recipe = json.dumps(CRAFT[app]) + patch.read_text()
    if not home.exists() and (other := [path for path in (entry, command) if path.exists() or path.is_symlink()]):
        return f"skipped: {other[0]} is from another install"
    if not (home / "recipe").exists() or (home / "recipe").read_text() != recipe:
        if missing := [tool for tool in ("git", "rustc", "cc", "bwrap") if not shutil.which(tool)]:
            return f"skipped: it is built from source, and this needs {', '.join(missing)}"
        CACHE.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=CACHE, prefix="vitro-themes-") as temp:
            source, target = Path(temp), Path(temp) / "installed"
            for name, commit in CRAFT[app].items():
                git = ["git", "-C", source / name]
                subprocess.run(["git", "init", "-q", source / name], check=True)
                subprocess.run([*git, "fetch", "-q", "--depth", "1", f"https://github.com/storytold/{name}", commit], check=True)
                subprocess.run([*git, "-c", "advice.detachedHead=false", "checkout", "-q", commit], check=True)
            subprocess.run(["git", "-C", source / app, "apply", patch], check=True)
            doc, models = target / "share/doc" / app, target / "share" / app / "models"
            credits = source / app / "ATTRIBUTION.toml"
            for model in tomllib.loads(credits.read_text())["fetched"] if credits.exists() else []:
                if model["kind"] == "model":
                    models.mkdir(parents=True, exist_ok=True)
                    download(model["url"], model["sha256"], models / model["file"])
                    download(model["licence_url"], model["licence_sha256"], models / f"{model['file']}.LICENCE.txt")
            build(app, source, target)
            fonts = shutil.ignore_patterns("*.ttf", "*.otf")
            # GridCraft has neither: its fonts are all in craft-fonts
            if licenses := [folder for name in ("licenses", "assets/fonts") if (folder := source / app / name).exists()]:
                shutil.copytree(licenses[0], doc / "licenses", ignore=fonts)
            shutil.copytree(source / "craft-fonts/fonts", doc / "fonts", ignore=fonts)
            for name in ("LICENSE-APACHE", "LICENSE-MIT", "NOTICE", "ATTRIBUTION.md", *(["ATTRIBUTION.toml"] if credits.exists() else [])):
                shutil.copy(source / app / name, doc)
            shutil.copy(patch, doc)
            shutil.copy(source / app / f"assets/app-icon/hicolor/scalable/apps/ai.storyteller.{app}.svg", target / "icon.svg")
            shutil.copy(source / app / f"packaging/linux/ai.storyteller.{app}.desktop", target / "upstream.desktop")
            # Its updater takes a folder with this file for a build of one's own, and doesn't replace what is in it.
            (target / ".rustc_info.json").touch()
            (target / "recipe").write_text(recipe)
            shutil.rmtree(home, ignore_errors=True)
            home.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(target, home)
    # No types of file in the entry: with them, it could become the application that opens them.
    lines = [line for line in (home / "upstream.desktop").read_text().splitlines() if not line.startswith(("MimeType=", "TryExec="))]
    text = re.sub(r"^Exec=\w+", lambda _: f'Exec="{home}/bin/{app}"', "\n".join(lines) + "\n", flags=re.M)
    text = re.sub(r"^Icon=.*", lambda _: f"Icon={home}/icon.svg", text, flags=re.M)
    write(entry, re.sub(r"^Name=(.*)", r"Name=\1 (Vitro)", text, flags=re.M))
    command.parent.mkdir(parents=True, exist_ok=True)
    command.unlink(missing_ok=True)
    command.symlink_to(home / "bin" / app)
    library = CONFIG / "ArtCraft/themes/library"
    library.mkdir(parents=True, exist_ok=True)
    for theme in (ROOT / "craft").glob("*.json"):
        shutil.copy(theme, library)
    return f"on, dark or light as the system. The other colors are in {WHERE[app]}"


def recolor():
    """Writes the accent of the look in the plain Vitro themes that are installed, blue without a look. True if any changed."""
    places = {CONFIG / "zed/themes/vitro.json": "zed/vitro.json", CONFIG / "opencode/themes/vitro.json": "opencode/vitro.json",
              CONFIG / "ArtCraft/themes/library/vitro.json": "craft/vitro.json",
              **{vault / ".obsidian/themes/Vitro/theme.css": "obsidian/Vitro/theme.css" for vault in vaults()}}
    for mode in palette.MODES:
        places[DATA / f"warp-terminal/themes/vitro-{mode}.yaml"] = f"warp/vitro-{mode}.yaml"
        for folder in HOME.glob(".vscode*/extensions/jvwaldrich0.vitro-themes-*"):
            places[folder / f"themes/vitro-{mode}.json"] = f"vscode/themes/vitro-{mode}.json"
    places = {path: name for path, name in places.items() if path.exists()}
    themes = palette.recolored(look() or "Blue") if places else {}
    old = [path for path, name in places.items() if path.read_text() != themes[name]]
    for path in old:
        write(path, themes[places[path]])
    return bool(old)


def look():
    """The accent of waldrich-look, or None when it isn't there or not in use."""
    try:
        shown = subprocess.run([shutil.which("waldrich-look") or HOME / ".local/bin/waldrich-look", "show", "--json"],
                               capture_output=True, text=True, timeout=20)
        look = json.loads(shown.stdout)
        if look["applied"]:
            return look["accent"] if look["accent"] in palette.ACCENTS else look["colors"]["accent"]
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError):
        pass


UNITS = {"vitro-themes.path": "[Unit]\nDescription=Notice when waldrich-look changes the look\n\n"
                              "[Path]\nPathChanged=%E/waldrich/appearance.json\n\n[Install]\nWantedBy=default.target\n",
         "vitro-themes.service": "[Unit]\nDescription=Give the Vitro themes the accent of waldrich-look\nStartLimitIntervalSec=0\n\n"
                                 "[Service]\nType=oneshot\n# several changes in a row are one\nExecStartPre=sleep 1\nExecStart="}


def follow(on):
    folder = CONFIG / "systemd/user"
    systemctl = ["systemctl", "--user"]
    if on:
        if not shutil.which("systemctl"):
            sys.exit("not followed: this needs systemd")
        command = " ".join('"%s"' % re.sub(r'(["\\])', r"\\\1", str(part)).replace("%", "%%").replace("$", "$$")
                           for part in (sys.executable, ROOT / "install.py", "--recolor"))
        for name, text in UNITS.items():
            write(folder / name, text + (command + "\n" if name.endswith(".service") else ""))
        subprocess.run([*systemctl, "daemon-reload"], check=True)
        subprocess.run([*systemctl, "enable", "--now", "vitro-themes.path"], check=True)
    elif (folder / "vitro-themes.path").exists():
        subprocess.run([*systemctl, "disable", "--now", "vitro-themes.path"])
        for name in UNITS:
            (folder / name).unlink(missing_ok=True)
        subprocess.run([*systemctl, "daemon-reload"])


def remove(app):
    if app in ("vlc", "qbittorrent") and running(app):
        return "skipped: close it and run this again"
    for path, new, old in reversed(undo.pop(app, [])):
        # what you changed afterwards is left alone
        if Path(path).exists() and new in (text := Path(path).read_text()):
            write(Path(path), text.replace(new, old, 1))
    write(UNDO, json.dumps(undo, indent=1))
    if app == "orca" and shutil.which("orca"):
        subprocess.run(["orca", "plugin", "uninstall", "jvwaldrich0.vitro-themes"], capture_output=True)
    if app == "vscode":
        for command in filter(shutil.which, CODES):
            subprocess.run([command, "--uninstall-extension", "jvwaldrich0.vitro-themes"], capture_output=True)
    ours = {"zed": [CONFIG / "zed/themes/vitro.json"], "qbittorrent": [DATA / "vitro-themes/qbittorrent"],
            "konsole": [DATA / "konsole" / f.name for f in (ROOT / "konsole").iterdir()],
            "warp": [DATA / "warp-terminal/themes" / f.name for f in (ROOT / "warp").iterdir()],
            "opencode": [CONFIG / "opencode/themes" / f.name for f in (ROOT / "opencode").iterdir()],
            # only what we built: without it, the entry and the command are of another install
            **{name: [*craft_paths(name), *([] if any(craft_paths(other)[0].exists() for other in CRAFT if other != name) else
                                            (CONFIG / "ArtCraft/themes/library" / f.name for f in (ROOT / "craft").glob("*.json")))]
               for name in CRAFT if craft_paths(name)[0].exists()},
            "obsidian": [vault / ".obsidian/themes/Vitro" for vault in vaults()] if app == "obsidian" else []}
    for path in ours.get(app, []):
        shutil.rmtree(path) if path.is_dir() else path.unlink(missing_ok=True)
    return "removed"


APPS = {"orca": (orca, ["orca"]), "vscode": (vscode, list(CODES)), "zed": (zed, ["zeditor", "zed", "zed-editor"]),
        "konsole": (konsole, ["konsole"]), "warp": (warp, ["warp-terminal"]), "vlc": (vlc, ["vlc"]), "qbittorrent": (qbittorrent, ["qbittorrent"]),
        "obsidian": (obsidian, ["obsidian"]), "opencode": (opencode, ["opencode-desktop"]),
        **{name: (lambda name=name: craft(name), [str(craft_paths(name)[0] / "bin" / name)]) for name in CRAFT}}

if __name__ == "__main__":
    names = [arg for arg in sys.argv[1:] if arg != "--remove"]
    if names in (["--recolor"], ["--follow"], ["--unfollow"]):
        if names != ["--recolor"]:
            follow(names == ["--follow"])
        while recolor():  # the look may have changed meanwhile
            pass
        sys.exit()
    if set(names) - set(APPS):
        sys.exit(__doc__)
    if "--remove" in sys.argv and not names:
        follow(False)
    for name in names or APPS:
        install, commands = APPS[name]
        if "--remove" in sys.argv:
            print(f"{name}: {remove(name)}")
        elif any(map(shutil.which, commands)) or name in CRAFT and names:
            print(f"{name}: {install()}")
        elif names:
            print(f"{name}: not found")
    if "--remove" not in sys.argv:
        recolor()
