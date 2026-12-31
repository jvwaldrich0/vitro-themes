<div align="center">

# Vitro Themes

**The dark and light glass of Vitro, for the applications that bring their own look.**

![Orca](https://img.shields.io/badge/Orca-5_colors-D97757)
![VSCode](https://img.shields.io/badge/VSCode-0A84FF)
![Zed](https://img.shields.io/badge/Zed-0A84FF)
![Konsole](https://img.shields.io/badge/Konsole-0A84FF)
![Warp](https://img.shields.io/badge/Warp-5_colors-D97757)
![Obsidian](https://img.shields.io/badge/Obsidian-0A84FF)
![qBittorrent](https://img.shields.io/badge/qBittorrent-0A84FF)
![VLC](https://img.shields.io/badge/VLC-0A84FF)
![OpenCode](https://img.shields.io/badge/OpenCode-5_colors-D97757)
![PdfCraft](https://img.shields.io/badge/PdfCraft-5_colors-D97757)
![WordCraft](https://img.shields.io/badge/WordCraft-5_colors-D97757)
![DeckCraft](https://img.shields.io/badge/DeckCraft-5_colors-D97757)
![GridCraft](https://img.shields.io/badge/GridCraft-5_colors-D97757)
[![GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-green)](LICENSE)

<img src="docs/hero.webp" alt="Orca in dark glass with Claude orange, Obsidian in light glass, Konsole with the wallpaper showing through, and VLC with its controls in the middle" width="100%">

</div>

[Vitro](https://github.com/jvwaldrich0/vitro) gives Qt, GTK and Plasma one look. Some applications don't listen to the desktop: they have themes of their own. These are the ones for thirteen of them, all made from one palette, so a red in the terminal is the same red in the editor.

- **Dark and light in every one.** Orca, VSCode, Zed, Warp, qBittorrent, OpenCode, PdfCraft, WordCraft, DeckCraft and GridCraft change by themselves with the system.
- **Easy to read.** Every text color is checked against its backgrounds when the themes are written.
- **Easy to undo.** The installer remembers each setting it changes and puts it back.

## Install

You need Python 3. This finds which of them you have and turns their themes on, except for PdfCraft, WordCraft, DeckCraft and GridCraft, which you name (see below):

```sh
git clone https://github.com/jvwaldrich0/vitro-themes
cd vitro-themes
./install.py
```

Name them to choose: `./install.py zed konsole`. Close VLC and qBittorrent first, since they write their settings when they close. `./install.py --remove` takes everything out, and leaves alone what you changed afterwards.

### Your accent color

With [waldrich-look](https://github.com/jvwaldrich0/vitro#change-the-look) in use, the plain Vitro themes take its accent instead of blue, any color, in VSCode, Zed, Warp, Obsidian, OpenCode and the Craft applications. To have them change whenever you change the look:

```sh
./install.py --follow      # --unfollow stops it
```

This adds a small systemd user unit that runs this folder's `install.py`, so keep the folder where it is. An open Obsidian changes at once. VSCode needs Developer: Reload Window, and the others may need to be reopened: this wasn't tested in them. In Orca you choose one of its five colors by hand. Konsole, qBittorrent and VLC have no accent of their own.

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

## Warp

<img src="docs/warp.webp" alt="Warp in dark and light, with a command that failed between two that worked" width="100%">

The same five colors as Orca, each one dark and light, with the 16 colors of the terminal. The installer turns on Vitro Dark and Vitro Light, and Warp changes between them with the system. The other colors are in Settings → Appearance → Themes. Your window opacity stays as it is. By hand, copy `warp/*.yaml` to `~/.local/share/warp-terminal/themes/` and choose one there.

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

## PdfCraft

<img src="docs/pdfcraft.webp" alt="A document in PdfCraft, in dark and light" width="100%">

The same five colors, each one dark and light. The pages of your PDF keep their own colors.

PdfCraft can't load a theme yet: it has the theme format of its suite, but doesn't read the folder where the themes are. So this one is a **modified build**, not the application its authors publish:

```sh
./install.py pdfcraft
```

It downloads the source of PdfCraft 0.23.2, applies [one small patch](craft/pdfcraft.patch), builds it and installs it in your home, as "PdfCraft (Vitro)". You need Git, Rust 1.95 or later, a C compiler, [bubblewrap](https://github.com/containers/bubblewrap), 8 GB of memory and 7 GB of free disk while it builds, which took about half an hour here. The build runs without network and without seeing your files.

- Choose the color in Preferences, under Appearance: one for light and one for dark. The choice stays in `~/.config/ArtCraft/themes`, the folder of the suite, and any theme you put in its `library` is there too.
- It doesn't become the application for PDF files. For that, choose it in the settings of your desktop.
- It doesn't look for updates when it starts, unless you turn that on. A new version comes with a new version of this repository.
- It starts as fast as the original release and uses the same memory: 120 ms and 230 MB for both, with a small document open.
- The logos of ArtCraft aren't in it, as [their license](https://github.com/storytold/pdfcraft/blob/v0.23.2/docs/brand/LICENSE-brand.txt) asks of modified versions.
- `./install.py --remove pdfcraft` takes the application out, and the themes too unless one of the other three uses them. Your PdfCraft preferences stay.

## WordCraft

<img src="docs/wordcraft.webp" alt="A document in WordCraft, in dark and light" width="100%">

The same five colors, each one dark and light. The pages of your document keep their own colors.

WordCraft doesn't read themes either, so this is a **modified build** too:

```sh
./install.py wordcraft
```

It builds WordCraft 0.22.0 with [one small patch](craft/wordcraft.patch) and installs it in your home, as "WordCraft (Vitro)". It needs the same as PdfCraft and takes about as long, with 7 GB of free disk.

- Choose the color in View → Interface Theme, under light, dark and system. It applies to light and dark, and the other three Craft applications here follow the same choice.
- The patch changes colors, the text of About and the check for updates at start, which is off. How it opens, saves and recovers documents is the code of the original: the same edits gave the same files in DOCX, ODT, RTF, HTML, Markdown and text.
- It doesn't become the application for Word documents. For that, choose it in the settings of your desktop.
- It starts as fast as the original release and uses the same memory: 233 ms and 295 MB for both, with a two-page document open.
- `./install.py --remove wordcraft` takes the application out, and the themes too unless one of the other three uses them. Your documents and WordCraft preferences stay.

## DeckCraft

<img src="docs/deckcraft.webp" alt="A presentation in DeckCraft, in dark and light" width="100%">

The same five colors, each one dark and light. Your slides keep their own colors: in the editor, in the thumbnails and in the slide show.

DeckCraft has only its own light and dark, so this is a **modified build** too:

```sh
./install.py deckcraft
```

It builds DeckCraft 0.20.0 with [one patch](craft/deckcraft.patch) and installs it in your home, as "DeckCraft (Vitro)". It needs the same as PdfCraft and takes about as long, with 7 GB of free disk.

- Choose the color in View → Interface Theme, under light, dark and system. It applies to light and dark, and the other three follow the same choice. The themes in Design are those of the presentation, and don't change.
- It follows the system's light and dark, which the original doesn't, until you choose one of them by hand.
- The patch changes colors, the text of About and the check for updates at start, which is off. How it opens, saves and recovers presentations is the code of the original: the same edits gave the same files in PPTX, POTX, PPSX and DeckCraft's own format.
- The slide show and the presenter's view look as in the original.
- It doesn't become the application for PowerPoint files. For that, choose it in the settings of your desktop.
- It is about as light as the original release: it starts in 164 ms instead of 156 and uses 203 MB instead of 198, with five slides open.
- `./install.py --remove deckcraft` takes the application out, and the themes too unless one of the other three uses them. Your presentations and DeckCraft preferences stay.

## GridCraft

<img src="docs/gridcraft.webp" alt="A workbook in GridCraft, in dark and light" width="100%">

The same five colors, each one dark and light. The sheet stays white in dark too, as in the original, and your cells, charts, conditional formatting and tab colors keep their own colors.

GridCraft has only its own light and dark, so this is a **modified build** too:

```sh
./install.py gridcraft
```

It builds GridCraft 0.20.0 with [one patch](craft/gridcraft.patch) and installs it in your home, as "GridCraft (Vitro)". It needs the same as PdfCraft and takes about as long, with 7 GB of free disk.

- Choose the color in View → Display theme, under light, dark and system. It applies to light and dark, and the other three follow the same choice. The themes in Page Layout are those of the workbook, and don't change.
- On the sheet, only the selection takes the color of the theme.
- It follows the system's light and dark through the standard setting of the desktop portal.
- The patch changes colors, the text of About and the check for updates at start, which is off. How it calculates, opens and saves is the code of the original: the same edits gave the same files in XLSX, CSV, TSV, JSON, HTML and PDF.
- The limits of the original stay: it opens ODS and SLK but doesn't save them, and it doesn't recover unsaved work after a crash. AutoSave is off until you turn it on, and only saves XLSX.
- It doesn't become the application for spreadsheets. For that, choose it in the settings of your desktop.
- It is as light as the original release: it starts in 170 ms instead of 178 and uses 257 MB instead of 256, with a small workbook open.
- `./install.py --remove gridcraft` takes the application out, and the themes too unless one of the other three uses them. Your workbooks and GridCraft preferences stay.

## Change it

The palette is at the top of `build.py`, and everything else is written from it. Change a color, run `./build.py`, and all of them follow. `./test_install.py` checks that the themes are up to date, and that installing and removing leaves your settings as they were.

## Good to know

Tested on Arch Linux, Plasma 6 on X11, with Orca 1.4, VSCode Insiders 1.152, Zed 1.33, Konsole 26.12, Warp 2026.12.16, Obsidian 1.15, qBittorrent 5.3, VLC 3.0, OpenCode 2.6, PdfCraft 0.23.2, WordCraft 0.22.0, DeckCraft 0.20.0 and GridCraft 0.20.0. Only these last four were tested on Wayland too. Not tested on Windows or macOS. The same four were tested with drawing by software, without a graphics card.

The pictures were taken with sample files. VLC 4 has another interface, and the bar here is for VLC 3.

## Credits and license

[GPL-3.0-or-later](LICENSE). The icons in `qbittorrent/icons` and `src/qbittorrent-icons` are from [qBittorrent](https://github.com/qbittorrent/qBittorrent), GPL-3.0-or-later, with new colors. [PdfCraft](https://github.com/storytold/pdfcraft), [WordCraft](https://github.com/storytold/wordcraft), [DeckCraft](https://github.com/storytold/deckcraft) and [GridCraft](https://github.com/storytold/gridcraft) are by their contributors, under Apache-2.0 or MIT; the patches in `craft` change parts of them and are under the same licenses. Each build keeps its license, its NOTICE and its credits in `share/doc`. This project isn't affiliated with any of these applications, nor with Anthropic.
