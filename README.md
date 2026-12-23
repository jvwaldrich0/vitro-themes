<div align="center">

# Vitro Themes

**The dark and light glass of Vitro, for the applications that bring their own look.**

![Orca](https://img.shields.io/badge/Orca-5_colors-D97757)
![VSCode](https://img.shields.io/badge/VSCode-0A84FF)
![Zed](https://img.shields.io/badge/Zed-0A84FF)
![Konsole](https://img.shields.io/badge/Konsole-0A84FF)
![Obsidian](https://img.shields.io/badge/Obsidian-0A84FF)
![qBittorrent](https://img.shields.io/badge/qBittorrent-0A84FF)
![VLC](https://img.shields.io/badge/VLC-0A84FF)
![OpenCode](https://img.shields.io/badge/OpenCode-5_colors-D97757)
[![GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-green)](LICENSE)

<img src="docs/hero.webp" alt="Orca in dark glass with Claude orange, Obsidian in light glass, Konsole with the wallpaper showing through, and VLC with its controls in the middle" width="100%">

</div>

[Vitro](https://github.com/jvwaldrich0/vitro) gives Qt, GTK and Plasma one look. Some applications don't listen to the desktop: they have themes of their own. These are the ones for eight of them, all made from one palette, so a red in the terminal is the same red in the editor.

- **Dark and light in every one.** Orca, VSCode, Zed, qBittorrent and OpenCode change by themselves with the system.
- **Easy to read.** Every text color is checked against its backgrounds when the themes are written.
- **Easy to undo.** The installer remembers each setting it changes and puts it back.

## Install

You need Python 3. This finds which of the eight you have and turns their themes on:

```sh
git clone https://github.com/jvwaldrich0/vitro-themes
cd vitro-themes
./install.py
```

Name them to choose: `./install.py zed konsole`. Close VLC and qBittorrent first, since they write their settings when they close. `./install.py --remove` takes everything out, and leaves alone what you changed afterwards.

It writes only in your home. To install by hand, see each application below.

## Orca

<img src="docs/orca.webp" alt="Orca in dark glass with blue and in light glass with Claude orange" width="100%">

Five accent colors, each one dark and light: **blue**, the one of Vitro, **Claude** orange, **purple**, **green** and **graphite**. There are two terminal palettes too.

<img src="docs/orca-colors.webp" alt="The same window with the five accents: blue, Claude orange, purple, green and graphite" width="100%">

```sh
orca plugin install jvwaldrich0/vitro-themes
```

Then choose the theme in Orca, under Settings → Appearance. It is data only: no code runs.

## VSCode

<img src="docs/vscode.webp" alt="VSCode in dark and light" width="100%">

The window, the code, the diffs and the terminal. It works in VSCode, Insiders and VSCodium. By hand:

```sh
./build.py --vsix vitro.vsix
code --install-extension vitro.vsix
```

## Zed

<img src="docs/zed.webp" alt="Zed in dark and light" width="100%">

By hand, copy `zed/vitro.json` to `~/.config/zed/themes/` and choose Vitro Dark or Vitro Light.

## Konsole

<img src="docs/konsole.webp" alt="Konsole in dark and light, with the blurred wallpaper showing through" width="100%">

Vitro already has the solid schemes, Vitro Dark and Vitro Light. These are **Vitro Dark Glass** and **Vitro Light Glass**: the same colors, with what is behind the window blurred. They need the blur effect of KWin. By hand, copy `konsole/*.colorscheme` to `~/.local/share/konsole/` and choose one in your profile, under Appearance.

## Obsidian

<img src="docs/obsidian.webp" alt="A note in Obsidian, in dark and light" width="100%">

It keeps the accent color you chose in Settings → Appearance. Clear it to have the blue of Vitro. By hand, copy `obsidian/Vitro` to `.obsidian/themes/` in your vault.

## qBittorrent

<img src="docs/qbittorrent.webp" alt="qBittorrent in dark and light" width="100%">

The colors of the list and the log, and all its icons redrawn in the palette. The window itself follows your Plasma colors, so it looks its best with the Vitro style. By hand, choose `qbittorrent/config.json` in Tools → Preferences → Behavior → Use custom UI Theme.

## VLC

<img src="docs/vlc.webp" alt="VLC in dark and light, with the controls in the middle" width="100%">

VLC already takes its colors from Plasma. This gives its bar a calmer order: one line for the time, the controls in the middle, the volume at the left and full screen at the right. Its buttons are only moved, so you can keep changing them in Tools → Customize Interface. The look of the pictures comes from the Vitro style.

## OpenCode

<img src="docs/opencode.webp" alt="A conversation in OpenCode, in dark and light" width="100%">

For the desktop application, in the same five colors as Orca: Vitro, Vitro Claude, Vitro Purple, Vitro Green and Vitro Graphite. Each one is dark and light. The installer copies them, and you choose one in Settings → Appearance → Theme. The sidebar in the picture is in Settings → Preferences → Layout. By hand, copy `opencode/*.json` to `~/.config/opencode/themes/`.

## Change it

The palette is at the top of `build.py`, and everything else is written from it. Change a color, run `./build.py`, and all eight follow. `./test_install.py` checks that the themes are up to date, and that installing and removing leaves your settings as they were.

## Good to know

Tested on Arch Linux, Plasma 6 on X11, with Orca 1.4, VSCode Insiders 1.152, Zed 1.33, Konsole 26.12, Obsidian 1.15, qBittorrent 5.3, VLC 3.0 and OpenCode 2.6. Not tested on Wayland, Windows or macOS.

The pictures were taken with sample files. VLC 4 has another interface, and the bar here is for VLC 3.

## Credits and license

[GPL-3.0-or-later](LICENSE). The icons in `qbittorrent/icons` and `src/qbittorrent-icons` are from [qBittorrent](https://github.com/qbittorrent/qBittorrent), GPL-3.0-or-later, with new colors. This project isn't affiliated with any of these applications, nor with Anthropic.
