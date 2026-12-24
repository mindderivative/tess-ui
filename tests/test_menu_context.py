"""The context menu opener of `Menu` (`Context_Target`, design/menus-tails.md): the triggers (right-click, long press, the Menu key, Shift+F10), where it opens, who wins, when there is none, focus, a target that goes
right to left, and the widget `Menu.attach_context`. With no window: `simulate` and the window's clock."""

import pytest
import tess_re

from tess_ui import App, Signal, ViewModel, direction
from tess_ui.widgets import menu


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.items = Signal([{"value": "open", "label": "Open"}, {"value": "delete", "label": "Delete"}])
        self.menu = Signal(False)
        self.shown = Signal(True)
        self.disabled = Signal(False)
        self.picked = Signal("")
        self.log = []

    def item(self):
        self.log.append("item")

    def own(self):
        self.log.append("own")

    def outer(self):
        self.log.append("outer")


PAGE = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 400, Height: 300 }
  Children {
    Container {
      Name: around
      Handlers { On_Context: "outer()" }
      Style { Flex_Direction: vertical, Width: 300 }
      Children {
        If <| shown |> {
          Container {
            Name: file
            Disabled: <| disabled |>
            Style { Flex_Direction: horizontal, Width: 300, Height: 56 }
            Children {
              Container {
                Name: content
                Interaction: true
                A11y { Role: button, Label: File, Focusable: true }
                Handlers { On_Click: "item()" }
                Style { Width: 120, Height: 56 }
              }
              Container {
                Name: mine
                Interaction: true
                A11y { Role: button, Label: Mine, Focusable: true }
                Handlers { On_Context: "own()" }
                Style { Width: 60, Height: 56 }
              }
              TextInput { Name: entry, Typography_Role: body_large, Style { Width: 100, Height: 40, Background: surface } }
            }
          }
        }
      }
    }
    Menu {
      Name: menu
      Context_Target: file
      Open: <| menu |>
      Label: File
      Items: <| items |>
      Chosen: <| picked |>
    }
  }
}
"""


def opened(tmp_path, page=PAGE, setup=None):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(page)
    app = App(root=tmp_path, width=440, height=340)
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


FILE = "root.around.file"


def node(view, name):
    return view._built.outer[f"{FILE}.{name}" if name else FILE]


def surface(view):
    return view._built.nodes.get("root.menu.surface")


def ask(view, name="content", event="secondary_click", **kwargs):
    view.window.simulate(event, node(view, name), **kwargs)
    settle(view)


def key(view, name, key, **mods):
    node(view, name).focus()
    view.window.simulate("key_down", key=key, **mods)
    settle(view)


def test_a_right_click_opens_it_at_the_pointer_and_the_next_close_removes_the_point(tmp_path):
    view, vm = opened(tmp_path)
    before = len(view.window.root.children())
    ask(view, x=20, y=30)
    assert vm.menu.get() is True and surface(view) is not None
    assert len(view.window.root.children()) == before + 1
    layer = view._built.nodes["root.menu"]
    assert abs(layer.get("layout_y") - 30) <= 8
    view.window.simulate("key_down", key="escape")
    settle(view)
    assert vm.menu.get() is False and surface(view) is None
    assert len(view.window.root.children()) == before and view._context_at == {}


@pytest.mark.parametrize("pressed", [("context_menu", {}), ("f10", {"shift": True})])
def test_the_menu_keys_open_it_below_the_target_with_the_first_row_in_focus_and_escape_returns_it(tmp_path, pressed):
    view, vm = opened(tmp_path)
    key(view, "content", pressed[0], **pressed[1])
    assert vm.menu.get() is True and view._built.nodes["root.menu"].get("layout_y") >= 56
    assert view._built.nodes["root.menu.surface.row[0].item"].get("focused") is True
    view.window.simulate("key_down", key="escape")
    settle(view)
    assert node(view, "content").get("focused") is True


def test_a_held_touch_opens_it_and_the_lift_does_not_click_the_target(tmp_path):
    view, vm = opened(tmp_path)
    target = node(view, "content")
    view.window.simulate("touch_start", target, x=20, y=20)
    view.window.advance(600)
    settle(view, 3)
    view.window.simulate("touch_end", target, x=250, y=20)  # lifted beside the menu: fails if the layer stops being modal
    settle(view)
    assert vm.menu.get() is True and vm.log == []


def test_a_held_mouse_button_does_not_open_it(tmp_path):
    view, vm = opened(tmp_path)
    view.window.simulate("pointer_down", node(view, "content"))
    view.window.advance(600)
    settle(view)
    assert vm.menu.get() is False


def test_on_context_and_a_text_input_inside_the_target_win(tmp_path):
    view, vm = opened(tmp_path)
    ask(view, "mine")
    assert vm.log == ["own"] and vm.menu.get() is False
    ask(view, "entry")
    assert vm.menu.get() is False


def test_a_request_that_is_taken_does_not_reach_an_ancestor(tmp_path):
    view, vm = opened(tmp_path)
    ask(view)
    assert vm.log == []


@pytest.mark.parametrize("setup", [lambda vm: vm.items.set([]), lambda vm: vm.disabled.set(True)])
def test_an_empty_menu_or_a_disabled_target_does_nothing_and_the_event_goes_on(tmp_path, setup):
    view, vm = opened(tmp_path, setup=setup)
    ask(view)
    assert vm.menu.get() is False and vm.log == ["outer"]


def test_a_target_that_goes_away_closes_the_menu(tmp_path):
    view, vm = opened(tmp_path)
    ask(view)
    vm.shown.set(False)
    settle(view)
    assert vm.menu.get() is False and surface(view) is None and view._context_at == {}


def test_choosing_a_row_sets_chosen_and_closes(tmp_path):
    view, vm = opened(tmp_path)
    ask(view)
    view.window.simulate("click", view._built.outer["root.menu.surface.row[1].item"])
    settle(view)
    assert vm.picked.get() == "delete" and vm.menu.get() is False


def test_a_name_that_is_no_node_raises(tmp_path):
    with pytest.raises(ValueError, match="context_target 'nothing'"):
        opened(tmp_path, PAGE.replace("Context_Target: file", "Context_Target: nothing"))


#: The page inset from the window's edges, where the layer's own edge margin does not move the menu.
INSET = PAGE.replace("Width: 400, Height: 300 }", "Width: 400, Height: 300, Padding: 24 }")


@pytest.mark.parametrize("way", ["ltr", pytest.param("rtl", marks=pytest.mark.skipif(not direction.supported(), reason="the engine has no right-to-left support"))])
def test_the_keyboard_menu_lines_up_with_the_start_edge_of_the_target(tmp_path, way):
    view, vm = opened(tmp_path, INSET)
    if way == "rtl":
        view.window.root.set(direction="rtl")
        settle(view)
    key(view, "content", "context_menu")
    layer, target = view._built.nodes["root.menu"], node(view, "")
    edge = lambda n: n.get("layout_x") + (n.get("layout_width") if way == "rtl" else 0)  # noqa: E731
    assert vm.menu.get() is True and abs(edge(layer) - edge(target)) <= 1


SWIPE = PAGE.replace("""    Menu {
      Name: menu""", """    SwipeActions {
      Name: row
      End_Actions: <| [{'key': 'a', 'label': 'Archive'}] |>
      Children { Container { Name: face, Style { Width: 300, Height: 56 } } }
    }
    Menu {
      Name: menu""").replace("Context_Target: file", "Context_Target: row")


def test_a_swipe_row_that_is_the_target_yields_to_the_declared_menu(tmp_path):
    view, vm = opened(tmp_path, SWIPE)
    view.window.simulate("secondary_click", view._built.outer["root.row.face"])
    settle(view)
    assert vm.menu.get() is True and view._built.nodes.get("root.row.context_menu.surface") is None


def test_a_submenu_of_a_context_menu_opens_and_is_chosen_from(tmp_path):
    view, vm = opened(tmp_path, setup=lambda vm: vm.items.set([{"value": "share", "label": "Share", "submenu": [{"value": "mail", "label": "Mail"}]}]))
    key(view, "content", "context_menu")
    view.window.simulate("key_down", key="arrow_right")
    settle(view)
    row = view._built.nodes["root.menu.surface.row[0].sub.surface.row[0].item"]
    assert row.get("focused") is True
    view.window.simulate("click", row)
    settle(view)
    assert vm.picked.get() == "mail" and vm.menu.get() is False


def widgets(*items):
    """A window with a focusable box that holds a text input, and a widget menu attached to the box."""
    window = tess_re.Window(width=400, height=300)
    window.root.set(padding_top=0, padding_right=0, padding_bottom=0, padding_left=0, gap=0, align_items="flex_start", flex_direction="vertical")
    box = window.create("box", width=200, height=60, focusable=True)
    entry = window.create("text_input", width=100, height=30)
    box.add_child(entry)
    window.root.add_child(box)
    window.advance(16)
    m = menu(window, list(items) or [("Rename", None)])
    detach = m.attach_context(box)
    return window, box, entry, m, detach


def test_the_widget_menu_opens_at_the_pointer_and_is_not_modal():
    window, box, entry, m, detach = widgets()
    window.simulate("secondary_click", x=150, y=12)
    window.advance(16)
    assert m.is_open and not m._held_modal and (m.node.get("layout_x"), m.node.get("layout_y")) == (150.0, 12.0)
    m.close()
    detach()
    window.simulate("secondary_click", x=150, y=12)
    assert not m.is_open


@pytest.mark.parametrize("pressed", [("context_menu", {}), ("f10", {"shift": True})])
def test_the_menu_keys_open_the_widget_menu_below_the_node_and_escape_returns_the_focus(pressed):
    window, box, entry, m, _ = widgets()
    box.focus()
    window.simulate("key_down", key=pressed[0], **pressed[1])
    window.advance(16)
    assert m.is_open and m.items[0].get("focused") is True and m.node.get("layout_y") >= 60
    window.simulate("key_down", key="escape")
    window.advance(16)
    assert not m.is_open and box.get("focused") is True


def test_a_held_touch_opens_the_widget_menu_and_the_lift_does_not_click():
    window, box, entry, m, _ = widgets()
    clicks = []
    box.on("click", lambda event: clicks.append("click"))
    window.simulate("touch_start", box, x=180, y=20)
    window.advance(600)
    window.simulate("touch_end", box, x=390, y=290)
    window.advance(16)
    assert m.is_open and clicks == []


def test_a_held_touch_on_a_text_input_is_left_to_the_input():
    window, box, entry, m, _ = widgets()
    window.simulate("touch_start", entry, x=10, y=10)
    window.advance(600)
    window.simulate("touch_end", entry, x=10, y=10)
    window.advance(16)
    assert not m.is_open


def test_a_submenu_of_the_widget_menu_works_over_the_modal_layer():
    chosen = []
    window, box, entry, m, _ = widgets(("Share", [("Mail", lambda: chosen.append("mail"))]))
    box.focus()
    window.simulate("key_down", key="context_menu")
    window.advance(16)
    window.simulate("key_down", key="arrow_right")
    window.advance(16)
    assert m.submenus[0].items[0].get("focused") is True
    window.simulate("click", node=m.submenus[0].items[0])
    assert chosen == ["mail"] and not m.is_open


def rows_click(window, row):
    x, y = row.get("layout_x") + 20, row.get("layout_y") + 20
    window.simulate("click", x=x, y=y)


def test_after_a_long_press_the_submenu_rows_take_a_click():
    chosen = []
    window, box, entry, m, _ = widgets(("Share", [("Mail", lambda: chosen.append("mail"))]))
    window.simulate("touch_start", box, x=180, y=20)
    window.advance(600)
    assert m._held_modal
    window.simulate("touch_end", box, x=390, y=290)
    for _ in range(4):
        window.advance(16)
    assert m.is_open and not m._held_modal
    window.simulate("key_down", key="arrow_right")
    window.advance(16)
    rows_click(window, m.submenus[0].items[0])
    assert chosen == ["mail"]


def test_after_a_long_press_the_submenu_rows_of_a_view_menu_take_a_click(tmp_path):
    view, vm = opened(tmp_path, setup=lambda vm: vm.items.set([{"value": "share", "label": "Share", "submenu": [{"value": "mail", "label": "Mail"}]}]))
    target = node(view, "content")
    view.window.simulate("touch_start", target, x=20, y=20)
    view.window.advance(600)
    settle(view, 3)
    view.window.simulate("touch_end", target, x=250, y=20)
    settle(view)
    assert vm.menu.get() is True and surface(view) is not None and vm.log == []
    view._built.nodes["root.menu.surface.row[0].parent_item"].focus()
    view.window.simulate("key_down", key="arrow_right")
    settle(view)
    rows_click(view.window, view._built.nodes["root.menu.surface.row[0].sub.surface.row[0].item"])
    settle(view)
    assert vm.picked.get() == "mail" and vm.menu.get() is False
