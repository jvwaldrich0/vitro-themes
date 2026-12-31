#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Writes every theme from the one palette below, which is the one of Vitro.

build.py          write the themes
build.py --check  fail when a committed theme differs from the palette
build.py --vsix F pack the VSCode extension in F
"""
import colorsys
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERSION = "1.0.0"

MODES = {
    "dark": dict(
        view="#161618", window="#1e1e21", alt="#28282b", raised="#2a2a2d", button="#2e2e32",
        border="#343438", text="#f5f5f7", soft="#d6d6db", muted="#9aa3ad", faint="#82828a",
        red="#ff5a50", green="#34d15c", yellow="#ffb340", blue="#5aa9ff", purple="#c879f5", cyan="#5ac8fa",
        ansi=["#2e2e32", "#ff5a50", "#34d15c", "#ffb340", "#3d9bff", "#c879f5", "#5ac8fa", "#d6d6db"],
        bright=["#82828a", "#ff8078", "#66e08a", "#ffc96b", "#74b7ff", "#d79cf8", "#8bdafc", "#ffffff"]),
    "light": dict(
        view="#ffffff", window="#ececef", alt="#e2e2e6", raised="#fafafc", button="#fcfcfd",
        border="#d4d4d9", text="#1d1d1f", soft="#48484c", muted="#5c5c61", faint="#6e6e73",
        red="#c8281f", green="#1d7a37", yellow="#8f5a00", blue="#0062cc", purple="#8e35b8", cyan="#00708f",
        ansi=["#1d1d1f", "#c8281f", "#1d7a37", "#8f5a00", "#0062cc", "#8e35b8", "#00708f", "#6e6e73"],
        bright=["#5c5c61", "#d8362c", "#23843f", "#9a6200", "#0a6fdb", "#9b45c4", "#0a7c9c", "#48484c"]),
}

# name: {mode: (accent, text on the accent, accent as text)}
ACCENTS = {
    "Blue": dict(dark=("#0a84ff", "#ffffff", "#5aa9ff"), light=("#007aff", "#ffffff", "#0062cc")),
    "Claude": dict(dark=("#d97757", "#1d1d1f", "#e8957a"), light=("#d97757", "#1d1d1f", "#a34a2a")),
    "Purple": dict(dark=("#bf5af2", "#1d1d1f", "#d08cf6"), light=("#8e35b8", "#ffffff", "#8e35b8")),
    "Green": dict(dark=("#30d158", "#1d1d1f", "#34d15c"), light=("#1d7a37", "#ffffff", "#1d7a37")),
    "Graphite": dict(dark=("#98989d", "#1d1d1f", "#b8b8bd"), light=("#5c5c61", "#ffffff", "#48484c")),
}


def rgb(color):
    return [int(color[i:i + 2], 16) for i in (1, 3, 5)]


def mix(top, bottom, share):
    return "#" + "".join(f"{round(a * share + b * (1 - share)):02x}" for a, b in zip(rgb(top), rgb(bottom)))


def contrast(a, b):
    def light(color):
        parts = [c / 255 for c in rgb(color)]
        parts = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
        return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]
    high, low = sorted((light(a), light(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def theme(mode, accent):
    t = dict(MODES[mode])
    t["accent"], t["on"], t["link"] = ACCENTS[accent][mode]
    t["hover"] = mix(t["text"], t["window"], 0.07)
    t["active"] = mix(t["accent"], t["window"], 0.24)
    t["select"] = mix(t["accent"], t["view"], 0.32)
    t["line"] = mix(t["text"], t["view"], 0.04)
    t["added"], t["removed"] = mix(t["green"], t["view"], 0.14), mix(t["red"], t["view"], 0.14)
    t["added2"], t["removed2"] = mix(t["green"], t["view"], 0.28), mix(t["red"], t["view"], 0.28)
    for color in ("text", "soft", "muted", "red", "green", "yellow", "blue", "purple", "cyan", "link"):
        for ground in ("view", "window", "raised"):
            assert contrast(t[color], t[ground]) >= 4.4, (mode, accent, color, ground)
    assert contrast(t["text"], t["select"]) >= 4.5, (mode, accent)
    # Vitro and macOS put white on their blue, below 4.5, and waldrich-look on any color down to 3
    assert contrast(t["on"], t["accent"]) >= (3 if accent == "Blue" else 4.5), (mode, accent)
    return t


def recolored(accent):
    """Every theme, with accent, a name of the five or #rrggbb, where they have the blue of Vitro."""
    blue = ACCENTS["Blue"]
    colors = dict(ACCENTS.get(accent) or dict.fromkeys(MODES, accent))
    try:
        while True:
            ACCENTS["Blue"] = {mode: color if isinstance(color, tuple) else readable(color, mode) for mode, color in colors.items()}
            try:
                return outputs()
            except AssertionError as failed:  # too light or too dark for the text on its tints: closer to grey
                mode = failed.args[0][0]
                colors[mode] = mix("#808080", colors[mode], 0.1)
    finally:
        ACCENTS["Blue"] = blue


