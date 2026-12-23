"""The commands, the structure actions and the shortcuts go through `T` (slice 2 of `docs/design/shell-config-i18n.md`): a pseudo-locale catalog changes every routed string, and the English is unchanged without one.

The routed messages are read from the source of `commands.py`, `actions.py` and `shortcuts.py` (the `T(...)` calls with a literal message). The catalog is made at test time from the committed template (the fixture
`pseudo_locale`): every message reads `[message]`.
"""

import ast
import shutil
from pathlib import Path
from string import Formatter

import pytest

import tess_shell_config
from tess_shell_config.app import DOMAIN, LOCALE_DIR, build
from tess_shell_config.session import ConfigSession
from tess_ui import i18n
from tess_ui.i18n import T
from tess_ui.i18n_tools import load_po

pytest.importorskip("tess_dl")

PACKAGE = Path(tess_shell_config.__file__).parent
MODULES = ("commands.py", "actions.py", "shortcuts.py", "viewfocus.py")
CONFIG = Path(__file__).parent / "fixtures" / "config"


def routed_calls() -> list[tuple[str, str | None, str | None]]:
    """The `T(...)` calls the four modules write, as (message, plural, context)."""
    calls = set()
    for name in MODULES:
        for node in ast.walk(ast.parse((PACKAGE / name).read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "T" and node.args and isinstance(node.args[0], ast.Constant):
                plural = node.args[1].value if len(node.args) > 1 and isinstance(node.args[1], ast.Constant) else None
                context = next((kw.value.value for kw in node.keywords if kw.arg == "context"), None)
                calls.add((node.args[0].value, plural, context))
    return sorted(calls, key=str)


CALLS = routed_calls()


def names_in(message: str) -> dict[str, str]:
    return {name: "x" for _, name, _, _ in Formatter().parse(message) if name and name != "n"}


def test_the_modules_route_their_words_and_the_template_lists_them():
    messages = {(entry.msgid, entry.context) for entry in load_po(LOCALE_DIR / f"{DOMAIN}.pot").entries}
    assert len(CALLS) > 55
    assert {(message, context) for message, _, context in CALLS} <= messages


@pytest.mark.parametrize("call", CALLS, ids=lambda call: f"{call[2] or ''}:{call[0][:40]}")
def test_a_catalog_entry_changes_each_routed_string(call, pseudo_locale):
    message, plural, context = call
    arguments = {"plural": plural, "n": 5} if plural else {}
    english = T(message, context=context, **arguments, **names_in(message))
    i18n.translator.add_catalog_dir(DOMAIN, pseudo_locale())
    i18n.translator.set_locale("xx")
    shown = T(message, context=context, **arguments, **names_in(message))
    assert shown != english and shown.startswith("[") and shown.endswith("]")
    assert "x" in shown or not names_in(message)  # a value is filled in as it is, not looked up


def window(tmp_path, **options):
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    built = build(ConfigSession(folder, state_dir=tmp_path / "state"), reduced_motion=True, **options)
    for _ in range(8):
        built.window.advance(16)
    return built


def labels(rows) -> list[str]:
    """Every label of a menu or toolbar list, submenus included."""
    found = []
    for row in rows:
        if row.get("label"):
            found.append(row["label"])
        found += labels(row.get("items") or row.get("submenu") or [])
    return found


def shortcuts(rows) -> list[str]:
    return [row["shortcut"] for row in rows if row.get("shortcut")] + [s for row in rows for s in shortcuts(row.get("items") or row.get("submenu") or [])]


ENGLISH_MENU = ["&File", "New file...", "Save", "Rename file...", "Duplicate file", "Delete file", "Reload from disk", "Keep my version", "Quit", "&Edit", "Undo", "Redo", "Format file", "Structure",
                "Add child block...", "Duplicate block", "Move block into...", "Move up", "Move down", "Remove block", "&View", "Theme", "System", "Light", "Dark", "Go to", "Files", "Structure",
                "Editor", "View", "Properties", "Problems", "Word wrap", "Reset layout", "&Shell", "Check", "Reload shell", "Apply as I edit"]


def test_the_english_is_the_same_without_a_catalog(tmp_path):
    built = window(tmp_path)
    vm = built.viewmodel
    assert labels(vm.menu_bar.get()) == ENGLISH_MENU
    assert labels(vm.tool_items.get()) == ["Save", "Undo", "Redo", "Format file", "Check", "Reload shell", "Apply as I edit"]
    assert "Ctrl+S" in shortcuts(vm.menu_bar.get()) and "Ctrl+Shift+Delete" in shortcuts(vm.menu_bar.get())
    built.app.set_locale("xx")  # no catalog of this language: the words read as written
    assert labels(vm.menu_bar.get()) == ENGLISH_MENU


@pytest.mark.parametrize("language", ["xx", "ar"])
def test_the_open_menu_and_toolbar_follow_the_language_with_no_rebuild(tmp_path, pseudo_locale, language):
    built = window(tmp_path, locale_dir=pseudo_locale(language=language))
    vm = built.viewmodel
    built.app.set_locale(language)
    for _ in range(4):
        built.window.advance(16)
    assert labels(vm.menu_bar.get()) == [f"[{word}]" for word in ENGLISH_MENU]
    assert labels(vm.tool_items.get()) == [f"[{word}]" for word in ["Save", "Undo", "Redo", "Format file", "Check", "Reload shell", "Apply as I edit"]]
    assert built.app.actions.get("save").label.get() == "[Save]"  # the one table the palette, the menu and the toolbar read
    assert "Ctrl+S" in shortcuts(vm.menu_bar.get())  # the chord is the app's text through `key_chords.display`: this catalog has no word for Ctrl
    vm.structure_actions.refresh()
    assert [row["label"] for row in vm.menu_items.get() if row.get("label")] == ["[Add child...]", "[Remove]", "[Move up]", "[Move down]", "[Move to...]", "[Duplicate]"]
    built.app.set_locale("en")
    assert labels(vm.menu_bar.get()) == ENGLISH_MENU
    assert [row["label"] for row in vm.menu_items.get() if row.get("label")][0] == "Add child..."


def test_the_structure_messages_keep_the_names_and_the_panels_are_found_in_any_language(tmp_path, pseudo_locale):
    built = window(tmp_path, locale_dir=pseudo_locale())
    built.app.set_locale("xx")
    # A name read from the folder or typed by the user is filled in as it is, never looked up.
    assert T("Moved {label} into {place}", label="Open", place="Output › Bar") == "[Moved Open into Output › Bar]"
    assert T("Added {type} to {label}", type="Bar", label="Main") == "[Added Bar to Main]"
    # `View > Go to` finds the dock's tab by the title it was made with, in the language now or the English one.
    for area in ("files_tree", "structure_tree", "editor", "view_pane"):
        built.shortcuts.reveal(area)
