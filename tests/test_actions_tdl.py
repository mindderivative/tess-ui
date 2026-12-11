"""`Action: name` on MenuItem, IconButton and Button, the Command Palette's `Actions`, and the `action_*` functions of an expression: the views follow `app.actions`."""

import pytest

from tess_ui import App, Signal, ViewModel
from tess_ui.spec.nodes import LoadError

HEADER = "---\nTDL: 0.2\nName: main\n---\n"


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.shown = Signal(False)
        self.cmds = Signal([])
        self.acts = Signal(False)
        self.ran = Signal("")
        self.heard = []

    def run(self):
        self.heard.append(("run", self.ran.get()))


def settle(view, n=8):
    for _ in range(n):
        view.window.advance(16)


def opened(tmp_path, children, extra_actions=True):
    """An app with the actions `save` (Ctrl+S, an icon), `wrap` (a toggle) and `quit` (disabled), and a view whose children are `children`. Returns `(app, view, calls)`."""
    calls = []
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(
        HEADER + "Container {\n  Name: main\n  Style { Flex_Direction: vertical, Align_Content: top_left, Width: 500, Height: 400 }\n  Children {\n" + children + "\n  }\n}\n")
    app = App(root=tmp_path)
    app.bind(VM)
    if extra_actions:
        app.actions.add(name="save", label="Save", shortcut="ctrl+s", icon="home", description="Write the file", handler=lambda: calls.append("save"))
        app.actions.add(name="wrap", label="Word wrap", checked=False, handler=lambda on: calls.append(("wrap", on)))
        app.actions.add(name="quit", label="Quit", enabled=False, handler=lambda: calls.append("quit"))
    view = app.open_view("Main")
    app.show("main")
    settle(view, 6)
    return app, view, calls


def click(view, node_id):
    view.window.simulate("click", node=view.node(node_id))
    settle(view, 10)


# -- MenuItem, IconButton, Button -----------------------------------------------------------------------------------------------


def test_a_menu_item_takes_its_label_icon_and_shortcut_text_from_the_action_and_follows_the_label(tmp_path):
    app, view, _ = opened(tmp_path, "    MenuItem { Name: mi, Action: save }")
    assert view.node("root.mi").get("label") == "Save"
    assert view._built.specs["root.mi.lead"]["icon"] == {"name": "home"}
    assert view.node("root.mi.trailing").get("text") == "Ctrl+S"
    app.actions.get("save").label.set("Save all")
    settle(view)
    assert view.node("root.mi").get("label") == "Save all"


def test_an_icon_button_takes_its_label_icon_and_shortcut_from_the_action(tmp_path):
    app, view, _ = opened(tmp_path, "    IconButton { Name: ib, Action: save }")
    assert view.node("root.ib").get("label") == "Save" and view.node("root.ib").get("role") == "button"
    assert view._built.specs["root.ib.icon"]["icon"] == {"name": "home"}
    view.window.simulate("key_down", key="tab")
    view.window.advance(16)
    assert [t.get("text") for layer in view._tips.values() for t in layer[0].children()] == ["Save (Ctrl+S)"]
    app.actions.get("save").label.set("Save all")
    settle(view)
    assert view.node("root.ib").get("label") == "Save all"


def test_a_button_takes_its_label_and_icon_from_the_action(tmp_path):
    app, view, _ = opened(tmp_path, "    Button { Name: bt, Action: save }")
    assert view.node("root.bt").get("label") == "Save"
    assert view._built.specs["root.bt.icon"]["icon"] == {"name": "home"}
    app.actions.get("save").label.set("Save all")
    settle(view)
    assert view.node("root.bt").get("label") == "Save all"


@pytest.mark.parametrize("widget, node_id", [("MenuItem", "root.w"), ("IconButton", "root.w"), ("Button", "root.w")])
def test_the_node_is_disabled_while_the_action_is_and_follows_it_live(tmp_path, widget, node_id):
    app, view, _ = opened(tmp_path, f"    {widget} {{ Name: w, Action: save }}")
    assert view.node(node_id).get("disabled") is False
    app.actions.enable("save", False)
    settle(view)
    assert view.node(node_id).get("disabled") is True
    app.actions.enable("save", True)
    settle(view)
    assert view.node(node_id).get("disabled") is False


@pytest.mark.parametrize("widget", ["MenuItem", "IconButton", "Button"])
def test_a_press_invokes_the_action_once(tmp_path, widget):
    _, view, calls = opened(tmp_path, f"    {widget} {{ Name: w, Action: save }}")
    click(view, "root.w")
    assert calls == ["save"]


@pytest.mark.parametrize("widget", ["MenuItem", "IconButton", "Button"])
def test_a_disabled_action_does_not_run_from_a_click(tmp_path, widget):
    app, view, calls = opened(tmp_path, f"    {widget} {{ Name: w, Action: save }}")
    app.actions.enable("save", False)
    settle(view)
    click(view, "root.w")
    assert calls == []