def readable(accent, mode):
    """The accent with its text, white if it can be read as in waldrich-look, and itself as text."""
    m, link = MODES[mode], accent
    while min(contrast(link, m[ground]) for ground in ("view", "window", "raised")) < 4.5:
        link = mix(m["text"], link, 0.1)
    return accent, "#ffffff" if contrast("#ffffff", accent) >= 3 else "#1d1d1f", link


def scopes(t):
    rules = [
        ("comment, punctuation.definition.comment", t["faint"], "italic"),
        ("keyword, storage, keyword.operator.new, keyword.operator.expression, variable.language", t["purple"], None),
        ("string, markup.inline.raw, markup.fenced_code", t["green"], None),
        ("string.regexp, constant.character.escape", t["cyan"], None),
        ("constant.numeric, constant.language, constant.other, support.constant, variable.other.enummember", t["yellow"], None),
        ("entity.name.function, support.function, meta.function-call.generic", t["blue"], None),
        ("entity.name.type, entity.name.class, entity.other.inherited-class, support.type, support.class, entity.name.namespace, storage.type.java, storage.type.cs", t["cyan"], None),
        ("entity.name.tag, punctuation.definition.tag", t["red"], None),
        ("entity.other.attribute-name", t["yellow"], None),
        ("variable, variable.parameter, meta.object-literal.key", t["text"], None),
        ("support.type.property-name, entity.name.tag.yaml", t["blue"], None),
        ("keyword.operator, punctuation, meta.brace", t["muted"], None),
        ("markup.heading, entity.name.section", t["blue"], "bold"),
        ("markup.bold", t["text"], "bold"),
        ("markup.italic", t["text"], "italic"),
        ("markup.underline.link", t["link"], "underline"),
        ("markup.inserted", t["green"], None),
        ("markup.deleted", t["red"], None),
        ("markup.changed", t["yellow"], None),
        ("invalid", t["red"], None),
    ]
    return [{"scope": scope.split(", "), "settings": {"foreground": color, **({"fontStyle": style} if style else {})}}
            for scope, color, style in rules]


ANSI = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]


def orca(mode, accent):
    t = theme(mode, accent)
    groups = {
        "view": "background editor-surface tab-active",
        "window": "sidebar worktree-sidebar tab-bar tab-inactive card",
        "raised": "popover",
        "alt": "secondary muted host-badge chat-user-message",
        "hover": "accent sidebar-accent worktree-sidebar-accent",
        "active": "worktree-sidebar-active",
        "border": "border floating-border menu-separator input sidebar-border worktree-sidebar-border "
                  "worktree-sidebar-section-divider split-divider chat-inline-code-border",
        "text": "foreground card-foreground popover-foreground secondary-foreground accent-foreground "
                "sidebar-foreground sidebar-accent-foreground worktree-sidebar-foreground "
                "worktree-sidebar-accent-foreground tab-active-foreground chat-bold-foreground "
                "chat-selection-foreground",
        "muted": "muted-foreground host-badge-foreground tab-inactive-foreground chat-muted-foreground",
        "accent": "primary ring sidebar-primary sidebar-ring worktree-sidebar-ring worktree-sidebar-active-border "
                  "tab-active-indicator split-divider-hover chart-1",
        "on": "primary-foreground sidebar-primary-foreground theme-accent-foreground",
        "link": "text-link chat-inline-code-foreground",
        "select": "chat-selection editor-selection",
        "line": "chat-code-block chat-inline-code",
        "green": "diff-added git-decoration-added git-decoration-untracked chart-2",
        "red": "diff-removed git-decoration-deleted chart-3",
        "yellow": "git-decoration-modified chart-4",
        "cyan": "git-decoration-renamed chart-5",
        "purple": "git-decoration-copied",
        "faint": "git-decoration-ignored",
        "added": "diff-added-background", "added2": "diff-added-emphasis diff-added-gutter",
        "removed": "diff-removed-background", "removed2": "diff-removed-emphasis diff-removed-gutter",
    }
    tokens = {f"--{name}": t[key] for key, names in groups.items() for name in names.split()}
    # Orca drops a button color whose text has less contrast than 4.5, as white on the blue of Vitro
    while contrast(t["on"], tokens["--primary"]) < 4.5:
        tokens["--primary"] = tokens["--sidebar-primary"] = mix(tokens["--primary"], "#000000", 0.97)
    return {"schemaVersion": 1, "base": mode, "tokens": tokens, "tokenColors": scopes(t)}


def orca_terminal(mode):
    t = theme(mode, "Blue")
    colors = dict(background=t["view"], foreground=t["text"], cursor=t["accent"], cursorAccent=t["on"],
                  selectionBackground=t["select"], selectionForeground=t["text"])
    colors |= dict(zip(ANSI, t["ansi"])) | {"bright" + n.title(): c for n, c in zip(ANSI, t["bright"])}
    return {"schemaVersion": 1, "mode": mode, "terminal": colors}


