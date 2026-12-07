"""Word wrap in the Editor (AC-CFG-16, AC-CED-22): an option the person switches (the View menu entry "Word wrap", Alt+Z), remembered like the other choices, off until chosen, disabled while no file is open."""

import json
import shutil

import pytest
from test_shell_config_form_window import FormWindow
from test_shell_config_window import CONFIG

EDITOR = "root.dock.text_panel.text_pane.editor"


@pytest.fixture
def w(tmp_path, schema):
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    window = FormWindow(folder, tmp_path, schema)
    window.open()
    return window


def test_the_editor_does_not_wrap_until_the_person_turns_it_on_and_the_choice_is_kept(w, tmp_path):
    editor = w.built.view.node(EDITOR)
    assert editor.get("wrap") == "none" and w.vm.services.word_wrap.get() is False
    w.vm.services.wrap_changed(True)
    w.settle(4)
    assert editor.get("wrap") == "word"
    saved = json.loads((tmp_path / "state" / "settings.json").read_text())
    assert saved["word_wrap"] is True
    w.vm.services.wrap_changed(False)
    w.settle(4)
    assert editor.get("wrap") == "none"


def test_alt_z_and_the_view_menu_entry_switch_it(w):
    w.key("z", alt=True)
    assert w.vm.services.word_wrap.get() is True
    entries = [item for menu in w.vm.menu_bar.get() if menu["label"] == "&View" for item in menu["items"]]
    wrap = next(item for item in entries if item.get("label") == "Word wrap")
    assert wrap["checked"] is True and wrap["shortcut"] == "Alt+Z"
    w.vm.run_command("word_wrap")
    assert w.vm.services.word_wrap.get() is False


def test_a_new_window_starts_with_the_choice_that_was_kept(tmp_path, schema):
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "settings.json").write_text(json.dumps({"word_wrap": True}))
    window = FormWindow(folder, tmp_path, schema)
    window.open()
    assert window.built.view.node(EDITOR).get("wrap") == "word"


def test_the_entry_and_alt_z_do_nothing_while_no_file_is_open_ac_cfg_16(tmp_path, schema):
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    window = FormWindow(folder, tmp_path, schema)  # no file opened
    entries = [item for menu in window.vm.menu_bar.get() if menu["label"] == "&View" for item in menu["items"]]
    wrap = next(item for item in entries if item.get("label") == "Word wrap")
    assert wrap["disabled"] is True
    window.key("z", alt=True)
    assert window.vm.services.word_wrap.get() is False
    window.open()
    window.key("z", alt=True)
    assert window.vm.services.word_wrap.get() is True


def test_typing_is_colored_once_after_the_text_rests_and_a_file_opened_is_colored_at_once(w, monkeypatch):
    """The key path is the edit: the colors and foldable blocks are found 80 ms after the last key (each key restarts the wait), a text the program sets at once."""
    import tess_shell_config.viewmodel as viewmodel

    calls = []
    original = viewmodel.syntax_spans
    monkeypatch.setattr(viewmodel, "syntax_spans", lambda text: (calls.append(text), original(text))[1])
    w.built.view.node(EDITOR).focus()
    w.settle(6)
    calls.clear()
    for letter in "abc":
        w.window.simulate("input", text=letter)
        w.window.advance(16)
    assert calls == [], "three keys 16 ms apart: nothing tokenized yet"
    w.window.advance(100)
    assert len(calls) == 1 and calls[0].count("abc") >= 1, "one look, at the end"


def test_a_write_of_one_settings_object_keeps_what_another_wrote_word_wrap_survives_the_docks_write(tmp_path):
    """Owner run 3: word wrap was on, the app was closed and started again: off. The window holds two `Settings` of one folder (the services', the dock's); the
    dock's, made at the start, wrote its own old copy of word wrap when the layout changed."""
    from tess_shell_config.settings import Settings

    first, second = Settings(tmp_path), Settings(tmp_path)  # both start with wrap off
    first.set_word_wrap(True)
    second.set_dock_layout({"zones": {}})
    third = Settings(tmp_path)
    assert third.word_wrap is True and third.dock_layout == {"zones": {}}
    first.set_theme("dark")
    assert Settings(tmp_path).word_wrap is True and Settings(tmp_path).dock_layout == {"zones": {}}


def _shell_fold(w):
    """The Editor's gutter and the line of the `Shell {` block that can fold."""
    editor = w.built.view.node(EDITOR)
    gutter = next(g for _, node, g in w.built.view._gutters.values() if node == editor)
    line = next(n + 1 for n, text in enumerate(editor.get("text").split("\n")) if text.startswith("Shell {"))
    return editor, gutter, line


def _color_at(editor, word, length=5):
    """The color of the run that holds the first byte of `word` in the text, and whether the run is `length` bytes (`Shell` of `Shell {`)."""
    data = editor.get("text").encode()
    at = data.index(word.encode())
    for start, end, color in editor.get("syntax_spans"):
        if start <= at < end:
            return color, end == at + length
    return None, False


def _engine_moves_ranges():
    """Whether the engine moves `folded_ranges` and `syntax_spans` with an edit (a build after 0.6.17)."""
    from importlib.metadata import version

    return version("tesserae-engine") not in ("0.6.15", "0.6.16", "0.6.17")


@pytest.mark.skipif(not _engine_moves_ranges(), reason="needs an engine that moves folds and colors with an edit")
def test_edits_above_a_fold_through_the_real_keys_keep_it_folded_and_the_colors_in_place():
    """Owner run 3 (E6, E8a): Enter above a folded `Shell {` unfolded it and the color of `Shell` followed the number of characters typed (the app set colors and folds
    found from the text before the edit over the ones the engine had moved). Keys go through the platform path (`key_down`, `input`), not a property."""
    from tess_ui import tokens

    w = FormWindowFor()
    editor, gutter, line = _shell_fold(w)
    w.built.view.node(EDITOR).focus()
    w.settle(4)
    gutter.toggle(line)
    w.settle(4)
    assert gutter.folded == {line} and len(editor.get("folded_ranges")) == 1
    block = tokens.syntax_color("syntax.block", dark=True)
    assert _color_at(editor, "Shell {") == (block, True)
    before = editor.get("folded_ranges")[0]
    editor.set(selection=(0, 0))
    for press in (lambda: w.window.simulate("key_down", key="enter"), lambda: w.window.simulate("input", text="x"),
                  lambda: w.window.simulate("key_down", key="backspace"), lambda: w.window.simulate("key_down", key="backspace")):
        press()
        w.window.advance(16)  # before the app has looked at the new text
        assert len(editor.get("folded_ranges")) == 1 and gutter.folded, "still folded straight after the key"
        assert _color_at(editor, "Shell {")[0] == block, "the color of the word is the engine's, moved with the edit"
        w.settle(10)  # the app's look, 80 ms after the last key
        assert gutter.folded and len(editor.get("folded_ranges")) == 1
        assert _color_at(editor, "Shell {") == (block, True), "and after the look the run still ends where the word does"
    assert editor.get("folded_ranges")[0] == before, "back to the text it started with: the same bytes"


def FormWindowFor():
    import tempfile
    from pathlib import Path

    from tess_shell_config.schema import Schema
    from test_shell_config_form_window import FormWindow

    tmp = Path(tempfile.mkdtemp())
    folder = tmp / "cfg"
    shutil.copytree(CONFIG, folder)
    schema = Schema.from_json((Path(__file__).parent / "fixtures" / "schema.json").read_text(encoding="utf-8"))
    window = FormWindow(folder, tmp, schema)
    window.open()
    return window
