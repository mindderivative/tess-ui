"""Every word of `Main_View.tdl` goes through `T` (slice 1 of `docs/design/shell-config-i18n.md`): a pseudo-locale catalog changes each one, and the English is unchanged without a catalog.

The catalog is made at test time from the committed template (the fixture `pseudo_locale`): every message reads `[message]`. The words the ViewModel binds into the view (the menu, the tool items, the
status line, the form) are made in Python and belong to later slices, so they are not asserted here, except that the names of the user's files stay as they are.
"""

import ast
import re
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

VIEW = Path(tess_shell_config.__file__).parent / "Views" / "Main_View.tdl"
CONFIG = Path(__file__).parent / "fixtures" / "config"
WORD_KEYS = ("label", "text", "title", "description", "placeholder")


def view_calls() -> list[tuple[str, str | None, str | None, str | None]]:
    """The `T(...)` calls the view writes in its slots, as (message, plural, context, source): the string list of the view."""
    calls = []
    for source in re.findall(r"<\|(.*?)\|>", VIEW.read_text(encoding="utf-8"), re.DOTALL):
        for node in ast.walk(ast.parse(source.strip(), mode="eval")):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "T" and node.args and isinstance(node.args[0], ast.Constant):
                plural = node.args[1].value if len(node.args) > 1 and isinstance(node.args[1], ast.Constant) else None
                context = next((kw.value.value for kw in node.keywords if kw.arg == "context"), None)
                calls.append((node.args[0].value, plural, context, source.strip()))
    return calls


CALLS = view_calls()


def names_in(message: str) -> dict[str, str]:
    return {name: "x" for _, name, _, _ in Formatter().parse(message) if name and name != "n"}


def test_the_view_routes_its_words_and_the_template_lists_them():
    messages = {(entry.msgid, entry.context) for entry in load_po(LOCALE_DIR / f"{DOMAIN}.pot").entries}
    assert len(CALLS) > 70
    assert {(message, context) for message, _, context, _ in CALLS} <= messages


@pytest.mark.parametrize("call", sorted({c[:3] for c in CALLS}, key=str), ids=lambda call: f"{call[2] or ''}:{call[0][:40]}")
def test_a_catalog_entry_changes_each_routed_string(call, tmp_path, pseudo_locale):
    message, plural, context = call
    arguments = {"plural": plural, "n": 5} if plural else {}
    english = T(message, context=context, **arguments, **names_in(message))
    i18n.translator.add_catalog_dir(DOMAIN, pseudo_locale())
    i18n.translator.set_locale("xx")
    shown = T(message, context=context, **arguments, **names_in(message))
    assert shown != english and shown.startswith("[") and shown.endswith("]")


def visible_words(built) -> dict[tuple[str, str], str]:
    found = {}
    for inst in built.view.handle.composition.walk():
        node = built.view.node(inst.id)
        for key in WORD_KEYS:
            try:
                value = node.get(key)
            except (KeyError, ValueError):
                continue
            if isinstance(value, str) and value:
                found[(inst.id, key)] = value
    return found


def window(tmp_path, **options):
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    built = build(ConfigSession(folder, state_dir=tmp_path / "state"), reduced_motion=True, **options)
    for _ in range(8):
        built.window.advance(16)
    return built


@pytest.mark.parametrize("language", ["xx", "ar"])
def test_the_open_window_follows_the_language_and_keeps_the_names(tmp_path, pseudo_locale, language):
    """`ar` is a right-to-left language: the same markers show (the mirroring of the layout is not asserted here)."""
    built = window(tmp_path, locale_dir=pseudo_locale(language=language))
    english = visible_words(built)
    assert english[("root", "label")] == "Tesserae Shell configuration" and english[("root.toolbar", "label")] == "Actions"
    built.app.set_locale(language)  # after the window is built: no rebuild by hand
    for _ in range(4):
        built.window.advance(16)
    shown = visible_words(built)
    assert shown[("root", "label")] == "[Tesserae Shell configuration]" and shown[("root.toolbar", "label")] == "[Actions]"
    assert not any(value.startswith("[") and not re.search(r"\]( \([^()]+\))?$", value) for value in shown.values())  # a toolbar button's description is its label and its shortcut: `[Save] (Ctrl+S)`
    routed = {message for message, *_ in CALLS if not names_in(message)}
    changed = [key for key, value in english.items() if value in routed and shown.get(key) == f"[{value}]" and "menubar" not in key[0] and ".group." not in key[0]]
    assert len(changed) >= 10
    # The names of the user's own files are not looked up.
    assert any("Main_Shell.tdl" in value for value in shown.values())
    assert not any("[Main_Shell.tdl" in value or "[Settings.tdl" in value for value in shown.values())
    built.app.set_locale("en")
    for _ in range(4):
        built.window.advance(16)
    assert visible_words(built)[("root.toolbar", "label")] == "Actions"


def test_the_english_is_the_same_without_a_catalog(tmp_path):
    built = window(tmp_path)
    built.app.set_locale("xx")  # no catalog of this language: the words read as written
    words = visible_words(built)
    assert words[("root", "label")] == "Tesserae Shell configuration" and words[("root.toolbar", "label")] == "Actions"
    assert T("{n} syntax error: the structure is off until the text parses", "{n} syntax errors: the structure is off until the text parses", 3) == "3 syntax errors: the structure is off until the text parses"