def orca_manifest():
    def title(accent, mode):
        return f"Vitro {mode.title()}" + ("" if accent == "Blue" else f" {accent}")
    return {
        "manifestVersion": 2, "id": "vitro-themes", "name": "Vitro", "version": VERSION,
        "description": "The dark and light glass of Vitro, in blue, Claude orange, purple, green and graphite.",
        "license": "GPL-3.0-or-later", "repository": "https://github.com/jvwaldrich0/vitro-themes",
        "engines": {"orca": ">=1.4.246"}, "execution": "data",
        "contributes": {
            "themes": [{"id": f"vitro-{m}-{a.lower()}", "title": title(a, m), "path": f"orca/{m}-{a.lower()}.json"}
                       for a in ACCENTS for m in MODES],
            "terminalThemes": [{"id": f"vitro-{m}", "title": f"Vitro {m.title()}", "path": f"orca/terminal-{m}.json"}
                               for m in MODES]}}


def vscode(mode):
    t = theme(mode, "Blue")
    clear = "#00000000"
    groups = {
        "view": "editor.background editorGutter.background tab.activeBackground breadcrumb.background terminal.background "
                "panel.background input.background dropdown.background checkbox.background peekViewEditor.background "
                "notebook.editorBackground editorPane.background",
        "window": "sideBar.background activityBar.background titleBar.activeBackground titleBar.inactiveBackground "
                  "statusBar.background statusBar.noFolderBackground statusBar.debuggingBackground "
                  "editorGroupHeader.tabsBackground tab.inactiveBackground sideBarSectionHeader.background "
                  "editorGroupHeader.noTabsBackground peekViewResult.background peekViewTitle.background "
                  "commandCenter.background",
        "raised": "editorWidget.background editorSuggestWidget.background editorHoverWidget.background menu.background "
                  "quickInput.background notifications.background dropdown.listBackground notificationCenterHeader.background "
                  "debugToolBar.background",
        "button": "button.secondaryBackground keybindingLabel.background",
        "hover": "list.hoverBackground tab.hoverBackground toolbar.hoverBackground statusBarItem.hoverBackground "
                 "button.secondaryHoverBackground commandCenter.activeBackground",
        "active": "list.inactiveSelectionBackground",
        "line": "editor.lineHighlightBackground textCodeBlock.background textBlockQuote.background",
        "select": "editor.selectionBackground terminal.selectionBackground",
        "border": "sideBar.border activityBar.border titleBar.border statusBar.border editorGroup.border "
                  "editorGroupHeader.tabsBorder tab.border panel.border input.border dropdown.border checkbox.border "
                  "editorWidget.border editorSuggestWidget.border editorHoverWidget.border menu.border "
                  "menu.separatorBackground notifications.border widget.border editorIndentGuide.background1 "
                  "editorRuler.foreground commandCenter.border keybindingLabel.border button.border "
                  "sideBarSectionHeader.border notificationCenter.border notificationToast.border "
                  "editorWhitespace.foreground tree.indentGuidesStroke",
        "text": "foreground editor.foreground editorWidget.foreground tab.activeForeground titleBar.activeForeground "
                "activityBar.foreground sideBarTitle.foreground input.foreground dropdown.foreground terminal.foreground "
                "menu.foreground quickInput.foreground list.hoverForeground list.inactiveSelectionForeground "
                "editorLineNumber.activeForeground button.secondaryForeground panelTitle.activeForeground "
                "breadcrumb.focusForeground editorHoverWidget.foreground notifications.foreground "
                "editorSuggestWidget.foreground keybindingLabel.foreground peekViewTitleLabel.foreground "
                "statusBar.debuggingForeground commandCenter.activeForeground checkbox.foreground",
        "soft": "sideBar.foreground sideBarSectionHeader.foreground icon.foreground commandCenter.foreground",
        "muted": "descriptionForeground tab.inactiveForeground titleBar.inactiveForeground activityBar.inactiveForeground "
                 "statusBar.foreground breadcrumb.foreground panelTitle.inactiveForeground input.placeholderForeground "
                 "disabledForeground editorCodeLens.foreground editorInlayHint.foreground "
                 "peekViewTitleDescription.foreground",
        "faint": "editorLineNumber.foreground gitDecoration.ignoredResourceForeground editorIndentGuide.activeBackground1",
        "accent": "focusBorder button.background badge.background activityBarBadge.background progressBar.background "
                  "activityBar.activeBorder tab.activeBorderTop panelTitle.activeBorder list.activeSelectionBackground "
                  "editorSuggestWidget.selectedBackground menu.selectionBackground quickInputList.focusBackground "
                  "statusBarItem.remoteBackground editorCursor.foreground terminalCursor.foreground sash.hoverBorder "
                  "inputOption.activeBorder peekView.border",
        "on": "button.foreground badge.foreground activityBarBadge.foreground list.activeSelectionForeground "
              "editorSuggestWidget.selectedForeground menu.selectionForeground quickInputList.focusForeground "
              "statusBarItem.remoteForeground list.activeSelectionIconForeground "
              "editorSuggestWidget.selectedIconForeground quickInputList.focusIconForeground "
              "editorSuggestWidget.focusHighlightForeground list.focusHighlightForeground",
        "link": "textLink.foreground textLink.activeForeground list.highlightForeground "
                "editorSuggestWidget.highlightForeground textPreformat.foreground pickerGroup.foreground "
                "notificationLink.foreground editorLink.activeForeground inputOption.activeForeground",
        "red": "errorForeground editorError.foreground gitDecoration.deletedResourceForeground "
               "editorGutter.deletedBackground list.errorForeground testing.iconFailed notificationsErrorIcon.foreground",
        "yellow": "editorWarning.foreground gitDecoration.modifiedResourceForeground editorGutter.modifiedBackground "
                  "list.warningForeground notificationsWarningIcon.foreground gitDecoration.stageModifiedResourceForeground",
        "green": "gitDecoration.addedResourceForeground gitDecoration.untrackedResourceForeground "
                 "editorGutter.addedBackground testing.iconPassed",
        "cyan": "gitDecoration.renamedResourceForeground",
        "blue": "editorInfo.foreground notificationsInfoIcon.foreground",
        "purple": "gitDecoration.conflictingResourceForeground",
    }
    colors = {name: t[key] for key, names in groups.items() for name in names.split()}
    for i, name in enumerate(ANSI):
        colors[f"terminal.ansi{name.title()}"] = t["ansi"][i]
        colors[f"terminal.ansiBright{name.title()}"] = t["bright"][i]
    colors |= {f"editorBracketHighlight.foreground{i}": t[c] for i, c in enumerate(("blue", "purple", "yellow", "cyan", "green", "red"), 1)}
    # these are drawn over text or other colors, so they need to let them through
    colors |= {
        "button.hoverBackground": mix(t["on"], t["accent"], 0.12),
        "editor.inactiveSelectionBackground": t["accent"] + "33", "editor.selectionHighlightBackground": t["accent"] + "33",
        "editor.wordHighlightBackground": t["accent"] + "2a", "editor.wordHighlightStrongBackground": t["accent"] + "40",
        "editor.findMatchBackground": t["yellow"] + "77", "editor.findMatchHighlightBackground": t["yellow"] + "38",
        "editorBracketMatch.background": t["accent"] + "33", "editorBracketMatch.border": clear,
        "editorInlayHint.background": clear, "tab.activeBorder": clear, "list.focusOutline": clear,
        "inputOption.activeBackground": t["accent"] + "33", "list.dropBackground": t["accent"] + "33",
        "editorGroup.dropBackground": t["accent"] + "26", "peekViewResult.selectionBackground": t["accent"] + "40",
        "peekViewResult.selectionForeground": t["text"], "peekViewResult.matchHighlightBackground": t["yellow"] + "38",
        "peekViewEditor.matchHighlightBackground": t["yellow"] + "38",
        "diffEditor.insertedTextBackground": t["green"] + "30", "diffEditor.removedTextBackground": t["red"] + "30",
        "diffEditor.insertedLineBackground": t["green"] + "1c", "diffEditor.removedLineBackground": t["red"] + "1c",
        "scrollbarSlider.background": t["faint"] + "40", "scrollbarSlider.hoverBackground": t["faint"] + "70",
        "scrollbarSlider.activeBackground": t["faint"] + "90", "scrollbar.shadow": clear,
        "widget.shadow": "#00000040" if mode == "dark" else "#00000022",
        "selection.background": t["accent"] + "55",
    }
    return {"$schema": "vscode://schemas/color-theme", "name": f"Vitro {mode.title()}", "type": mode,
            "semanticHighlighting": True, "colors": dict(sorted(colors.items())), "tokenColors": scopes(t),
            "semanticTokenColors": {"parameter": t["text"], "property": t["text"], "variable.readonly": t["text"],
                                    "enumMember": t["yellow"], "namespace": t["cyan"], "function": t["blue"],
                                    "method": t["blue"], "class": t["cyan"], "type": t["cyan"], "interface": t["cyan"]}}


