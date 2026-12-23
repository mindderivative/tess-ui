#!/usr/bin/env python3
"""Writes the Python API reference page, `docs/api/python.md` (0.3.4, #83).

One page for every public class, function and constant, read from the code:
the names a module lists in `__all__`, a class's public methods and
properties, each with its signature and the first paragraph of its docstring.
Nothing is written by hand, so a new method can't be left out; one with no
docstring is listed by `--check`, and the test fails.

    python tools/generate_api_docs.py          # write docs/api/python.md
    python tools/generate_api_docs.py --check  # exit 1 if it is out of date, or anything has no description
"""

from __future__ import annotations

import argparse
import enum
import importlib
import inspect
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "docs" / "api" / "python.md"
THEMES = ROOT / "docs" / "themes" / "index.md"
THEME_MARKS = ("<!-- api:begin (written by tools/generate_api_docs.py) -->", "<!-- api:end -->")

#: (module, heading, one line on what it is[, the names to list, if not the module's `__all__`]), in page order.
SECTIONS = (
    ("tess_ui.app", "App", "The entry point: screens, one window, the loop.", ("App",)),
    ("tess_ui.actions", "Actions", "Named actions with a label, shortcut, enabled and checked state, and the key listener that runs them."),
    ("tess_ui.history", "Undo and redo", "An undo stack for one document: steps, groups, coalescing, a clean point and the undo and redo actions."),
    ("tess_ui.printing", "Printing and PDF export", "What a window draws as pages of a PDF (a raster for each page), the page layout and pagination as plain code, and the desktop's print dialog."),
    ("tess_ui.richtext_model", "Rich text documents", "A text with marks (bold, italic, underline, strikethrough, color, link) on ranges of it: edits that move the marks, runs and spans for a view, JSON and Markdown."),
    ("tess_ui.rich_images", "Pictures in rich text", "The picture store of a `RichEditor` (`FolderImages`), the limits on what is loaded and what the engine's text input is given."),
    ("tess_ui.forms", "Forms", "Form state for a ViewModel: fields with touched and dirty flags and errors, validators (sync and async), groups and a submit that waits for the checks."),
    ("tess_ui.settings", "Settings", "An app's preferences: typed values with defaults and change signals, kept in one TOML file."),
    ("tess_ui.notify", "Notifications", "Desktop notifications through the freedesktop.org service: `App.notify`, the handle, the notifier and its connection."),
    ("tess_ui.single_instance", "Single instance", "One running copy of an app: the lock, the socket, and the second start that hands its command line to the first."),
    ("tess_ui.tray", "Tray icon", "A tray icon (StatusNotifierItem) with a tooltip, a menu and click callbacks: `App.tray`, the handle and the menu entries."),
    ("tess_ui.portal", "Portals", "Desktop portals: the file chooser, open a URI or folder, pick a color, screenshot, and the file dialog calls that use the portal or the toolkit's own dialog."),
    ("tess_ui.inspector", "Inspector", "A read-only view of a running app's node tree: view ids, widgets, source lines, pick and damage."),
    ("tess_ui.reactive", "Reactivity", "Signals, computed values, effects and the ViewModel base class."),
    ("tess_ui.view", "Views", "A built view: a spec of nodes, reconciled and wired."),
    ("tess_ui.project", "Projects", "A project's files, found by name.", ("Project", "ProjectError")),
    ("tess_ui.theme", "Themes", "A resolved MD3 theme, read from code."),
    ("tess_ui.tokens", "Tokens", "MD3's colour, type, shape and motion tokens."),
    ("tess_ui.widgets", "Widgets", "One function per MD3 widget, called against a window."),
    ("tess_ui.controls", "Controls", "MD3's stateful controls."),
    ("tess_ui.overlays", "Overlays", "Dialogs, menus, snackbars, tooltips, sheets, drawers."),
    ("tess_ui.file_dialog", "File dialog", "Opening the file dialog from Python and hearing the paths.", ("FileDialogRequest",)),
    ("tess_ui.file_browser", "File browser", "The file dialog's state and rules, with no window.", ("FileBrowser", "Filter", "read_filters")),
    ("tess_ui.filesystem", "File system", "The disk as the file dialog sees it, which a test can swap.", ("FileSystem", "LocalFileSystem", "FileSystemError", "Entry", "default", "use")),
    ("tess_ui.icon_controls", "Icon browser", "The icon picker's list, search and cursor, with no window.", ("IconBrowser", "IconEntry")),
    ("tess_ui.font_families", "Font families", "The installed font families the font list shows, and the provider that can be swapped.", ("families", "refresh", "use", "parse", "default_provider", "FontListError")),
    ("tess_ui.font_controls", "Font browser", "The font list's search and cursor, with no window.", ("FontBrowser",)),
    ("tess_ui.key_chords", "Key chords", "Key chords as text, `Ctrl+Alt+Shift+Meta+Key`.", ("normalise", "from_event", "canonical_key", "is_modifier_key", "modifier_of", "MODIFIERS")),
    ("tess_ui.list_controls", "List editor", "The list editor's items and edits, with no window.", ("ListModel", "choices_of", "KINDS")),
    ("tess_ui.combobox_controls", "Combo box", "The combo box's options, text, list and keys, with no window.", ("ComboboxModel",)),
    ("tess_ui.charts", "Charts", "The core of the charts, with no window: nice ticks, scales, the geometry of lines, areas, bars and gauges, decimation, descriptions and the series palette.", ("nice_ticks", "format_tick", "time_ticks", "Scale", "PlotArea", "ChartGeometry", "Bar", "Gauge", "decimate", "gap_runs", "describe", "palette", "series_style")),
    ("tess_ui.palette", "Command palette", "The command palette's commands, matching, ranking, rows and keys, with no window.", ("PaletteModel", "prepare", "geometry", "announcement")),
    ("tess_ui.code_editor", "Code editor", "The code editor's syntax: the colors and the foldable blocks of a text, with no window.", ("look", "spans", "fold_ranges", "clean", "REST_MS", "LANGUAGES")),
    ("tess_ui.daterange", "Date range picker", "The date range picker's selection, limits, keys, calendar cells and typed checks, with no window.", ("RangeModel", "validate", "sizes", "panel_count", "preset_range", "prepare_presets")),
    ("tess_ui.token_controls", "Token list", "The token button's tokens, search and cursor, with no window.", ("TokenList", "rows_of")),
    ("tess_ui.docking", "Docking", "Panels the user can drag between zones."),
    ("tess_ui.interaction", "Interaction", "State layer, ripple and focus ring."),
    ("tess_ui.a11y", "Accessibility", "What a node tells assistive technology."),
    ("tess_ui.binding", "Bindings", "The `{{ expression }}` language."),
    ("tess_ui.fonts", "Fonts", "Registering font files.", ("register_font",)),
    ("tess_ui.icons", "Icons", "The built-in icon set."),
    ("tess_ui.i18n", "Translation", "`T(...)`, gettext catalogs and the locale: the words of a view in the language of the user.", ("Translator", "translate", "set_locale", "resolve_locale", "T")),
    ("tess_ui.i18n_tools", "Translator tools", "Collect the words of a project into a template, start and merge a language's `.po`, check it and compile it to a `.mo`: `python -m tess_ui.i18n`.", ("extract", "parse_po", "dump_po", "init", "update", "check", "compile_catalog")),
    ("tess_ui.log", "Logging", "Tesserae's log format."),
    ("tess_ui.spec", "Spec loading", "Reading, expanding and watching view files."),
)

