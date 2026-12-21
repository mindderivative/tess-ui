"""Right to left, the keys: in a subtree that runs right to left the horizontal arrows mean the other way (`tess_ui.direction.step_key`). A focus group, a tab bar, a slider,
a menu's submenus and a tree's expanders; Up, Down, Home and End stay, and left to right is as it was. Needs an engine with right-to-left support (skipped without one)."""

import pytest

from test_menu import opened as menu_opened
from test_menu_nested_keys import DEEP_ITEMS, SHARE, L2, focused as layer_focus, layers
from test_slider import SLIDER, control, opened as slider_opened
from test_tabs import BARE, opened as tabs_opened, settle as settle_tabs, tab
from test_tree import opened as tree_opened
from test_tree_characterisation import key as tree_key, labels, row as tree_row
from tess_ui import App
from tests._engine import needs_direction

pytestmark = needs_direction

GROUP = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Width: 300, Height: 100 }
  Children {
    Container {
      Name: g
      Direction: %s
      Focus_Group: %s
      Style { Width: 300, Height: 40 }
      Children {
        Button { Name: a, Label: One }
        Button { Name: b, Label: Two }
        Button { Name: c, Label: Three }
      }
    }
  }
}
"""


def set_direction(view, value, settle=8):
    view.window.root.set(direction=value)
    for _ in range(settle):
        view.window.advance(16)


def press(view, name, settle=4):
    view.window.simulate("key_down", key=name)
    for _ in range(settle):
        view.window.advance(16)


def group(tmp_path, way, mode="horizontal"):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(GROUP % (way, mode))
    app = App(root=tmp_path, width=300, height=100)
    view = app.open_view("Main")
    app.show("main")
    view.window.advance(50)
    return view


def at(view):
    return [name for name in "abc" if view.node(f"root.g.{name}").get("focused")]


@pytest.mark.parametrize("mode", ["horizontal", "both"])
def test_left_is_the_next_item_of_a_focus_group_in_rtl_and_right_the_previous(tmp_path, mode):
    view = group(tmp_path, "rtl", mode)
    view.node("root.g.b").focus()
    press(view, "arrow_left")
    assert at(view) == ["c"]
    press(view, "arrow_right")
    press(view, "arrow_right")
    assert at(view) == ["a"]


def test_right_is_still_the_next_item_in_ltr(tmp_path):
    view = group(tmp_path, "ltr")
    view.node("root.g.b").focus()
    press(view, "arrow_right")
    assert at(view) == ["c"]
    press(view, "arrow_left")
    press(view, "arrow_left")
    assert at(view) == ["a"]


def test_home_end_up_and_down_do_not_follow_the_direction(tmp_path):
    view = group(tmp_path, "rtl", "both")
    view.node("root.g.b").focus()
    press(view, "end")
    assert at(view) == ["c"]
    press(view, "home")
    assert at(view) == ["a"]
    press(view, "arrow_down")
    assert at(view) == ["b"]


def test_left_moves_to_the_next_tab_in_an_rtl_bar(tmp_path):
    view, _ = tabs_opened(tmp_path, BARE)
    set_direction(view, "rtl")
    tab(view, "a").focus()
    settle_tabs(view)
    press(view, "arrow_left")
    assert tab(view, "b").get("focused") is True
    press(view, "arrow_right")
    assert tab(view, "a").get("focused") is True


def test_right_moves_to_the_next_tab_in_an_ltr_bar(tmp_path):
    view, _ = tabs_opened(tmp_path, BARE)
    tab(view, "a").focus()
    settle_tabs(view)
    press(view, "arrow_right")
    assert tab(view, "b").get("focused") is True


def test_left_raises_a_slider_in_rtl_and_right_lowers_it(tmp_path):
    view, _ = slider_opened(tmp_path, SLIDER % "")
    set_direction(view, "rtl")
    view.node("root.s").focus()
    start = control(view).value.get()
    press(view, "arrow_left")
    assert control(view).value.get() > start
    press(view, "arrow_right")
    press(view, "arrow_right")
    assert control(view).value.get() < start


def test_right_raises_a_slider_in_ltr(tmp_path):
    view, _ = slider_opened(tmp_path, SLIDER % "")
    view.node("root.s").focus()
    start = control(view).value.get()
    press(view, "arrow_right")
    assert control(view).value.get() > start


def test_left_opens_a_submenu_in_rtl_and_right_closes_it(tmp_path):
    view, _ = menu_opened(tmp_path, items=DEEP_ITEMS)
    set_direction(view, "rtl")
    view.node(SHARE).focus()
    press(view, "arrow_left", 8)
    assert layers(view)[-1] == L2 and layer_focus(view) == [f"{L2}.surface.row[0].item"]
    press(view, "arrow_left", 8)  # not a way out of the submenu
    assert layers(view)[-1] == L2
    press(view, "arrow_right", 8)
    assert L2 not in layers(view) and layer_focus(view) == [SHARE]


def test_right_does_not_open_a_submenu_in_rtl(tmp_path):
    view, _ = menu_opened(tmp_path, items=DEEP_ITEMS)
    set_direction(view, "rtl")
    view.node(SHARE).focus()
    press(view, "arrow_right", 8)
    assert L2 not in layers(view)


def test_left_opens_a_branch_in_rtl_and_right_closes_it(tmp_path):
    view, vm = tree_opened(tmp_path)
    set_direction(view, "rtl")
    tree_row(view, "Pictures").focus()
    assert "Holiday" not in labels(view)
    tree_key(view, "arrow_left")
    assert "Holiday" in labels(view)
    tree_key(view, "arrow_right")
    assert "Holiday" not in labels(view)


def test_right_still_opens_a_branch_in_ltr(tmp_path):
    view, vm = tree_opened(tmp_path)
    tree_row(view, "Pictures").focus()
    tree_key(view, "arrow_right")
    assert "Holiday" in labels(view)
    tree_key(view, "arrow_left")
    assert "Holiday" not in labels(view)