def vscode_package():
    return {"name": "vitro-themes", "displayName": "Vitro", "version": VERSION, "publisher": "jvwaldrich0",
            "description": "The dark and light glass of Vitro, for VSCode", "license": "GPL-3.0-or-later",
            "repository": {"type": "git", "url": "https://github.com/jvwaldrich0/vitro-themes"},
            "engines": {"vscode": "^1.80.0"}, "categories": ["Themes"],
            "contributes": {"themes": [{"label": f"Vitro {m.title()}", "uiTheme": "vs-dark" if m == "dark" else "vs",
                                        "path": f"./themes/vitro-{m}.json"} for m in MODES]}}


def vsix(target):
    package = vscode_package()
    manifest = f"""<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
<Metadata><Identity Language="en-US" Id="{package['name']}" Version="{VERSION}" Publisher="{package['publisher']}"/>
<DisplayName>{package['displayName']}</DisplayName><Description xml:space="preserve">{package['description']}</Description>
<Categories>Themes</Categories><Properties><Property Id="Microsoft.VisualStudio.Code.Engine" Value="{package['engines']['vscode']}"/></Properties></Metadata>
<Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation><Dependencies/>
<Assets><Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/></Assets>
</PackageManifest>"""
    types = ('<?xml version="1.0" encoding="utf-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension=".json" ContentType="application/json"/>'
             '<Default Extension=".vsixmanifest" ContentType="text/xml"/></Types>')
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as pack:
        pack.writestr("[Content_Types].xml", types)
        pack.writestr("extension.vsixmanifest", manifest)
        for path in sorted((ROOT / "vscode").rglob("*.json")):
            pack.write(path, "extension/" + str(path.relative_to(ROOT / "vscode")))