def test_an_action_node_that_is_disabled_by_the_call_stays_disabled(tmp_path):
    _, view, calls = opened(tmp_path, "    Button { Name: bt, Action: save, Disabled: true }")
    assert view.node("root.bt").get("disabled") is True
    click(view, "root.bt")
    assert calls == []


def test_what_the_node_sets_itself_wins_over_the_action(tmp_path):
    _, view, _ = opened(tmp_path, "    MenuItem { Name: mi, Action: save, Label: Store, Icon: search, Trailing_Text: F2 }\n"
                                  "    IconButton { Name: ib, Action: save, Label: Store, Icon: search }\n"
                                  "    Button { Name: bt, Action: save, Label: Store, Icon: search }")
    assert view.node("root.mi").get("label") == "Store" and view.node("root.mi.trailing").get("text") == "F2"
    assert view._built.specs["root.mi.lead"]["icon"] == {"name": "search"}
    assert view.node("root.ib").get("label") == "Store" and view._built.specs["root.ib.icon"]["icon"] == {"name": "search"}
    assert view.node("root.bt").get("label") == "Store" and view._built.specs["root.bt.icon"]["icon"] == {"name": "search"}


def test_a_node_with_its_own_handler_runs_it_after_the_action(tmp_path):
    order = []
    (tmp_path / "Views").mkdir()

    class Ordered(VM):
        def note(self):
            order.append("handler")

    (tmp_path / "Views" / "Main_View.tdl").write_text(
        HEADER + "Container {\n  Name: main\n  Style { Width: 300, Height: 200, Align_Content: top_left }\n  Children {\n"
        "    Button { Name: bt, Action: save, Handlers { On_Click: note } }\n  }\n}\n")
    app = App(root=tmp_path)
    app.bind(Ordered)
    app.actions.add(name="save", label="Save", handler=lambda: order.append("action"))
    view = app.open_view("Main")
    app.show("main")
    settle(view, 6)
    click(view, "root.bt")
    assert order == ["action", "handler"]


@pytest.mark.parametrize("widget, key", [("MenuItem", "checked"), ("IconButton", "pressed"), ("Button", "pressed")])
def test_a_toggle_action_shows_its_state_and_a_press_flips_it_once(tmp_path, widget, key):
    app, view, calls = opened(tmp_path, f"    {widget} {{ Name: w, Action: wrap{', Icon: home' if widget == 'IconButton' else ''} }}")
    assert view.node("root.w").get("label") == "Word wrap" and view.node("root.w").get(key) is False
    click(view, "root.w")
    assert calls == [("wrap", True)] and app.actions.get("wrap").checked.get() is True and view.node("root.w").get(key) is True
    app.actions.set_checked("wrap", False)  # the table changes it: the node follows
    settle(view)
    assert view.node("root.w").get(key) is False
    click(view, "root.w")
    assert calls == [("wrap", True), ("wrap", True)]


def test_an_action_that_is_no_toggle_has_no_checked_state_on_a_menu_item(tmp_path):
    _, view, _ = opened(tmp_path, "    MenuItem { Name: mi, Action: save }")
    assert view.node("root.mi").get("checked") is None


def test_an_unknown_action_is_a_load_error_that_names_it_and_lists_the_known_ones(tmp_path):
    with pytest.raises(LoadError) as caught:
        opened(tmp_path, "    Button { Name: bt, Action: sav }")
    text = str(caught.value)
    assert "Button: no action named 'sav'" in text and "did you mean 'save'" in text and "save, wrap, quit" in text


def test_an_unknown_action_when_the_app_has_none_says_how_to_add_them(tmp_path):
    with pytest.raises(LoadError, match="no action named 'save'.*app.actions.add"):
        opened(tmp_path, "    MenuItem { Name: mi, Action: save }", extra_actions=False)


# -- the functions of an expression -------------------------------------------------------------------------------------------


def test_the_action_functions_read_the_table_and_follow_its_signals(tmp_path):
    app, view, _ = opened(tmp_path, "    Text { Name: t, Text: <| action_label('save') + ('' if action_enabled('save') else ' (off)') |>, Typography_Role: body_large, Style { Foreground: on_surface } }\n"
                                    "    Text { Name: c, Text: <| str(action_checked('wrap')) + ' ' + str(action_checked('save')) |>, Typography_Role: body_large, Style { Foreground: on_surface } }\n"
                                    "    Text { Name: s, Text: <| action_shortcut('save') + ' ' + action_icon('save') |>, Typography_Role: body_large, Style { Foreground: on_surface } }")
    assert view.node("root.t").get("text") == "Save" and view.node("root.c").get("text") == "False None" and view.node("root.s").get("text") == "Ctrl+S home"
    app.actions.enable("save", False)
    app.actions.set_checked("wrap", True)
    app.actions.get("save").label.set("Save all")
    settle(view)
    assert view.node("root.t").get("text") == "Save all (off)" and view.node("root.c").get("text") == "True None"