def _paragraph(doc: str | None, sentences: int = 1) -> str:
    """The first `sentences` sentences of a docstring's first paragraph, on one line."""
    if not doc:
        return ""
    first = re.sub(r"\s+", " ", inspect.cleandoc(doc).split("\n\n", 1)[0]).strip()
    cut, found = 0, 0
    for match in re.finditer(r"(?<!e\.g)(?<!i\.e)(?<!etc)\. (?=[A-Z`(\"])", first):
        found += 1
        cut = match.start() + 1
        if found == sentences:
            return first[:cut]
    return first


def _annotation(note: Any) -> str:
    text = note if isinstance(note, str) else getattr(note, "__name__", None) or str(note)
    return re.sub(r"\btesserae\.[\w.]*\.(\w+)", r"\1", text).replace("typing.", "")


def _default(value: Any) -> str:
    """A default as source reads it: a lambda or function by its name, a set in order."""
    if hasattr(value, "write") and hasattr(value, "flush"):  # a stream, as the signature's `sys.stderr`
        return "sys.stderr"
    if callable(value) and getattr(value, "__name__", None):
        return "<lambda>" if value.__name__ == "<lambda>" else value.__name__
    if isinstance(value, (set, frozenset)):
        return "{" + ", ".join(sorted(map(repr, value))) + "}"
    return repr(value)