def zed(mode):
    t = theme(mode, "Blue")
    clear = "#00000000"
    groups = {
        "view": "editor.background editor.gutter.background editor.subheader.background tab.active_background "
                "toolbar.background terminal.background",
        "window": "background surface.background title_bar.background title_bar.inactive_background status_bar.background "
                  "tab_bar.background tab.inactive_background panel.background",
        "raised": "elevated_surface.background",
        "button": "element.background element.disabled",
        "hover": "element.hover ghost_element.hover",
        "active": "element.active element.selected ghost_element.active ghost_element.selected",
        "line": "editor.active_line.background editor.highlighted_line.background",
        "border": "border border.variant border.disabled editor.wrap_guide editor.indent_guide pane_group.border "
                  "panel.indent_guide scrollbar.track.border",
        "accent": "border.focused border.selected panel.focused_border editor.active_wrap_guide panel.indent_guide_active",
        "text": "text icon editor.foreground editor.active_line_number terminal.foreground terminal.bright_foreground",
        "muted": "text.muted icon.muted text.placeholder icon.placeholder hint hidden predictive",
        "faint": "text.disabled icon.disabled editor.line_number editor.invisible editor.indent_guide_active ignored unreachable "
                 "terminal.dim_foreground",
        "link": "text.accent icon.accent link_text.hover",
        "red": "error deleted version_control.deleted", "green": "success created version_control.added",
        "yellow": "warning modified version_control.modified", "blue": "info", "cyan": "renamed", "purple": "conflict",
        "removed": "error.background deleted.background", "added": "success.background created.background",
    }
    style = {name: t[key] for key, names in groups.items() for name in names.split()}
    for i, name in enumerate(ANSI):
        style[f"terminal.ansi.{name}"] = style[f"terminal.ansi.dim_{name}"] = t["ansi"][i]
        style[f"terminal.ansi.bright_{name}"] = t["bright"][i]
    for name, color in dict(warning="yellow", modified="yellow", info="blue", hint="blue", renamed="cyan", conflict="purple",
                            hidden="faint", ignored="faint", predictive="faint", unreachable="faint").items():
        style[f"{name}.background"] = mix(t[color], t["view"], 0.14)
    for name in "error success warning info hint created deleted modified renamed conflict hidden ignored predictive unreachable".split():
        style[f"{name}.border"] = t["border"]
    style |= {
        "border.transparent": clear, "ghost_element.background": clear, "ghost_element.disabled": clear,
        "scrollbar.track.background": clear, "scrollbar.thumb.border": clear,
        "scrollbar.thumb.background": t["faint"] + "50", "scrollbar.thumb.hover_background": t["faint"] + "80",
        "drop_target.background": t["accent"] + "33", "search.match_background": t["yellow"] + "55",
        "editor.document_highlight.read_background": t["accent"] + "2a",
        "editor.document_highlight.write_background": t["accent"] + "40",
        "editor.document_highlight.bracket_background": t["accent"] + "40",
        "players": [{"cursor": t[c], "background": t[c], "selection": t[c] + "40"}
                    for c in ("accent", "purple", "green", "yellow", "cyan", "red")],
    }
    syntax = {
        "faint": "comment comment.doc", "purple": "keyword preproc variable.special", "green": "string text.literal",
        "cyan": "type constructor enum namespace string.regex string.escape string.special",
        "yellow": "number boolean constant attribute variant string.special.symbol", "blue": "function title label",
        "red": "tag", "text": "variable property primary embedded emphasis emphasis.strong",
        "muted": "operator punctuation punctuation.bracket punctuation.delimiter punctuation.list_marker punctuation.special hint predictive",
        "link": "link_text link_uri",
    }
    style["syntax"] = {name: {"color": t[key]} for key, names in syntax.items() for name in names.split()}
    for name in ("comment", "comment.doc", "emphasis", "predictive"):
        style["syntax"][name]["font_style"] = "italic"
    for name in ("title", "emphasis.strong"):
        style["syntax"][name]["font_weight"] = 700
    # JSON and YAML keys are properties too: blue keeps them apart from their values
    style["syntax"]["property"]["color"] = t["blue"]
    return {"name": f"Vitro {mode.title()}", "appearance": mode, "style": style}


def konsole(mode):
    t = theme(mode, "Blue")
    text = (f"# SPDX-License-Identifier: GPL-3.0-or-later\n[General]\nDescription=Vitro {mode.title()} Glass\n"
            f"Opacity={0.82 if mode == 'dark' else 0.88}\nBlur=true\nWallpaper=\n")
    sections = {"Background": t["view"], "BackgroundIntense": t["view"], "BackgroundFaint": t["view"],
                "Foreground": t["text"], "ForegroundIntense": t["text"], "ForegroundFaint": t["muted"]}
    for i in range(8):
        sections |= {f"Color{i}": t["ansi"][i], f"Color{i}Intense": t["bright"][i], f"Color{i}Faint": t["ansi"][i]}
    return text + "".join(f"\n[{name}]\nColor={','.join(map(str, rgb(color)))}\n" for name, color in sections.items())