def test_an_action_function_with_an_unknown_name_is_an_error_that_lists_the_actions(tmp_path):
    with pytest.raises(Exception, match=r"no action named 'nope' \(the actions are: save, wrap, quit\)"):
        opened(tmp_path, "    Text { Name: t, Text: <| action_label('nope') |>, Typography_Role: body_large, Style { Foreground: on_surface } }")


def test_action_commands_lists_the_enabled_actions_as_palette_commands(tmp_path):
    from tess_ui import tel

    app, _, _ = opened(tmp_path, "    Text { Name: t, Text: x, Typography_Role: body_large, Style { Foreground: on_surface } }")
    commands = tel._action_commands(True)
    assert [c["action"] for c in commands] == ["save", "wrap"]
    assert commands[0] == {"title": "Save", "description": "Write the file", "shortcut": "Ctrl+S", "icon": "home", "action": "save"}
    assert [c["action"] for c in tel._action_commands(["wrap", "quit", "save"])] == ["wrap", "save"]


# -- the Command Palette -------------------------------------------------------------------------------------------------------

PALETTE = """    TextField { Name: before, Label: Before }
    CommandPalette { Name: pal, Open: <| shown |>, Commands: <| cmds |>, Actions: <| acts |>, Ran: <| ran |>, On_Run: run }"""
P = "root.pal"
S = P + ".layer.surface"


class PaletteRig:
    def __init__(self, tmp_path, cmds=(), acts=True):
        self.app, self.view, self.calls = opened(tmp_path, PALETTE)
        self.vm = self.app.bindings.viewmodel_for("main")
        self.vm.cmds.set(list(cmds))
        self.vm.acts.set(acts)
        self.app.actions.get("save").handler = lambda: (self.calls.append("save"), self.vm.heard.append("action"))
        self.view.node("root.before.box.body.input").focus()
        settle(self.view, 2)

    def open(self):
        self.vm.shown.set(True)
        settle(self.view, 8)

    @property
    def model(self):
        return self.view._built.controls[P + ".mind"].model

    def titles(self):
        return [r["title"] for r in self.model.rows if r["kind"] == "row"]

    def click_row(self, title):
        index = next(i for i, r in enumerate(self.model.rows) if r.get("title") == title)
        row_id = f"{S}.list.item[{self.model.rows[index]['kind']}_{index}]"
        self.view.window.simulate("click", node=self.view._built.outer[row_id + ".body"])
        settle(self.view, 10)


def test_actions_true_lists_the_enabled_actions_after_the_commands(tmp_path):
    rig = PaletteRig(tmp_path, cmds=[{"title": "Plain"}])
    rig.open()
    assert rig.titles() == ["Plain", "Save", "Word wrap"]  # `quit` is disabled: not listed
    row = next(r for r in rig.model.rows if r.get("title") == "Save")
    assert row["shortcut"] == "Ctrl+S"


def test_a_list_of_names_lists_only_those_in_that_order(tmp_path):
    rig = PaletteRig(tmp_path, acts=["wrap", "save", "quit"])
    rig.open()
    assert rig.titles() == ["Word wrap", "Save"]


def test_with_no_actions_param_the_palette_lists_only_its_commands(tmp_path):
    rig = PaletteRig(tmp_path, cmds=[{"title": "Plain"}], acts=False)
    rig.open()
    assert rig.titles() == ["Plain"]


def test_a_disabled_action_is_not_listed_when_the_palette_opens_and_an_enabled_one_is(tmp_path):
    rig = PaletteRig(tmp_path)
    rig.app.actions.enable("save", False)
    rig.app.actions.enable("quit", True)
    rig.open()
    assert rig.titles() == ["Word wrap", "Quit"]


def test_picking_an_action_command_runs_the_handler_then_on_run(tmp_path):
    rig = PaletteRig(tmp_path)
    rig.open()
    rig.click_row("Save")
    assert rig.calls == ["save"]
    assert rig.vm.heard[0] == "action" and rig.vm.heard[1][0] == "run" and rig.vm.heard[1][1]["action"] == "save"
    assert rig.vm.ran.get()["title"] == "Save" and rig.vm.shown.get() is False


def test_picking_a_toggle_action_command_flips_it(tmp_path):
    rig = PaletteRig(tmp_path)
    rig.open()
    rig.click_row("Word wrap")
    assert rig.calls == [("wrap", True)] and rig.app.actions.get("wrap").checked.get() is True


def test_a_plain_command_runs_no_action_and_still_calls_on_run(tmp_path):
    rig = PaletteRig(tmp_path, cmds=[{"title": "Plain"}])
    rig.open()
    rig.click_row("Plain")
    assert rig.calls == [] and rig.vm.heard == [("run", {"title": "Plain"})]


def test_a_command_of_the_list_with_an_action_key_runs_that_action(tmp_path):
    rig = PaletteRig(tmp_path, cmds=[{"title": "Store it", "action": "save"}], acts=False)
    rig.open()
    rig.click_row("Store it")
    assert rig.calls == ["save"]