def _signature(obj: Any, name: str) -> str:
    """`name(param: annotation = default, ...) -> annotation`, annotations as written."""
    try:
        sig = inspect.signature(obj)
    except (TypeError, ValueError):
        return name
    parts, star = [], False
    for param in sig.parameters.values():
        text = param.name
        if param.kind is param.VAR_POSITIONAL:
            text, star = "*" + text, True
        elif param.kind is param.VAR_KEYWORD:
            text = "**" + text
        elif param.kind is param.KEYWORD_ONLY and not star:
            parts.append("*")
            star = True
        if param.annotation is not param.empty:
            text += f": {_annotation(param.annotation)}"
        if param.default is not param.empty:
            text += f" = {_default(param.default)}"
        parts.append(text)
    out = f"{name}({', '.join(parts)})"
    if sig.return_annotation is not sig.empty:
        out += f" -> {_annotation(sig.return_annotation)}"
    return out


def _wrap(signature: str) -> str:
    """A long signature, one parameter to a line."""
    if len(signature) <= 88:
        return signature
    head, _, rest = signature.partition("(")
    body, _, tail = rest.rpartition(")")
    parts, depth, current = [], 0, ""
    for char in body:
        depth += char in "([{"
        depth -= char in ")]}"
        if char == "," and depth == 0:
            parts.append(current.strip())
            current = ""
        else:
            current += char
    if current.strip():
        parts.append(current.strip())
    return f"{head}(\n" + ",\n".join("    " + part for part in parts) + f"\n){tail}"


def _own(cls: type) -> bool:
    return cls.__module__.split(".")[0] == "tess_ui"


def _public_members(cls: type) -> list[tuple[str, Any]]:
    """The public methods and properties `cls` itself defines; a base's are listed under the base."""
    return sorted((name, value) for name, value in vars(cls).items() if not name.startswith("_"))


def _kind(value: Any) -> str:
    if isinstance(value, property):
        return "property"
    if callable(_func_of(value)):
        return "method"
    return "attribute"


def _func_of(value: Any) -> Any:
    return value.__func__ if isinstance(value, (classmethod, staticmethod)) else value