def warp(mode, accent):
    t = theme(mode, accent)
    names = "black red green yellow blue magenta cyan white".split()
    rows = [f'name: "{warp_name(mode, accent)}"', *(f'{key}: "{t[color]}"' for key, color in
            {"accent": "accent", "cursor": "accent", "background": "view", "foreground": "text"}.items()),
            f"details: {'darker' if mode == 'dark' else 'lighter'}", "terminal_colors:"]
    for key, group in {"normal": "ansi", "bright": "bright"}.items():
        rows += [f"  {key}:", *(f'    {name}: "{color}"' for name, color in zip(names, t[group]))]
    return "\n".join(rows) + "\n"


def warp_name(mode, accent):
    return f"Vitro {'' if accent == 'Blue' else accent + ' '}{mode.title()}"


def qbittorrent():
    # No Palette.*: qBittorrent would then take its own light palette for a light desktop, and never go dark
    states = {
        "blue": "Downloading ForcedDownloading DownloadingMetadata ForcedDownloadingMetadata", "green": "Uploading ForcedUploading",
        "muted": "StalledDownloading StalledUploading StoppedDownloading QueuedDownloading QueuedUploading",
        "purple": "StoppedUploading", "cyan": "CheckingDownloading CheckingUploading CheckingResumeData Moving",
        "red": "Error MissingFiles"}
    log = {"Log.TimeStamp": "muted", "Log.Normal": "text", "Log.Info": "blue", "Log.Warning": "yellow", "Log.Critical": "red",
           "Log.BannedPeer": "red", "RSS.ReadArticle": "muted", "RSS.UnreadArticle": "link"}
    config = {}
    for mode in MODES:
        t = theme(mode, "Blue")
        # qBittorrent takes the light mode from "colors" and "icons/", and only the dark one has its own names
        config["colors.dark" if mode == "dark" else "colors"] = (
            {f"TransferList.{n}": t[k] for k, names in states.items() for n in names.split()}
            | {n: t[k] for n, k in log.items()})
    return config


def qbittorrent_icon(svg, mode):
    t = theme(mode, "Blue")
    old = {"blue": "1e90ff 4169e1 6495ed", "green": "008000 32cd32 3cb371", "red": "ff0000 f00", "yellow": "ff8c00 cd853f",
           "muted": "808080 9aa0a6", "purple": "8250df", "cyan": "008080"}
    for key, colors in old.items():
        svg = re.sub("#(" + "|".join(colors.split()) + r")\b", t[key], svg, flags=re.IGNORECASE)
    return svg


def obsidian():
    css = "/* SPDX-License-Identifier: GPL-3.0-or-later\n * Written by build.py: change src/obsidian.css or the palette. */\n"
    for mode in MODES:
        t = theme(mode, "Blue")
        css += f".theme-{mode} {{\n" + "".join(f"  --vitro-{k}: {t[k]};\n" for k in t if isinstance(t[k], str))
        # the accent chosen in Settings, Appearance wins over this one
        hue, light, full = colorsys.rgb_to_hls(*(c / 255 for c in rgb(t["accent"])))
        end, step, limit = ("max", 1, 99) if mode == "dark" else ("min", -1, 1)
        shade = int(colorsys.rgb_to_hls(*(c / 255 for c in rgb(t["link"])))[1] * 100)
        while shade != limit and min(contrast("#" + "".join(f"{round(c * 255):02x}" for c in colorsys.hls_to_rgb(hue, shade / 100, full)), t[ground])
                                     for ground in ("view", "window", "raised")) < 4.4:
            shade += step
        css += (f"  --accent-h: {round(hue * 360)};\n  --accent-s: {round(full * 100)}%;\n  --accent-l: {round(light * 100)}%;\n"
                f"  --text-accent: hsl(var(--accent-h), var(--accent-s), {end}(var(--accent-l), {shade}%));\n}}\n")
    return css + "\n" + (ROOT / "src/obsidian.css").read_text()


