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
