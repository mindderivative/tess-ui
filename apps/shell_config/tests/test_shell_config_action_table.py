"""Every command of the window is an `Action` of `app.actions`: the menu bar and the toolbar are made from the table, a menu pick and a key press invoke it, and a chord has one owner."""

from __future__ import annotations

import pytest

from test_shell_config_window import CONFIG, Window, folder  # noqa: F401
from test_shell_config_commands import entries


@pytest.fixture
def w(folder, tmp_path):  # noqa: F811
    window = Window(folder, tmp_path)
    window.vm.open_file("Shells/Main_Shell.tdl")
    window.settle(6)
    return window


def test_the_commands_are_the_actions_of_the_app_with_the_same_words(w):
    commands, table = w.vm.commands, w.built.app.actions
    assert commands.actions is table
    assert set(commands.table) <= {a.name for a in table}
    for command_id, command in commands.table.items():
        action = table.get(command_id)
        assert action.label.get() == command.label() and action.icon == command.icon and action.handler is not None
        assert (action.checked.get() is None) == (command.checked is None)


def test_an_action_is_enabled_and_checked_when_its_flag_says_so(w):
    commands, table = w.vm.commands, w.built.app.actions
    for command_id, command in commands.table.items():
        assert table.get(command_id).enabled.get() == bool(command.enabled()), command_id
    w.vm.dirty.set(True)
    assert table.get("save").enabled.get() is True
    w.vm.dirty.set(False)
    assert table.get("save").enabled.get() is False
    w.vm.can_undo.set(True)
    assert table.get("undo").enabled.get() is True
    w.vm.services.wrap_changed(True)
    assert table.get("word_wrap").checked.get() is True
    w.vm.services.wrap_changed(False)
    assert table.get("word_wrap").checked.get() is False


def test_the_menu_and_the_toolbar_rows_read_the_table(w):
    table = w.built.app.actions
    table.get("save").label.set("Save it")
    table.enable("save", False)
    menu_row = dict(entries(w.vm.menu_bar.get()))["save"]
    tool_row = next(row for row in w.vm.tool_items.get() if row.get("value") == "save")
    for row in (menu_row, tool_row):
        assert row["label"] == "Save it" and row["disabled"] is True and row["shortcut"] == "Ctrl+S"
    table.enable("save", True)
    assert dict(entries(w.vm.menu_bar.get()))["save"]["disabled"] is False


def test_invoking_an_action_or_picking_its_entry_runs_the_command_once(w):
    commands, table = w.vm.commands, w.built.app.actions
    calls: list[str] = []
    for command_id, command in commands.table.items():
        command.run = lambda command_id=command_id: calls.append(command_id)
    for command_id in commands.table:
        table.enable(command_id, True)
        calls.clear()
        assert table.invoke(command_id) is True
        assert calls == [command_id], command_id
        w.vm.run_command(command_id)
        assert calls == [command_id, command_id], command_id
        table.enable(command_id, False)
        w.vm.run_command(command_id)
        assert calls == [command_id, command_id], command_id


def test_a_toggle_action_and_its_flag_stay_one_state(w):
    table = w.built.app.actions
    w.vm.run_command("apply")
    assert w.vm.services.apply_on_edit.get() is True and table.get("apply").checked.get() is True
    table.invoke("apply")
    assert w.vm.services.apply_on_edit.get() is False and table.get("apply").checked.get() is False
    row = next(r for r in w.vm.tool_items.get() if r.get("value") == "apply")
    assert row["pressed"] is False


def test_a_chord_of_the_table_runs_its_command_once(w):
    table = w.built.app.actions
    chords = [a.shortcut for a in table if a.shortcut]
    assert chords and len(chords) == len(set(chords))
    calls: list[str] = []
    for command_id in ("new_file", "quit", "apply", "word_wrap"):
        w.vm.commands.table[command_id].run = lambda command_id=command_id: calls.append(command_id)
    w.key("n", ctrl=True)
    w.key("q", ctrl=True)
    w.key("a", ctrl=True, shift=True)
    w.key("z", alt=True)
    assert calls == ["new_file", "quit", "apply", "word_wrap"]


def test_a_key_that_needs_the_focus_or_says_why_stays_with_the_shortcuts_and_is_display_text_in_the_table(w):
    table = w.built.app.actions
    for command_id in ("save", "undo", "redo", "check", "reload_shell", "delete_file", "rename_file", "structure_move_up", "structure_remove"):
        assert table.get(command_id).shortcut == ""
    shortcuts = {value: row.get("shortcut") for value, row in entries(w.vm.menu_bar.get())}
    assert shortcuts["save"] == "Ctrl+S" and shortcuts["structure_move_up"] == "Alt+Up" and shortcuts["quit"] == "Ctrl+Q"