def _describe_class(cls: type, qualname: str, missing: list[str]) -> list[str]:
    bases = [base.__name__ for base in cls.__bases__ if base is not object and _own(base)]
    desc = _paragraph(cls.__doc__, 2)
    if not desc:
        missing.append(qualname)
    sig = _wrap(_signature(cls, cls.__name__))
    out = [f"### `{cls.__name__}`", "", "```python", f"class {sig}" + (f"  # extends {', '.join(bases)}" if bases else ""), "```", ""]
    if desc:
        out += [desc, ""]
    if bases:
        out += [f"Also has everything {' and '.join(f'`{b}`' for b in bases)} has.", ""]
    if issubclass(cls, enum.Enum):
        out += ["| Member | Value |", "| --- | --- |"] + [f"| `{m.name}` | `{m.value!r}` |" for m in cls] + [""]
    rows = []
    for name, value in _public_members(cls):
        kind = _kind(value)
        if kind == "attribute":
            continue
        func = _func_of(value)
        doc = _paragraph(inspect.getdoc(getattr(cls, name)) if kind != "property" else inspect.getdoc(value))
        if not doc:
            missing.append(f"{qualname}.{name}")
        if kind == "property":
            sig = name
        else:
            sig = _signature(func, name)
            for lead in ("self", "cls"):
                sig = sig.replace(f"({lead}, ", "(").replace(f"({lead})", "()")
        rows.append((kind, sig, doc))
    for kind, sig, doc in rows:
        out.append(f"- `{sig}`" + (" *(property)*" if kind == "property" else "") + f": {doc}")
    return out + ([""] if rows else [])


def _describe_function(fn: Any, name: str, qualname: str, missing: list[str]) -> list[str]:
    desc = _paragraph(fn.__doc__, 2)
    if not desc:
        missing.append(qualname)
    return [f"### `{name}`", "", "```python", _wrap(_signature(fn, name)), "```", ""] + ([desc, ""] if desc else [])


def _describe_constant(value: Any, name: str) -> str:
    shown = _default(value)
    if len(shown) > 90:
        shown = f"{type(value).__name__} of {len(value)}" if hasattr(value, "__len__") else type(value).__name__
    return f"- `{name}` = `{shown}`"


def render() -> tuple[str, list[str]]:
    missing: list[str] = []
    out = ["# Python API Reference", "",
           "Every public class, function and constant, with its signature and what it does. "
           "This page is written from the code by `tools/generate_api_docs.py`, so it can't fall behind it.", ""]
    contents = ["## Contents", ""]
    body: list[str] = []
    seen: set[int] = set()
    for module_name, heading, blurb, *only in SECTIONS:
        module = importlib.import_module(module_name)
        names = list(only[0]) if only else list(getattr(module, "__all__", ()))
        classes, functions, constants = [], [], []
        for name in names:
            value = getattr(module, name)
            if inspect.ismodule(value):
                continue
            if inspect.isclass(value) or callable(value):
                if id(value) in seen:
                    continue
                seen.add(id(value))
                (classes if inspect.isclass(value) else functions).append((name, value))
            else:
                constants.append((name, value))
        if not (classes or functions or constants):
            continue
        anchor = re.sub(r"[^a-z0-9 -]", "", heading.lower()).replace(" ", "-")
        contents.append(f"- [{heading}](#{anchor}): {blurb}")
        body += [f"## {heading}", "", f"`{module_name}`: {blurb}", ""]
        for name, cls in classes:
            body += _describe_class(cls, f"{module_name}.{name}", missing)
        for name, fn in functions:
            body += _describe_function(fn, name, f"{module_name}.{name}", missing)
        if constants:
            body += ["**Constants**", ""] + [_describe_constant(v, n) for n, v in constants] + [""]
    return "\n".join(out + contents + [""] + body).rstrip() + "\n", missing


def _members(cls: type, names: tuple[str, ...], missing: list[str]) -> list[str]:
    """Bullets for the named members of `cls`, found where the class or a base defines them."""
    out = []
    for name in names:
        value = next(vars(k)[name] for k in cls.__mro__ if name in vars(k))
        kind = _kind(value)
        doc = _paragraph(inspect.getdoc(getattr(cls, name)) if kind != "property" else inspect.getdoc(value))
        if not doc:
            missing.append(f"{cls.__name__}.{name}")
        sig = name if kind == "property" else _signature(_func_of(value), name)
        for lead in ("self", "cls"):
            sig = sig.replace(f"({lead}, ", "(").replace(f"({lead})", "()")
        out.append(f"- `{cls.__name__}.{sig}`" + (" *(property)*" if kind == "property" else "") + f": {doc}")
    return out


