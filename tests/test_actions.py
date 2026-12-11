"""`tess_ui.actions`: the action table (names, chords, enabled and checked signals, invoke) and its key listener on a window."""

import pytest

from tess_ui import Action, ActionTable, App, Effect, ViewModel


def test_a_duplicate_name_is_refused():
    table = ActionTable()
    table.add(name="save", label="Save")
    with pytest.raises(ValueError, match="save"):
        table.add(name="save", label="Save again")


def test_a_duplicate_chord_is_refused_whatever_its_spelling():
    table = ActionTable()
    table.add(name="save", label="Save", shortcut="Ctrl+S")
    with pytest.raises(ValueError, match="same shortcut"):
        table.add(Action("save_as", "Save as", shortcut="control + s"))
    assert "save_as" not in table


def test_a_shortcut_that_is_no_chord_is_refused():
    with pytest.raises(ValueError):
        Action("x", "X", shortcut="Ctrl+")


def test_get_names_the_missing_action_and_the_table_iterates_in_order():
    table = ActionTable()
    table.add(name="a", label="A")
    table.add(name="b", label="B")
    assert [a.name for a in table] == ["a", "b"]
    assert "a" in table and "c" not in table
    with pytest.raises(KeyError, match="nope"):
        table.get("nope")


def test_enable_is_a_signal_a_binding_follows():
    table = ActionTable()
    table.add(name="save", label="Save")
    seen = []
    effect = Effect(lambda: seen.append(table.get("save").enabled.get()))
    table.enable("save", False)
    table.enable("save", True)
    assert seen == [True, False, True]
    del effect


def test_invoke_calls_the_handler_once_and_says_so():
    calls = []
    table = ActionTable()
    table.add(name="save", label="Save", handler=lambda: calls.append(1))
    assert table.invoke("save") is True
    assert calls == [1]


def test_invoke_does_nothing_when_disabled_or_without_a_handler():
    calls = []
    table = ActionTable()
    table.add(name="save", label="Save", enabled=False, handler=lambda: calls.append(1))
    table.add(name="bare", label="Bare")
    assert table.invoke("save") is False
    assert table.invoke("bare") is False
    assert calls == []


def test_a_checked_action_toggles_before_its_handler_gets_the_new_value():
    seen = []
    table = ActionTable()
    action = table.add(name="wrap", label="Wrap", checked=False, handler=lambda on: seen.append((on, action.checked.get())))
    table.invoke("wrap")
    table.invoke("wrap")
    assert seen == [(True, True), (False, False)]
    table.set_checked("wrap", True)
    assert action.checked.get() is True
    assert seen == [(True, True), (False, False)]  # set_checked calls no handler


def test_set_checked_on_a_plain_action_is_refused():
    table = ActionTable()
    table.add(name="save", label="Save")
    with pytest.raises(ValueError):
        table.set_checked("save", True)


def test_match_finds_only_enabled_actions_by_the_event_chord():
    table = ActionTable()
    table.add(name="save", label="Save", shortcut="Ctrl+S")
    table.add(name="help", label="Help", shortcut="F1")
    assert table.match("s", ctrl=True).name == "save"
    assert table.match("f1").name == "help"
    assert table.match("s") is None
    assert table.match("s", ctrl=True, shift=True) is None
    table.enable("save", False)
    assert table.match("s", ctrl=True) is None


def make_app(tmp_path):
    return App(root=tmp_path, width=320, height=240)


def test_a_chord_on_the_window_invokes_the_enabled_action(tmp_path):
    app = make_app(tmp_path)
    calls = []
    app.actions.add(name="save", label="Save", shortcut="Ctrl+S", handler=lambda: calls.append("save"))
    app.actions.add(name="help", label="Help", shortcut="F1", handler=lambda: calls.append("help"))
    app.window.advance(16)
    app.window.simulate("key_down", key="s", ctrl=True)
    app.window.simulate("key_down", key="f1")
    assert calls == ["save", "help"]
    app.actions.enable("save", False)
    app.window.simulate("key_down", key="s", ctrl=True)
    assert calls == ["save", "help"]


def test_a_plain_printable_key_never_acts(tmp_path):
    app = make_app(tmp_path)
    calls = []
    app.actions.add(name="a", label="A", shortcut="A", handler=lambda: calls.append("a"))
    app.window.simulate("key_down", key="a")
    assert calls == []


def test_on_key_still_works_alongside_the_table(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(
        "---\nTDL: 0.2\nName: main\n---\nContainer {\n  Name: main\n  Style { Width: 300, Height: 100 }\n  Children {\n"
        "    TextField { Name: f, Label: Name, Handlers { On_Key: keyed } }\n  }\n}\n")
    log = []

    class VM(ViewModel):
        views = "main"

        def keyed(self):
            log.append("on_key")

    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    app.actions.add(name="save", label="Save", shortcut="Ctrl+S", handler=lambda: log.append("action"))
    view.node("root.f.box.body.input").focus()
    view.window.advance(16)
    view.window.simulate("key_down", key="s", ctrl=True)
    assert sorted(log) == ["action", "on_key"]
    log.clear()
    view.window.simulate("key_down", key="a")  # a plain key: On_Key only
    assert log == ["on_key"]
