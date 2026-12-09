"""#168, #169: the Material 3 menu -- items with icons, shortcuts and checks, dividers and headings, submenus, the keyboard."""

import pytest

from tess_ui import App, Signal, ViewModel, tokens
from tess_ui.shipped import shipped_views

ITEMS = """Items {
      Item { Value: cut, Label: Cut, Shortcut: "Ctrl+X" }
      Item { Value: copy, Label: Copy, Icon: content_copy }
      Item { Divider: true }
      Item { Heading: Share }
      Item { Value: paste, Label: Paste, Disabled: true }
      Item { Value: share, Label: Share, Submenu { Item { Value: mail, Label: Mail } Item { Value: link, Label: Link } } }
    }"""


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.open = Signal(False)
        self.chosen = Signal("")
        self.checks = Signal(["bold"])
        self.picked = Signal("b")
        self.log = []

    def noted(self):
        self.log.append("picked")


def opened(tmp_path, props="", items=ITEMS, show=True):
    (tmp_path / "Views").mkdir(exist_ok=True)
    lines = "\n    ".join(props.split(", ")) if props else ""
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
---
Container {{
  Name: main
  Style {{ Width: 600, Height: 500 }}
  Children {{
    Button {{
      Name: btn
      Label: Open
      Handlers {{ On_Click {{ Set {{ Target: open, Value: <| True |> }} }} }}
    }}
    Menu {{
      Name: m
      Open: <| open |>
      Anchor: btn
      Chosen: <| chosen |>
      {items}
      {lines}
    }}
  }}
}}
""")
    app = App(root=tmp_path, width=600, height=500)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    app.show("main")
    settle(view, 4)
    if show:
        vm.open.set(True)
        settle(view, 8)
    return view, vm


def role(view, name):
    return (view._scheme or tokens.BASELINE)[name]


def settle(view, n=20):
    for _ in range(n):
        view.window.advance(16)


def row(view, i, part="item"):
    return view.node(f"root.m.surface.row[{i}].{part}")


def surface(view):
    return view.node("root.m.surface")


def test_it_is_shipped():
    assert {"Menu", "MenuItem"} <= set(shipped_views())


def test_it_opens_below_its_button_as_a_surface_container_with_4_pixel_corners_at_level_two(tmp_path):
    view, vm = opened(tmp_path, show=False)
    assert not view._shown_layers
    vm.open.set(True)
    settle(view, 8)
    s, btn = surface(view), view.node("root.btn")
    assert view._shown_layers and s.get("layout_y") == btn.get("layout_y") + btn.get("layout_height") and s.get("layout_x") == max(btn.get("layout_x"), tokens.LAYER_VIEWPORT_MARGIN)  # shifted in from the window edge
    assert s.get("fill") == role(view, "surface_container") and s.get("corner_radius") == 4.0 and s.get("shadows") == tokens.elevation_shadows(2) and s.get("layout_width") == 200.0
    assert s.get("role") == "menu"


def test_the_items_are_48_tall_with_8_pixels_above_and_below(tmp_path):
    view, _ = opened(tmp_path)
    first = row(view, 0)
    assert first.get("layout_height") == 48.0 and first.get("layout_y") == surface(view).get("layout_y") + 8
    assert row(view, 1).get("layout_y") == first.get("layout_y") + 48


def test_an_item_has_its_label_shortcut_and_icon(tmp_path):
    view, _ = opened(tmp_path)
    assert row(view, 0, "item.label").get("text") == "Cut" and row(view, 0, "item.trailing").get("text") == "Ctrl+X"
    assert view._built.specs["root.m.surface.row[1].item.lead"]["icon"] == {"name": "content_copy"}


def test_a_divider_and_a_heading_are_rows_that_are_not_items(tmp_path):
    view, _ = opened(tmp_path)
    assert "root.m.surface.row[2].divider" in view._built.specs and "root.m.surface.row[2].item" not in view._built.specs
    heading = view.node("root.m.surface.row[3].heading")
    assert heading.get("text") == "Share" and heading.get("fill") == role(view, "on_surface_variant") and "root.m.surface.row[3].item" not in view._built.specs


def test_pressing_an_item_chooses_it_and_closes_the_menu(tmp_path):
    view, vm = opened(tmp_path)
    view.window.simulate("click", node=row(view, 1))
    settle(view, 6)
    assert vm.chosen.get() == "copy" and vm.open.get() is False and not view._shown_layers


def test_a_disabled_item_does_not_respond(tmp_path):
    view, vm = opened(tmp_path)
    view.window.simulate("click", node=row(view, 4))
    settle(view, 6)
    assert vm.chosen.get() == "" and vm.open.get() is True and row(view, 4).get("disabled") is True


def test_escape_and_a_press_outside_close_it_without_choosing(tmp_path):
    view, vm = opened(tmp_path)
    view.window.simulate("key_down", key="escape")
    settle(view, 6)
    assert vm.open.get() is False and vm.chosen.get() == ""
    vm.open.set(True)
    settle(view, 8)
    view.window.simulate("pointer_down", x=550, y=450)
    settle(view, 6)
    assert vm.open.get() is False


def test_on_pick_runs_after_an_item_is_chosen(tmp_path):
    view, vm = opened(tmp_path, "On_Pick: noted")
    view.window.simulate("click", node=row(view, 0))
    settle(view, 6)
    assert vm.log == ["picked"]


def test_the_arrows_move_between_items_and_one_tab_stop(tmp_path):
    view, _ = opened(tmp_path)
    tab = [row(view, 0).get("tab_index"), row(view, 1).get("tab_index"), row(view, 5, "parent_item").get("tab_index")]
    assert tab.count(0) == 1
    row(view, 0).focus()
    view.window.simulate("key_down", key="arrow_down")
    settle(view, 4)
    assert row(view, 1).get("focused") is True


def test_enter_on_a_focused_item_chooses_it(tmp_path):
    view, vm = opened(tmp_path)
    row(view, 1).focus()
    settle(view, 2)
    view.window.simulate("key_down", key="enter")
    settle(view, 6)
    assert vm.chosen.get() == "copy"


def test_check_mode_flips_the_checks_and_shows_them(tmp_path):
    items = "Items { Item { Value: bold, Label: Bold } Item { Value: italic, Label: Italic } }"
    view, vm = opened(tmp_path, "Mode: check, Checks: <| checks |>", items)
    assert row(view, 0).get("checked") is True and row(view, 1).get("checked") is False
    view.window.simulate("click", node=row(view, 1))
    settle(view, 6)
    assert vm.checks.get() == ["bold", "italic"]
    vm.open.set(True)
    settle(view, 8)
    assert row(view, 1).get("checked") is True
    view.window.simulate("click", node=row(view, 0))
    settle(view, 6)
    assert vm.checks.get() == ["italic"]


def test_radio_mode_keeps_one_checked(tmp_path):
    items = "Items { Item { Value: a, Label: A } Item { Value: b, Label: B } Item { Value: c, Label: C } }"
    view, vm = opened(tmp_path, "Mode: radio, Selected: <| picked |>", items)
    assert [row(view, i).get("checked") for i in range(3)] == [False, True, False]
    view.window.simulate("click", node=row(view, 2))
    settle(view, 6)
    assert vm.picked.get() == "c"


def test_an_item_with_a_submenu_has_a_chevron_and_opens_another_menu_beside_it(tmp_path):
    view, vm = opened(tmp_path)
    parent = row(view, 5, "parent_item")
    assert parent.get("expanded") is False and "root.m.surface.row[5].parent_item.chevron" in view._built.specs
    assert len(view._shown_layers) == 1
    view.window.simulate("click", node=parent)
    settle(view, 8)
    sub = view.node("root.m.surface.row[5].sub.surface")
    assert len(view._shown_layers) == 2
    assert parent.get("expanded") is True and (sub.get("role"), sub.get("label")) == ("menu", "Share")
    assert sub.get("layout_x") >= parent.get("layout_x") + parent.get("layout_width") - 1 and abs(sub.get("layout_y") - parent.get("layout_y")) <= 12


def test_the_right_arrow_opens_a_submenu_too(tmp_path):
    view, _ = opened(tmp_path)
    row(view, 5, "parent_item").focus()
    settle(view, 2)
    view.window.simulate("key_down", key="arrow_right")
    settle(view, 8)
    assert len(view._shown_layers) == 2


def test_choosing_in_a_submenu_sets_chosen_and_closes_both_menus(tmp_path):
    view, vm = opened(tmp_path)
    view.window.simulate("click", node=row(view, 5, "parent_item"))
    settle(view, 8)
    view.window.simulate("click", node=view.node("root.m.surface.row[5].sub.surface.row[1].item"))
    settle(view, 8)
    assert vm.chosen.get() == "link" and vm.open.get() is False and not view._shown_layers


def test_escape_closes_the_submenu_first(tmp_path):
    view, vm = opened(tmp_path)
    view.window.simulate("click", node=row(view, 5, "parent_item"))
    settle(view, 8)
    view.window.simulate("key_down", key="escape")
    settle(view, 6)
    assert len(view._shown_layers) == 1 and vm.open.get() is True
    view.window.simulate("click", node=row(view, 5, "parent_item"))
    settle(view, 8)
    assert len(view._shown_layers) == 2  # it can be opened again


def test_the_width_is_held_between_112_and_280(tmp_path):
    view, _ = opened(tmp_path, "Width: 900")
    assert surface(view).get("layout_width") == 280.0
    (tmp_path / "n").mkdir()
    narrow, _ = opened(tmp_path / "n", "Width: 10")
    assert surface(narrow).get("layout_width") == 112.0


def test_the_menu_is_named_by_its_label_and_its_items_say_what_they_are(tmp_path):
    view, _ = opened(tmp_path, "Label: File actions")
    assert (surface(view).get("role"), surface(view).get("label")) == ("menu", "File actions")
    cut, paste = row(view, 0), row(view, 4)
    assert (cut.get("role"), cut.get("label"), cut.get("checked"), cut.get("expanded")) == ("menuitem", "Cut", None, None)
    assert paste.get("label") == "Paste" and paste.get("disabled") is True and not paste.get("focusable")
    assert row(view, 5, "parent_item").get("label") == "Share"
    assert row(view, 2, "divider").get("role") != "menuitem" and not row(view, 3, "heading").get("focusable")


def test_check_and_radio_items_expose_checked(tmp_path):
    items = "Items { Item { Value: a, Label: A } Item { Value: b, Label: B } }"
    view, _ = opened(tmp_path, "Mode: check, Checks: <| checks |>", items)
    assert [(row(view, i).get("role"), row(view, i).get("checked")) for i in range(2)] == [("menuitem", False), ("menuitem", False)]
    (tmp_path / "r").mkdir()
    view, _ = opened(tmp_path / "r", "Mode: radio, Selected: <| picked |>", items)
    assert [row(view, i).get("checked") for i in range(2)] == [False, True]
