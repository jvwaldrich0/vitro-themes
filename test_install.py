#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Installs in an empty home with stand-in programs, twice, then removes: every setting must come back as it was."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
subprocess.run([sys.executable, ROOT / "build.py", "--check"], check=True)

with tempfile.TemporaryDirectory() as temp:
    home = Path(temp)
    programs = home / "bin"
    programs.mkdir()
    for name in "orca code zeditor konsole vlc qbittorrent obsidian opencode-desktop".split():
        (programs / name).write_text("#!/bin/sh\n")
    (programs / "pgrep").write_text("#!/bin/sh\nexit 1\n")
    (programs / "kreadconfig6").write_text('#!/bin/sh\ncase "$*" in *konsolerc*) echo me.profile;; *) echo 30,30,33;; esac\n')
    for program in programs.iterdir():
        program.chmod(0o755)
    before = {
        ".config/Code/User/settings.json": '// mine\n{\n    "workbench.colorTheme": "Other",\n    "editor.fontSize": 12,\n}\n',
        ".config/zed/settings.json": '// {not this}\n{\n  "ui_font_size": 16,\n  "theme": {\n    "mode": "system",\n    "dark": "Other",\n  },\n}\n',
        ".local/share/konsole/me.profile": "[Appearance]\nColorScheme=Other\nFont=Mono,12\n",
        ".config/vlc/vlc-qt-interface.conf": "[MainWindow]\nadv-controls=0\n\n[RecentsMRL]\nlist=a\n",
        ".config/qBittorrent/qBittorrent.conf": "[Preferences]\nGeneral\\Locale=en\nGeneral\\UseCustomUITheme=false\n",
        "vault/.obsidian/appearance.json": "{}",
        "vault2/.obsidian/appearance.json": '{\n  "cssTheme": "Other",\n  "accentColor": "#123456"\n}',
    }
    for name, text in before.items():
        (home / name).parent.mkdir(parents=True, exist_ok=True)
        (home / name).write_text(text)
    listed = home / ".config/obsidian/obsidian.json"
    listed.parent.mkdir()
    listed.write_text(json.dumps({"vaults": {"a": {"path": str(home / "vault")}, "b": {"path": str(home / "vault2")}}}))

    env = {"HOME": temp, "PATH": f"{programs}:/usr/bin"}

    def install(*args):
        subprocess.run([sys.executable, ROOT / "install.py", *args], env=env, check=True, stdout=subprocess.DEVNULL)

    apps = "orca vscode zed konsole vlc qbittorrent obsidian opencode".split()
    install(*apps)
    after = {name: (home / name).read_text() for name in before}
    install(*apps)
    assert after == {name: (home / name).read_text() for name in before}, "a second install changed something"
    assert '"workbench.preferredDarkColorTheme": "Vitro Dark"' in after[".config/Code/User/settings.json"]
    assert '"dark": "Vitro Dark"' in after[".config/zed/settings.json"] and "Other" not in after[".config/zed/settings.json"]
    assert "ColorScheme=VitroDarkGlass\nFont" in after[".local/share/konsole/me.profile"]
    assert after[".config/vlc/vlc-qt-interface.conf"].index("MainToolbar1") < after[".config/vlc/vlc-qt-interface.conf"].index("[Recents")
    assert "General\\UseCustomUITheme=true" in after[".config/qBittorrent/qBittorrent.conf"]
    assert json.loads(after["vault/.obsidian/appearance.json"]) == {"cssTheme": "Vitro"}
    assert json.loads(after["vault2/.obsidian/appearance.json"]) == {"cssTheme": "Vitro", "accentColor": "#123456"}
    themes = home / ".config/opencode/themes"
    (themes / "mine.json").write_text("{}")
    assert len(list(themes.glob("vitro*.json"))) == 5

    install("--remove", *apps)
    for name, text in before.items():
        assert (home / name).read_text() == text, name
    assert not (home / "vault/.obsidian/themes/Vitro").exists() and not (home / ".config/zed/themes/vitro.json").exists()
    assert [f.name for f in themes.iterdir()] == ["mine.json"]
print("ok")
