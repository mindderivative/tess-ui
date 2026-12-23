"""The context menu of Swipe Actions (UI-18, design/swipe-context-menu.md): the triggers (right-click, long press, the Menu key, Shift+F10), the rows, choosing one, focus, the ways it closes, when there is none, right to left
and a modal `Overlay` with no scrim. With no window: `simulate` and the window's clock."""

from types import SimpleNamespace

import pytest

from tess_ui import App, Signal, ViewModel, direction, i18n, swipeactions
from tess_ui.i18n_tools import write_mo

START = [{"key": "pin", "label": "Pin", "icon": "star"}]
END = [{"key": "archive", "label": "Archive", "disabled": True}, {"key": "delete", "label": "Delete", "icon": "close", "destructive": True}]


def test_the_rows_are_the_start_actions_a_divider_and_the_end_actions():
    rows = swipeactions.menu_rows(START, END)
    assert [r.get("value", "-") for r in rows] == [["start", "pin"], "-", ["end", "archive"], ["end", "delete"]]
    assert [r.get("destructive") for r in rows] == [False, None, False, True] and [r.get("disabled") for r in rows] == [False, None, True, False]
    assert [r.get("label") for r in swipeactions.menu_rows([{"key": "a"}], [])] == ["a"]
    assert swipeactions.menu_rows([], []) == [] and swipeactions.menu_rows(None, "x") == []


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.starts = Signal(START)
        self.ends = Signal(END)
        self.shown = Signal(True)
        self.disabled = Signal(False)
        self.menu_on = Signal(True)
        self.open_a = Signal("")
        self.open_b = Signal("")
        self.log = []

    def acted(self, event):
        self.log.append((event["key"], event["side"], event["action"]["label"]))

    def item(self):
        self.log.append("item")

    def own(self):
        self.log.append("own")


