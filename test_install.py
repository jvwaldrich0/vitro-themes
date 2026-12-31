#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Installs in an empty home with stand-in programs, twice, then removes: every setting must come back as it was."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CRAFT = {"pdfcraft": "PdfCraft", "wordcraft": "WordCraft", "deckcraft": "DeckCraft", "gridcraft": "GridCraft"}
subprocess.run([sys.executable, ROOT / "build.py", "--check"], check=True)

with tempfile.TemporaryDirectory() as temp:
    home = Path(temp)
    programs = home / "bin"
    programs.mkdir()
    for name in "orca code zeditor konsole warp-terminal vlc qbittorrent obsidian opencode-desktop waldrich-look".split():
        (programs / name).write_text("#!/bin/sh\n")
    (programs / "pgrep").write_text("#!/bin/sh\nexit 1\n")
    (programs / "kreadconfig6").write_text('#!/bin/sh\ncase "$*" in *konsolerc*) echo me.profile;; *) echo 30,30,33;; esac\n')
    # the source of a Craft app and its build: what the installer takes from them, with an invented model
    source = home / "source"
    for name in ("LICENSE-APACHE", "LICENSE-MIT", "NOTICE", "ATTRIBUTION.md", "licenses/a.txt", "fonts/a/OFL.txt", "fonts/a/a.ttf",
                 "assets/fonts/OFL-b.txt", "assets/fonts/b.ttf", *(f"assets/app-icon/hicolor/scalable/apps/ai.storyteller.{app}.svg" for app in CRAFT)):
        (source / name).parent.mkdir(parents=True, exist_ok=True)
        (source / name).write_text(name)
    model = {"url": (source / "NOTICE").as_uri(), "sha256": hashlib.sha256(b"NOTICE").hexdigest()}
    (source / "ATTRIBUTION.toml").write_text("[[fetched]]\nkind = 'model'\nfile = 'a.onnx'\n" + "".join(
        f"{prefix}{key} = '{value}'\n" for prefix in ("", "licence_") for key, value in model.items()))
    (source / "packaging/linux").mkdir(parents=True)
    for app, name in CRAFT.items():
        (source / f"packaging/linux/ai.storyteller.{app}.desktop").write_text(
            f"[Desktop Entry]\nName={name}\nExec={app} %U\nTryExec={app}\nIcon=a\nMimeType=application/pdf;\n")
    # Only PdfCraft has a list of models, WordCraft has no folder of licenses, and GridCraft no fonts of its own either
    (programs / "git").write_text(f'#!/bin/sh\n[ "$1" = init ] && cp -r {source} "$3"\n'
                                  'case "$1 $3" in "init "*/wordcraft) rm -r "$3/licenses" "$3/ATTRIBUTION.toml";; "init "*/deckcraft) rm "$3/ATTRIBUTION.toml";; "init "*/gridcraft) rm -r "$3/licenses" "$3/assets/fonts" "$3/ATTRIBUTION.toml";; esac\n'
                                  f'echo "$*" >> {home}/git.log\n')
    (programs / "rustc").write_text(f"#!/bin/sh\necho {home}\n")
    (programs / "cargo").write_text("#!/bin/sh\n")
    (programs / "cc").write_text("#!/bin/sh\n")
    (programs / "bwrap").write_text('#!/bin/sh\nwhile [ "$1" != CARGO_TARGET_DIR ]; do shift; done\nout=$2/release\nfor app; do :; done\nmkdir -p "$out"; echo "built $app" > "$out/$app"\n')
    for program in programs.iterdir():
        program.chmod(0o755)
    before = {
        ".config/Code/User/settings.json": '// mine\n{\n    "workbench.colorTheme": "Other",\n    "editor.fontSize": 12,\n}\n',
        ".config/zed/settings.json": '// {not this}\n{\n  "ui_font_size": 16,\n  "theme": {\n    "mode": "system",\n    "dark": "Other",\n  },\n}\n',
        ".local/share/konsole/me.profile": "[Appearance]\nColorScheme=Other\nFont=Mono,12\n",
        ".config/warp-terminal/settings.toml": '[appearance]\ntheme = "other"\n\n[appearance.themes]\nsystem_theme = false\ntheme = "Dracula"\n\n[system]\na = 1\n',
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

    def accents():
        """The accent of each theme that can take one."""
        zed = json.loads((home / ".config/zed/themes/vitro.json").read_text())["themes"]
        library = home / ".config/ArtCraft/themes/library/vitro.json"
        found = {theme["style"]["border.focused"] for theme in zed}
        found |= {re.search(r'^accent: "(.*)"', (home / f".local/share/warp-terminal/themes/vitro-{mode}.yaml").read_text(), re.M)[1] for mode in ("dark", "light")}
        found |= set(re.findall(r"--vitro-accent: (.*);", (home / "vault/.obsidian/themes/Vitro/theme.css").read_text()))
        found |= {json.loads((extension / f"vitro-{mode}.json").read_text())["colors"]["focusBorder"] for mode in ("dark", "light")}
        opencode = json.loads((home / ".config/opencode/themes/vitro.json").read_text())
        found |= {opencode[mode]["palette"]["primary"] for mode in ("dark", "light")}
        return found | ({json.loads(library.read_text())["dark"]["accent.solid"]} if library.exists() else set())

    apps = "orca vscode zed konsole warp vlc qbittorrent obsidian opencode pdfcraft wordcraft deckcraft gridcraft".split()
    commands = {app: home / ".local/bin" / app for app in CRAFT}
    entries = {app: home / f".local/share/applications/ai.storyteller.{app}.desktop" for app in CRAFT}
    library = home / ".config/ArtCraft/themes/library"
    (home / ".local/bin").mkdir()
    for app, command in commands.items():
        command.write_text("of another install")
        install(app)
        install("--remove", app)
        assert command.read_text() == "of another install" and not entries[app].exists() and not (home / "git.log").exists()
        command.unlink()
    install()
    assert not any(command.exists() for command in commands.values()), "built without being named"

    # the Craft apps share the themes: they stay until the last one is removed
    names = list(CRAFT)
    for order in [side[turn:] + side[:turn] for side in (names, names[::-1]) for turn in range(len(names))]:
        install(*order)
        for done, app in enumerate(order, 1):
            kept = {path: path.read_bytes() for path in (*library.iterdir(), *(entries[other] for other in order[done:]))}
            install("--remove", app)
            assert not commands[app].is_symlink() and not entries[app].exists()
            if done < len(order):
                assert len(kept) == 5 + len(order) - done and kept == {path: path.read_bytes() for path in kept}, f"removing {app} changed another"
                assert all(commands[other].exists() for other in order[done:])
        assert not list(library.iterdir())
    (home / "git.log").unlink()

    install(*apps)
    log = (home / "git.log").read_text()
    after = {name: (home / name).read_text() for name in before}
    install(*apps)
    assert after == {name: (home / name).read_text() for name in before}, "a second install changed something"
    assert '"workbench.preferredDarkColorTheme": "Vitro Dark"' in after[".config/Code/User/settings.json"]
    assert '"dark": "Vitro Dark"' in after[".config/zed/settings.json"] and "Other" not in after[".config/zed/settings.json"]
    assert "ColorScheme=VitroDarkGlass\nFont" in after[".local/share/konsole/me.profile"]
    assert after[".config/vlc/vlc-qt-interface.conf"].index("MainToolbar1") < after[".config/vlc/vlc-qt-interface.conf"].index("[Recents")
    warp = tomllib.loads(after[".config/warp-terminal/settings.toml"])
    assert warp["appearance"]["themes"].pop("system_theme") is True and warp["system"] == {"a": 1}
    for mode, chosen in warp["appearance"]["themes"].pop("selected_system_themes").items():
        file = home / ".local/share/warp-terminal/themes" / chosen["custom"]["path"]
        assert file.read_text().startswith(f'name: "{chosen["custom"]["name"]}"\n') and mode in file.name
    assert warp["appearance"] == {"theme": "other", "themes": {"theme": "Dracula"}}
    assert "General\\UseCustomUITheme=true" in after[".config/qBittorrent/qBittorrent.conf"]
    assert json.loads(after["vault/.obsidian/appearance.json"]) == {"cssTheme": "Vitro"}
    assert json.loads(after["vault2/.obsidian/appearance.json"]) == {"cssTheme": "Vitro", "accentColor": "#123456"}
    assert log == (home / "git.log").read_text(), "a second install built it again"
    assert "1955e5635f37405e001a086eb00f06762d3296a7" in log and "e059dd7ec2d5477a367195d7789ad085a39a8368" in log
    assert "99f845c691382f9d6e38d224cd19b617ac49096d" in log and "fc9fd456b70041e7beced6d295085b83349c3ea3" in log
    built = {app: command.resolve().parent.parent for app, command in commands.items()}
    for app, name in CRAFT.items():
        assert commands[app].read_text() == f"built {app}\n" and f"{app}.patch" in log
        assert f"Name={name} (Vitro)" in entries[app].read_text() and "MimeType" not in entries[app].read_text()
        assert not list(built[app].rglob("*.ttf")) and list((built[app] / "share/doc" / app).rglob("OFL*.txt"))
        assert (built[app] / "share/doc" / app / "licenses").exists() == (app != "gridcraft")
    assert (built["pdfcraft"] / "share/pdfcraft/models/a.onnx").read_text() == "NOTICE"
    (library / "mine.json").write_text("{}")
    assert len(list(library.glob("vitro*.json"))) == 5
    warps = home / ".local/share/warp-terminal/themes"
    (warps / "mine.yaml").write_text("")
    assert len(list(warps.glob("vitro*.yaml"))) == 10
    themes = home / ".config/opencode/themes"
    (themes / "mine.json").write_text("{}")
    assert len(list(themes.glob("vitro*.json"))) == 5

    # the accent of waldrich-look
    blue, own = {"#0a84ff", "#007aff"}, (home / ".config/zed/themes/vitro.json").read_text()
    extension = home / ".vscode/extensions/jvwaldrich0.vitro-themes-1.0.0/themes"
    shutil.copytree(ROOT / "vscode/themes", extension)
    look = programs / "waldrich-look"
    (programs / "systemctl").write_text(f'#!/bin/sh\necho "$*" >> {home}/systemctl.log\n')
    (programs / "systemctl").chmod(0o755)
    def show(accent, color, applied=True):
        look.write_text("#!/bin/sh\ncat << E\n" + json.dumps({"accent": accent, "applied": applied, "colors": {"accent": color}}) + "\nE\n")
    show("Claude", "#d97757", applied=False)
    install(*apps)
    assert accents() == blue, "a look that isn't in use changed the accent"
    show("Claude", "#d97757")
    install("zed")
    assert accents() == {"#d97757"}
    show("wallpaper", "#36afa0")
    install("--recolor")
    assert accents() == {"#36afa0"} and after == {name: (home / name).read_text() for name in before}
    units = home / ".config/systemd/user"
    install("--follow")
    assert f'"{ROOT}/install.py" "--recolor"' in (units / "vitro-themes.service").read_text() and (units / "vitro-themes.path").exists()
    look.unlink()
    install("--recolor")
    assert accents() == blue and (home / ".config/zed/themes/vitro.json").read_text() == own
    install("--unfollow")
    assert not list(units.iterdir()) and "disable --now vitro-themes.path" in (home / "systemctl.log").read_text()
    install("--follow")
    (programs / "orca").rename(programs / "gone")  # removing doesn't need the programs
    install("--remove")
    (programs / "gone").rename(programs / "orca")
    install(*apps)
    install("--remove", *apps)
    assert not list(units.iterdir())
    for name, text in before.items():
        assert (home / name).read_text() == text, name
    assert not (home / "vault/.obsidian/themes/Vitro").exists() and not (home / ".config/zed/themes/vitro.json").exists()
    assert [f.name for f in warps.iterdir()] == ["mine.yaml"]
    assert [f.name for f in themes.iterdir()] == ["mine.json"] and [f.name for f in library.iterdir()] == ["mine.json"]
    assert not any(path.is_symlink() or path.exists() for path in (*commands.values(), *entries.values(), *built.values()))
    assert not list((home / ".cache").glob("vitro-themes*")), "the build left its folder"

sys.dont_write_bytecode = True
import build  # noqa: E402
for color in ("#000000", "#ffffff", "#808080", "#ffff00", "#0000ff", "#ff00ff", "#201008"):
    build.recolored(color)  # it checks the contrast of every theme
print("ok")