def opencode(accent):
    """One theme with both modes. OpenCode has two generations of colors, and draws with both."""
    def variant(mode):
        t = theme(mode, accent)
        current = {
            "view": "background-bg-base",
            "window": "background-bg-deep",
            "raised": "background-bg-layer-01 background-bg-button-neutral",
            "alt": "background-bg-layer-02 illustration-illustration-layer-01",
            "button": "background-bg-layer-03 illustration-illustration-layer-02",
            "border": "background-bg-layer-04 illustration-illustration-layer-03 border-border-base border-border-muted",
            "line": "background-bg-code-path",
            "text": "text-text-base border-border-inverse",
            "soft": "icon-icon-base", "muted": "text-text-muted icon-icon-muted",
            "faint": "text-text-faint icon-icon-faint border-border-strong",
            "accent": "background-bg-contrast background-bg-accent background-bg-inverse background-bg-icon-button-contrast "
                      "border-border-focus",
            "on": "text-text-contrast text-text-inverse icon-icon-contrast icon-icon-inverse",
            "link": "text-text-accent text-text-accent-hover text-text-code-accent text-text-code-path icon-icon-accent "
                    "icon-icon-accent-hover",
            "blue": "agent-build-solid state-fg-info", "purple": "agent-plan-solid", "cyan": "agent-explore-solid",
            "green": "agent-review-solid state-fg-success", "yellow": "agent-writer-solid state-fg-warning",
            "red": "state-fg-danger", "added": "state-bg-success", "added2": "state-border-success",
            "removed": "state-bg-danger", "removed2": "state-border-danger",
        }
        older = {
            "text": "text-stronger text-strong text-base syntax-variable", "muted": "text-weak syntax-punctuation syntax-operator",
            "window": "background-stronger", "raised": "surface-raised-stronger-non-alpha", "hover": "surface-raised-base-hover",
            "faint": "icon-weak-base syntax-comment", "link": "icon-interactive-base",
            "purple": "syntax-keyword", "blue": "syntax-property syntax-primitive syntax-info", "cyan": "syntax-type syntax-regexp",
            "yellow": "icon-warning-base syntax-constant", "green": "syntax-string syntax-diff-add",
            "red": "syntax-diff-delete",
        }
        def named(groups):
            return {name: t[key] for key, names in groups.items() for name in names.split()}
        colors = named(current) | {
            "overlay-simple-overlay-hover": t["text"] + "0f", "overlay-simple-overlay-pressed": t["text"] + "1a",
            "state-bg-info": mix(t["blue"], t["view"], 0.14), "state-border-info": mix(t["blue"], t["view"], 0.28),
            "state-bg-warning": mix(t["yellow"], t["view"], 0.14), "state-border-warning": mix(t["yellow"], t["view"], 0.28)}
        return {"palette": {"neutral": t["view"], "ink": t["text"], "primary": t["accent"], "accent": t["link"],
                            "interactive": t["link"], "success": t["green"], "warning": t["yellow"], "error": t["red"],
                            "info": t["blue"]},
                # icon-base is only for the submenu arrows and, at 16%, the big wordmark of an empty session: keep it faint
                "overrides": named(older) | {"icon-base": t["view" if mode == "dark" else "border"]}, "v2Overrides": colors}
    blue = accent == "Blue"
    return {"$schema": "https://opencode.ai/desktop-theme.json", "id": "vitro" if blue else f"vitro-{accent.lower()}",
            "name": "Vitro" if blue else f"Vitro {accent}", "light": variant("light"), "dark": variant("dark")}


# The colors that craft/gridcraft.patch leaves as GridCraft has them: orange, purple, teal and slate icons; references and code; the bars with a notice
GRIDCRAFT = {"light": {"icons": ["#c8601a", "#8350c8", "#13808a", "#5a6b7d"], "notices": ["#fff4ce", "#eaf2fb"],
                       "fields": ["#2e6fd8", "#d03c3c", "#7a4fc9", "#23803d", "#b5531a", "#16798a", "#b83b8e", "#77681a",
                                  "#0b57b3", "#a3361b", "#157a5a", "#6b7280", "#7b3fb5"]},
             "dark": {"icons": ["#f0965a", "#b394ee", "#4cc7cf", "#a9b6c4"], "notices": ["#4a3f1e", "#243344"],
                      "fields": ["#6fa3f5", "#f27c7c", "#b394ee", "#6ccb85", "#f0a061", "#5cc9da", "#e77fc4", "#d4c25a",
                                 "#6faeff", "#f09a7a", "#7fd1a8", "#9aa3ae", "#c69bf2"]}}