PAGE = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 300, Height: 220 }
  Children {
    ScrollView {
      Name: list
      Style { Width: 300, Height: 200 }
      Children {
        Container {
          Name: inner
          Style { Flex_Direction: vertical, Width: 100%, Height: 600 }
          Children {
            If <| shown |> {
              SwipeActions {
                Name: a
                Start_Actions: <| starts |>
                End_Actions: <| ends |>
                Open: <| open_a |>
                Disabled: <| disabled |>
                Context_Menu: <| menu_on |>
                On_Action: "acted(event)"
                Children {
                  Container {
                    Name: content
                    Interaction: true
                    A11y { Role: button, Label: Item, Focusable: true }
                    Handlers { On_Click: "item()" }
                    Style { Width: 100%, Height: 56 }
                  }
                }
              }
            }
            SwipeActions {
              Name: b
              End_Actions: <| ends |>
              Open: <| open_b |>
              Menu_Label: Row b
              Children {
                Container {
                  Name: two
                  Style { Flex_Direction: horizontal, Width: 100%, Height: 56 }
                  Children {
                    Container {
                      Name: mine
                      Interaction: true
                      A11y { Role: button, Label: Mine, Focusable: true }
                      Handlers { On_Context: "own()" }
                      Style { Width: 80, Height: 56 }
                    }
                    TextInput { Name: field, Typography_Role: body_large, Style { Width: 100, Height: 40, Background: surface } }
                  }
                }
              }
            }
          }
        }
      }
    }
  }
}
"""


def opened(tmp_path, setup=None):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(PAGE)
    app = App(root=tmp_path, width=340, height=260)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    if setup is not None:
        setup(vm)
    app.show("main")
    settle(view)
    return view, vm


def settle(view, n=20):
    for _ in range(n):
        view.window.advance(16)


ROW_A = "root.list.inner.a"
MENU = f"{ROW_A}.context_menu"
CONTENT = f"{ROW_A}.content"


def surface(view, row=ROW_A):
    return view._built.nodes.get(f"{row}.context_menu.surface")


def items(view, row=ROW_A):
    found = []
    for i in range(8):
        node = view._built.nodes.get(f"{row}.context_menu.surface.row[{i}].item")
        if node is not None:
            found.append(node)
    return found


def focused(view):
    return next((i for i, n in view._built.nodes.items() if n.get("focused") is True), None)


def right_click(view, path=CONTENT, x=40, y=20):
    view.window.simulate("secondary_click", node=view.node(path), x=x, y=y)
    settle(view)


def key(view, name, **mods):
    view.window.simulate("key_down", key=name, **mods)
    settle(view)


def hold(view, path=CONTENT, ms=600, x=40, lift=None):
    node = view.node(path)
    view.window.simulate("touch_start", node, x=x, y=20)
    view.window.advance(ms)
    settle(view, 3)
    view.window.simulate("touch_end", node, x=x if lift is None else lift, y=20)
    settle(view)


def test_a_right_click_opens_the_menu_at_the_pointer_with_the_actions_in_order(tmp_path):
    view, vm = opened(tmp_path)
    assert surface(view) is None  # not built until a row is asked
    right_click(view)
    menu = surface(view)
    assert menu.get("role") == "menu" and menu.get("label") == "Actions"
    rows = items(view)
    assert [n.get("label") for n in rows] == ["Pin", "Archive", "Delete"] and all(n.get("role") == "menuitem" for n in rows)
    assert view._built.nodes.get(f"{MENU}.surface.row[1].divider") is not None
    assert rows[1].get("disabled") is True and rows[0].get("disabled") is not True
    assert view._built.nodes.get(f"{MENU}.surface.row[0].item.lead") is not None and view._built.nodes.get(f"{MENU}.surface.row[2].item.lead") is None  # Archive has no icon
    delete = view.node(f"{MENU}.surface.row[3].item.label")
    assert delete.get("fill") != view.node(f"{MENU}.surface.row[0].item.label").get("fill")  # destructive is drawn in `error`
    assert abs(menu.get("layout_x") - 40) <= 1 and abs(menu.get("layout_y") - 20) <= 1
    assert vm.log == []


@pytest.mark.parametrize("name, mods", [("context_menu", {}), ("f10", {"shift": True})])
def test_the_menu_key_and_shift_f10_open_it_below_the_row_with_the_first_item_focused_and_escape_goes_back(tmp_path, name, mods):
    view, vm = opened(tmp_path)
    action = view.node(f"{ROW_A}.end_strip.end_action[delete]")
    action.focus()
    settle(view)
    key(view, name, **mods)
    assert focused(view) == f"{MENU}.surface.row[0].item"
    assert surface(view).get("layout_y") >= view.node(ROW_A).get("layout_height")
    key(view, "escape")
    assert surface(view) is None and focused(view) == f"{ROW_A}.end_strip.end_action[delete]"


def test_f10_without_shift_opens_nothing(tmp_path):
    view, vm = opened(tmp_path)
    view.node(CONTENT).focus()
    key(view, "f10")
    assert surface(view) is None


def test_a_long_press_opens_it_and_the_lift_does_not_press_the_content(tmp_path):
    view, vm = opened(tmp_path)
    hold(view, lift=250)  # lifted beside the menu: these two fail if the layer stops being modal
    assert surface(view) is not None and vm.log == [] and focused(view) == f"{MENU}.surface.row[0].item"
    state = view.interaction(CONTENT)  # the modal layer takes the `pointer_up`: no press is left held on the content
    assert state.hovered is False and all(ripple.released for ripple in state._ripples)
    key(view, "escape")
    view.window.simulate("click", node=view.node(CONTENT))
    assert vm.log == ["item"]  # the content's own click is as it was


@pytest.mark.parametrize("follow", [False, True])
def test_a_finger_that_moves_first_opens_nothing(tmp_path, follow):
    global PAGE
    held = PAGE
    PAGE = PAGE.replace("Name: a\n", f"Name: a\n                Follow_Finger: {str(follow).lower()}\n")
    try:
        view, vm = opened(tmp_path)
    finally:
        PAGE = held
    node = view.node(CONTENT)
    view.window.simulate("touch_start", node, x=200, y=20)
    view.window.advance(16)
    view.window.simulate("touch_move", node, x=110, y=20)
    view.window.advance(600)
    view.window.simulate("touch_end", node, x=110, y=20)
    settle(view)
    assert surface(view) is None


def test_a_request_while_the_row_is_dragged_is_ignored(tmp_path):
    view, vm = opened(tmp_path)
    inst = next(i for i in view.handle.composition.walk() if i.id == ROW_A)
    swipeactions._DRAGS[(id(view), inst.id)] = {"opened": "", "axis": "horizontal"}
    try:
        right_click(view)
        assert surface(view) is None
    finally:
        del swipeactions._DRAGS[(id(view), inst.id)]


def test_a_held_mouse_button_opens_nothing(tmp_path):
    view, vm = opened(tmp_path)
    node = view.node(CONTENT)
    view.window.simulate("pointer_down", node=node, x=40, y=20)
    view.window.advance(600)
    settle(view, 3)
    assert surface(view) is None


def test_choosing_calls_on_action_closes_the_row_and_the_menu_and_a_disabled_row_does_nothing(tmp_path):
    view, vm = opened(tmp_path, setup=lambda vm: vm.open_a.set("end"))
    right_click(view, x=200)  # the row is open, its content slid 160 to the start: a point of it that still shows
    view.window.simulate("click", node=items(view)[1])  # Archive is disabled
    settle(view)
    assert vm.log == [] and surface(view) is not None
    view.window.simulate("click", node=items(view)[2])
    settle(view)
    assert vm.log == [("delete", "end", "Delete")] and vm.open_a.get() == "" and surface(view) is None
    right_click(view)
    view.window.simulate("click", node=items(view)[0])
    settle(view)
    assert vm.log[-1] == ("pin", "start", "Pin")


def test_one_menu_per_request(tmp_path):
    view, vm = opened(tmp_path)
    right_click(view)
    first = surface(view).get("layout_x")
    # a second request for the same hold (a touch screen may send a right-click as well as the long press): asked of the row itself, since a simulated press beside a modal layer is an outside press
    inst = next(i for i in view.handle.composition.walk() if i.id == ROW_A)
    swipeactions.request_menu(view, inst, SimpleNamespace(target=view.node(CONTENT), x=10.0, y=20.0), False)
    settle(view)
    assert surface(view).get("layout_x") == first and len(items(view)) == 3


def test_an_outside_press_the_scroll_of_the_list_and_a_removed_row_close_it(tmp_path):
    view, vm = opened(tmp_path)
    right_click(view)
    view.window.simulate("pointer_down", x=5, y=250)  # outside the layer, as the engine hears a press on the window
    settle(view)
    assert surface(view) is None
    right_click(view)
    view._built.outer["root.list"].set(scroll_offset=100)  # (a wheel does not get past the modal layer)
    settle(view)
    assert surface(view) is None
    right_click(view)
    vm.shown.set(False)
    settle(view)
    assert surface(view) is None and vm.log == []


def test_opening_the_menu_closes_another_open_row(tmp_path):
    view, vm = opened(tmp_path)
    view.node("root.list.inner.b.end_strip.end_action[delete]").focus()
    settle(view)
    assert vm.open_b.get() == "end"
    view.node(CONTENT).focus()
    key(view, "context_menu")
    assert vm.open_b.get() == "" and surface(view) is not None


@pytest.mark.parametrize("off", ["disabled", "menu_on", "none"])
def test_there_is_no_menu_when_the_row_is_disabled_has_no_actions_or_turns_it_off(tmp_path, off):
    def setup(vm):
        if off == "disabled":
            vm.disabled.set(True)
        elif off == "menu_on":
            vm.menu_on.set(False)
        else:
            vm.starts.set([])
            vm.ends.set([])

    view, vm = opened(tmp_path, setup=setup)
    right_click(view)
    hold(view)
    view.node(CONTENT).focus()
    key(view, "context_menu")
    assert surface(view) is None


def test_the_apps_own_context_menu_and_a_text_input_win(tmp_path):
    view, vm = opened(tmp_path)
    row = "root.list.inner.b"
    mine = f"{row}.two.mine"
    right_click(view, mine)
    assert vm.log == ["own"] and surface(view, row) is None
    hold(view, mine)
    assert surface(view, row) is None
    view.node(mine).focus()
    key(view, "f10", shift=True)
    assert vm.log == ["own", "own"] and surface(view, row) is None
    field = f"{row}.two.field"
    right_click(view, field)
    view.node(field).focus()
    key(view, "context_menu")
    assert surface(view, row) is None
    right_click(view, f"{row}.two", x=250)  # beside them, the row's own
    assert surface(view, row).get("label") == "Row b"


@pytest.mark.skipif(not direction.supported(), reason="the engine has no right-to-left support")
def test_in_right_to_left_the_order_is_unchanged_and_the_keyboard_opens_at_the_mirrored_edge(tmp_path):
    view, vm = opened(tmp_path)
    view.window.root.set(direction="rtl")
    settle(view)
    view.node(CONTENT).focus()
    key(view, "context_menu")
    assert [n.get("label") for n in items(view)] == ["Pin", "Archive", "Delete"]
    menu = surface(view)
    assert menu.get("layout_x") + menu.get("layout_width") >= 270


def test_the_default_name_of_the_menu_is_translated(tmp_path, monkeypatch):
    write_mo(tmp_path / "locale" / "de" / "LC_MESSAGES" / "tess_ui.mo", {"Actions": "Aktionen"})
    translator = i18n.Translator("en")
    monkeypatch.setattr(i18n, "translator", translator)
    view, vm = opened(tmp_path)  # an App resets the translator: the catalog goes in after it
    translator.add_catalog_dir("tess_ui", tmp_path / "locale")
    translator.set_locale("de")
    right_click(view)
    assert surface(view).get("label") == "Aktionen"


@pytest.mark.parametrize("scrim", [True, False])
def test_a_modal_overlay_with_no_scrim_keeps_its_size_and_anchor(tmp_path, scrim):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Width: 300, Height: 200 }}
  Children {{
    Container {{ Name: spot, Style {{ Width: 40, Height: 20 }} }}
    Overlay {{
      Name: pop
      Open: true
      Modal: true
      Scrim: {str(scrim).lower()}
      Anchor: spot
      Children {{ Container {{ Name: card, Style {{ Width: 100, Height: 50 }} }} }}
    }}
  }}
}}
""")
    app = App(root=tmp_path, width=340, height=240)
    view = app.open_view("Main")
    app.show("main")
    settle(view)
    layer = view.node("root.pop")
    if scrim:
        assert (layer.get("layout_width"), layer.get("layout_height")) == (340, 240) and layer.get("fill")[3] > 0
    else:
        assert (layer.get("layout_width"), layer.get("layout_height")) == (100, 50) and abs(layer.get("layout_y") - 20) <= 1
        fill = layer.get("fill")
        assert not fill or fill[3] == 0
