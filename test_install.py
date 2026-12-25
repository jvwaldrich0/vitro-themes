#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Installs in an empty home with stand-in programs, twice, then removes: every setting must come back as it was."""
import hashlib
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
    # the source of a Craft app and its build: what the installer takes from them, with an invented model
    source = home / "source"
    for name in ("LICENSE-APACHE", "LICENSE-MIT", "NOTICE", "ATTRIBUTION.md", "licenses/a.txt", "fonts/a/OFL.txt", "fonts/a/a.ttf",
                 "assets/app-icon/hicolor/scalable/apps/ai.storyteller.pdfcraft.svg"):
        (source / name).parent.mkdir(parents=True, exist_ok=True)
        (source / name).write_text(name)
    model = {"url": (source / "NOTICE").as_uri(), "sha256": hashlib.sha256(b"NOTICE").hexdigest()}
    (source / "ATTRIBUTION.toml").write_text("[[fetched]]\nkind = 'model'\nfile = 'a.onnx'\n" + "".join(
        f"{prefix}{key} = '{value}'\n" for prefix in ("", "licence_") for key, value in model.items()))
    (source / "packaging/linux").mkdir(parents=True)
    (source / "packaging/linux/ai.storyteller.pdfcraft.desktop").write_text(
        "[Desktop Entry]\nName=PdfCraft\nExec=pdfcraft %U\nTryExec=pdfcraft\nIcon=a\nMimeType=application/pdf;\n")
    (programs / "git").write_text(f'#!/bin/sh\n[ "$1" = init ] && cp -r {source} "$3"\necho "$*" >> {home}/git.log\n')
    (programs / "rustc").write_text(f"#!/bin/sh\necho {home}\n")
    (programs / "cargo").write_text("#!/bin/sh\n")
    (programs / "cc").write_text("#!/bin/sh\n")
    (programs / "bwrap").write_text('#!/bin/sh\nwhile [ "$1" != CARGO_TARGET_DIR ]; do shift; done\nmkdir -p "$2/release"; echo built > "$2/release/pdfcraft"\n')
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

    apps = "orca vscode zed konsole vlc qbittorrent obsidian opencode pdfcraft".split()
    command, entry = home / ".local/bin/pdfcraft", home / ".local/share/applications/ai.storyteller.pdfcraft.desktop"
    command.parent.mkdir()
    command.write_text("of another install")
    install("pdfcraft")
    install("--remove", "pdfcraft")
    assert command.read_text() == "of another install" and not entry.exists() and not (home / "git.log").exists()
    command.unlink()
    install()
    assert not command.exists(), "built without being named"

    install(*apps)
    log = (home / "git.log").read_text()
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
    assert log == (home / "git.log").read_text(), "a second install built it again"
    assert command.read_text() == "built\n" and "1955e5635f37405e001a086eb00f06762d3296a7" in log and "pdfcraft.patch" in log
    assert "Name=PdfCraft (Vitro)" in entry.read_text() and "MimeType" not in entry.read_text()
    built = command.resolve().parent.parent
    assert (built / "share/pdfcraft/models/a.onnx").read_text() == "NOTICE" and not list(built.rglob("*.ttf"))
    library = home / ".config/ArtCraft/themes/library"
    (library / "mine.json").write_text("{}")
    assert len(list(library.glob("vitro*.json"))) == 5
    themes = home / ".config/opencode/themes"
    (themes / "mine.json").write_text("{}")
    assert len(list(themes.glob("vitro*.json"))) == 5

    install("--remove", *apps)
    for name, text in before.items():
        assert (home / name).read_text() == text, name
    assert not (home / "vault/.obsidian/themes/Vitro").exists() and not (home / ".config/zed/themes/vitro.json").exists()
    assert [f.name for f in themes.iterdir()] == ["mine.json"] and [f.name for f in library.iterdir()] == ["mine.json"]
    assert not command.is_symlink() and not entry.exists() and not built.exists()
    assert not list((home / ".cache").glob("vitro-themes*")), "the build left its folder"
print("ok")