def theme_block() -> tuple[str, list[str]]:
    """The theme API, for the end of the Themes page: what reads and changes a theme."""
    from tess_ui import fonts, tokens
    from tess_ui.app import App
    from tess_ui.spec import load_stylesheet, load_theme
    from tess_ui.theme import Theme
    from tess_ui.view import View

    missing: list[str] = []
    out = ["### On the app", ""]
    out += _members(App, ("theme", "dark", "dark_mode", "set_dark", "set_theme_specs", "set_stylesheet_spec"), missing)
    out += ["", "### On a view", ""] + _members(View, ("theme", "set_theme", "set_stylesheet"), missing) + [""]
    out += _describe_class(Theme, "tess_ui.Theme", missing)
    out += ["### Loading files", ""]
    for fn, name in ((load_theme, "load_theme"), (load_stylesheet, "load_stylesheet")):
        doc = _paragraph(fn.__doc__)
        if not doc:
            missing.append(f"tess_ui.spec.{name}")
        out.append(f"- `{_signature(fn, name)}`: {doc}")
    out.append("")
    out += ["### Tokens", "", "`tess_ui.tokens`: Material Design 3's tokens as Python values.", ""]
    for name in ("shape", "elevation", "type_style", "color_scheme", "baseline_scheme", "resolve_scheme", "elevation_shadows"):
        fn = getattr(tokens, name)
        doc = _paragraph(fn.__doc__)
        if not doc:
            missing.append(f"tess_ui.tokens.{name}")
        out.append(f"- `{_signature(fn, name)}`: {doc}")
    out += [""] + [_describe_constant(getattr(tokens, name), f"tokens.{name}") + "" for name in ("ROLES", "SHAPES", "ELEVATION_LEVELS", "TYPE_SCALE", "BASELINE")]
    out += ["### Fonts", ""]
    for name in ("register_font", "available_families"):
        fn = getattr(fonts, name)
        doc = _paragraph(fn.__doc__)
        if not doc:
            missing.append(f"tess_ui.fonts.{name}")
        out.append(f"- `{_signature(fn, name)}`: {doc}")
    out.append(f"- `FontFallbackWarning`: {_paragraph(fonts.FontFallbackWarning.__doc__)}")
    out.append(f"- `BUNDLED_FAMILIES` = `{sorted(fonts.BUNDLED_FAMILIES)!r}`")
    return "\n".join(out).rstrip() + "\n", missing


def themes_page() -> tuple[str, list[str]]:
    """The Themes page, with the API between its markers written from the code."""
    text = THEMES.read_text(encoding="utf-8")
    start, end = THEME_MARKS
    if start not in text or end not in text:
        raise SystemExit(f"{THEMES.relative_to(ROOT)} needs the lines {start} and {end}")
    block, missing = theme_block()
    head, rest = text.split(start, 1)
    tail = rest.split(end, 1)[1]
    return f"{head}{start}\n\n{block}\n{end}{tail}", missing


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="exit 1 if the page is out of date or anything has no description")
    args = parser.parse_args()
    text, missing = render()
    themes, theme_missing = themes_page()
    missing += theme_missing
    if args.check:
        bad = False
        for path, wanted in ((OUTPUT, text), (THEMES, themes)):
            if not path.exists() or path.read_text(encoding="utf-8") != wanted:
                print(f"{path.relative_to(ROOT)} is out of date: run `python tools/generate_api_docs.py`")
                bad = True
        if missing:
            print("no docstring:\n  " + "\n  ".join(missing))
            bad = True
        return 1 if bad else 0
    OUTPUT.write_text(text, encoding="utf-8")
    THEMES.write_text(themes, encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(ROOT)}: {len(text.splitlines())} lines, and the API of {THEMES.relative_to(ROOT)}; "
          f"{len(missing)} without a docstring")
    print("\n".join(f"  {name}" for name in missing))
    return 0


if __name__ == "__main__":
    sys.exit(main())