def craft(accent):
    """One theme with both modes, in the format of the Craft suite: PdfCraft reads it, and what isn't here is derived there."""
    def pins(mode):
        t = theme(mode, accent)
        dark = mode == "dark"
        pressed = mix(t["text"], t["window"], 0.1)
        away = "#000000" if t["on"].lower() == "#ffffff" else "#ffffff"  # under the pointer, a button never comes closer to its text
        colors = {"surface.background": t["view" if dark else "window"], "surface.canvas": t["view" if dark else "alt"],
                  "surface.chrome": t["window"], "surface.panel": t["window"], "surface.raised": t["raised"],
                  "surface.sunken": t["view"],
                  "text.normal": t["text"], "text.muted": t["soft"], "text.faint": t["muted"],
                  "line.border": t["border"], "line.divider": t["hover"] if dark else t["border"],
                  "line.focus": t["accent"] if contrast(t["accent"], t["window"]) >= 3 else t["link"],
                  "accent.solid": t["accent"], "accent.hover": mix(away, t["accent"], 0.08), "accent.pressed": mix(away, t["accent"], 0.16),
                  "accent.strong": t["accent"], "accent.text": t["link"], "accent.soft": t["active"],
                  "text.on_accent": t["on"], "text.on_strong": t["on"],
                  "state.hover": t["hover"], "state.pressed": pressed, "state.selected": t["active"],
                  "state.selected_hover": mix(t["accent"], t["window"], 0.32)}
        for status, color in {"good": "green", "warn": "yellow", "bad": "red", "info": "blue"}.items():
            colors[f"status.{status}.fg"] = t[color]
        for name in ("text.normal", "text.muted", "text.faint", "accent.text"):
            for ground in ("background", "panel", "raised", "sunken") + (("canvas",) if name != "accent.text" else ()):
                assert contrast(colors[name], colors[f"surface.{ground}"]) >= 4.5, (mode, accent, name, ground)
        for ground in ("state.hover", "state.pressed", "state.selected", "state.selected_hover"):
            assert contrast(t["text"], colors[ground]) >= 4.5 and contrast(t["soft"], colors[ground]) >= 4.5, (mode, accent, ground)
        assert contrast(t["muted"], pressed) >= 4.5 and contrast(colors["line.focus"], t["window"]) >= 3, (mode, accent)
        # DeckCraft's own shades, the shares of craft/deckcraft.patch: its text and icons on controls, and the soft and faint text on rows
        for name, share in {"text": 0.32, "soft": 0.12, "muted": 0.07}.items():
            assert contrast(t[name], mix(t["text"], t["raised"], share)) >= 4.5, (mode, accent, name, share)
        # GridCraft's: its links, status and own icon colors on the same rows, its own formula and code colors in the fields, the focus on its white sheet
        rows = [t["raised"], *(mix(t["text"], t["raised"], share) for share in (0.07, 0.12))]
        for color, grounds, least in ((t["link"], rows, 3), (t["link"], [t["raised"]], 4.5), (t["red"], [t["raised"], t["view"]], 4.5),
                                      *((color, rows, 3) for color in (t["green"], t["yellow"], t["red"], *GRIDCRAFT[mode]["icons"])),
                                      *((color, [t["view"]], 4.5) for color in GRIDCRAFT[mode]["fields"]),
                                      (t["text"], GRIDCRAFT[mode]["notices"], 4.5), *([] if dark else [(colors["line.focus"], ["#ffffff"], 3)])):
            for ground in grounds:
                assert contrast(color, ground) >= least, (mode, accent, "GridCraft", color, ground)
        # The yellow is also laid over what the search found in the page: the dark one of light text would hide the word.
        return {"seeds": {"neutral": t["window"], "accent": t["accent"],
                          "status": {"good": t["green"], "warn": theme("dark", accent)["yellow"], "bad": t["red"], "info": t["blue"]}}} | colors
    blue = accent == "Blue"
    light, dark = pins("light"), pins("dark")
    return {"schema": "craft-design-theme", "schema_version": 1, "id": "vitro" if blue else f"vitro-{accent.lower()}",
            "name": "Vitro" if blue else f"Vitro {accent}", "version": 1, "seeds": dark["seeds"], "light": light, "dark": dark}


def outputs():
    files = {"orca-plugin.json": orca_manifest(), "vscode/package.json": vscode_package(),
             "qbittorrent/config.json": qbittorrent(), "obsidian/Vitro/theme.css": obsidian(),
             "obsidian/Vitro/manifest.json": {"name": "Vitro", "version": VERSION, "minAppVersion": "1.5.0",
                                              "author": "jvwaldrich0", "authorUrl": "https://github.com/jvwaldrich0"},
             "zed/vitro.json": {"$schema": "https://zed.dev/schema/themes/v0.2.0.json", "name": "Vitro",
                                "author": "jvwaldrich0", "themes": [zed(m) for m in MODES]}}
    for accent in ACCENTS:
        body = opencode(accent)
        files[f"opencode/{body['id']}.json"] = body
        body = craft(accent)
        files[f"craft/{body['id']}.json"] = body
    for mode in MODES:
        files[f"orca/terminal-{mode}.json"] = orca_terminal(mode)
        files[f"vscode/themes/vitro-{mode}.json"] = vscode(mode)
        files[f"konsole/Vitro{mode.title()}Glass.colorscheme"] = konsole(mode)
        for icon in sorted((ROOT / "src/qbittorrent-icons").glob("*.svg")):
            files[f"qbittorrent/icons/{'dark/' if mode == 'dark' else ''}{icon.name}"] = qbittorrent_icon(icon.read_text(), mode)
        for accent in ACCENTS:
            files[f"orca/{mode}-{accent.lower()}.json"] = orca(mode, accent)
            files[f"warp/{warp_name(mode, accent).lower().replace(' ', '-')}.yaml"] = warp(mode, accent)
    return {name: body if isinstance(body, str) else json.dumps(body, indent=2) + "\n" for name, body in files.items()}


if __name__ == "__main__":
    if sys.argv[1:2] == ["--vsix"]:
        vsix(sys.argv[2])
    elif sys.argv[1:] == ["--check"]:
        stale = [n for n, body in outputs().items() if not (ROOT / n).exists() or (ROOT / n).read_text() != body]
        sys.exit(f"run build.py, these are old: {', '.join(stale)}" if stale else 0)
    else:
        for name, body in outputs().items():
            (ROOT / name).parent.mkdir(parents=True, exist_ok=True)
            (ROOT / name).write_text(body)
