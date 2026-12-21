"""Right to left, the rest: the tab bar's indicator and scrolling, a text field's leading icon and floating label, a title bar's order, the file browser's Alt+Arrow keys, and where an overlay
or an anchored node sits when `start` and `end` are asked of an anchor that runs right to left. Needs an engine with right-to-left support (skipped without one)."""

import os

import pytest

from test_file_dialog import ctl, key, opened as dialog_opened, pick, settle as dialog_settle, tree
from test_tabs import indicator, opened as tabs_opened, settle as settle_tabs, tab
from test_title_bar import _app_with
from tess_ui import App, direction
from tests._engine import needs_direction

pytestmark = needs_direction

FEW = "Tabs { Name: t, Tabs { Item { Value: a, Label: One } Item { Value: b, Label: Two } Item { Value: c, Label: Three } }, Selected: b }"
MANY = "Tabs { Name: t, Tabs { " + " ".join(f"Item {{ Value: v{i}, Label: Label number {i} }}" for i in range(12)) + " }, Selected: %s }"


@pytest.mark.parametrize("way", ["ltr", "rtl"])
def test_the_indicator_is_under_the_selected_tab_of_a_bar_that_does_not_fill_its_width(tmp_path, way):
    view, _ = tabs_opened(tmp_path, FEW, direction=way)
    settle_tabs(view)
    assert indicator(view).get("layout_x") == tab(view, "b").get("layout_x") + 12  # the primary indicator is the tab less 12 on each side
    assert indicator(view).get("layout_width") == tab(view, "b").get("layout_width") - 24


def test_a_bar_of_few_tabs_starts_at_the_right_in_rtl_and_the_first_tab_is_the_rightmost(tmp_path):
    view, _ = tabs_opened(tmp_path, FEW, direction="rtl")
    settle_tabs(view)
    bar = view._built.outer["root.t.bar"]
    xs = [tab(view, v).get("layout_x") for v in "abc"]
    assert xs == sorted(xs, reverse=True)
    assert tab(view, "a").get("layout_x") + tab(view, "a").get("layout_width") == bar.get("layout_x") + bar.get("layout_width")


@pytest.mark.parametrize("way", ["ltr", "rtl"])
@pytest.mark.parametrize("chosen", ["v0", "v11"])
def test_the_indicator_follows_the_tab_and_the_bar_scrolls_it_into_view_in_either_direction(tmp_path, way, chosen):
    view, _ = tabs_opened(tmp_path, MANY % chosen, direction=way)
    settle_tabs(view)
    bar = view._built.outer["root.t.bar"]
    node = tab(view, chosen)
    assert indicator(view).get("layout_x") == node.get("layout_x") + 12
    assert bar.get("layout_x") <= node.get("layout_x") and node.get("layout_x") + node.get("layout_width") <= bar.get("layout_x") + bar.get("layout_width")  # the chosen tab is in view


def test_ltr_keeps_the_pixels_of_the_tab_bar(tmp_path):
    view, _ = tabs_opened(tmp_path, FEW, direction="ltr")
    settle_tabs(view)
    assert [tab(view, v).get("layout_x") for v in "abc"] == [0.0, 120.0, 240.0] and indicator(view).get("layout_x") == 132.0


FIELD = "TextField { Name: f, Label: Name, Leading: search, Trailing: close, Style { Width: 300 } }"


def test_a_text_fields_leading_icon_is_on_the_right_and_its_label_starts_with_the_text_in_rtl(tmp_path):
    view, _ = tabs_opened(tmp_path, FIELD, direction="rtl")
    settle_tabs(view)
    box, lead, trail, field, label = (view.node(f"root.f.box{s}") for s in ("", ".leading_icon", ".trailing_icon", ".body.input", ".label_box"))
    assert lead.get("layout_x") > field.get("layout_x") > trail.get("layout_x")
    assert box.get("layout_x") + box.get("layout_width") - (lead.get("layout_x") + lead.get("layout_width")) == 16  # 16 in from the right edge
    assert label.get("layout_x") + label.get("layout_width") == field.get("layout_x") + field.get("layout_width")  # the label ends where the text starts


def test_a_text_fields_leading_icon_is_on_the_left_in_ltr(tmp_path):
    view, _ = tabs_opened(tmp_path, FIELD, direction="ltr")
    settle_tabs(view)
    lead, field, trail, label = (view.node(f"root.f.box{s}") for s in (".leading_icon", ".body.input", ".trailing_icon", ".label_box"))
    assert lead.get("layout_x") < field.get("layout_x") < trail.get("layout_x")
    assert label.get("layout_x") == field.get("layout_x")  # the label starts where the text does


def test_a_title_bar_starts_at_the_right_and_keeps_its_buttons_at_the_far_end_in_rtl(tmp_path):
    bar = "    TitleBar { Name: bar, Title: Notes, Icon: home, Style { Width: 600 } }\n"
    for name in ("l", "r"):
        (tmp_path / name).mkdir()
    _, ltr = _app_with(tmp_path / "l", bar)
    _, rtl = _app_with(tmp_path / "r", bar, direction="rtl")

    def x(view, name):
        return view.node(f"root.bar.{name}").get("layout_x")

    assert x(ltr, "icon") < x(ltr, "close")
    assert x(rtl, "icon") > x(rtl, "close")
    icon, bar_node = rtl.node("root.bar.icon"), rtl.node("root.bar")
    from_right = bar_node.get("layout_x") + bar_node.get("layout_width") - (icon.get("layout_x") + icon.get("layout_width"))
    assert from_right == x(ltr, "icon") - ltr.node("root.bar").get("layout_x")  # the same room before the icon on the side the bar starts at (the padding, and the gap after the macOS inset)


def test_alt_and_the_arrow_toward_the_start_goes_back_in_a_file_browser_in_rtl(tmp_path):
    base = tree(tmp_path)
    view, _ = dialog_opened(tmp_path, f'Start: "{base}"')
    view.window.root.set(direction="rtl")
    dialog_settle(view)
    pick(view, "Alpha")
    pick(view, "Alpha")
    assert ctl(view).folder.get() == str(base / "Alpha")
    key(view, "arrow_left", alt=True)  # Left is the way forward in rtl: it does not go back
    assert ctl(view).folder.get() == str(base / "Alpha")
    key(view, "arrow_right", alt=True)
    assert ctl(view).folder.get() == str(base)
    key(view, "arrow_left", alt=True)
    assert os.path.basename(ctl(view).folder.get()) == "Alpha"


PLACED = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Width: 400, Height: 300 }
  Children {
    Container {
      Name: scope
      Direction: %s
      Style { Position: absolute, X: 0, Y: 0, Width: 400, Height: 300 }
      Children {
        Rect { Name: target, Style { Position: absolute, X: 150, Y: 100, Width: 60, Height: 40, Background: primary } }
        Rect { Name: corner, Style { Anchor: target, Placement: top_end, Width: 12, Height: 12, Background: error } }
        Overlay {
          Name: tag
          Anchor: target
          Placement: %s
          Open: true
          Dismissible: false
          Children { Rect { Name: dot, Style { Width: 12, Height: 12, Background: error } } }
        }
      }
    }
  }
}
"""


def placed(tmp_path, way, side):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(PLACED % (way, side))
    app = App(root=tmp_path, width=400, height=300)
    view = app.open_view("Main")
    app.show("main")
    view.window.advance(40)
    return view


def beside(view):
    """-1 when the overlay's dot is left of the target, 1 when it is right of it."""
    dot, target = view.node("root.scope.tag.dot"), view.node("root.scope.target")
    return -1 if dot.get("layout_x") < target.get("layout_x") else 1


@pytest.mark.parametrize("way, side, wanted", [("ltr", "start", -1), ("ltr", "end", 1), ("rtl", "start", 1), ("rtl", "end", -1)])
def test_start_and_end_of_an_overlay_are_the_sides_the_anchor_reads(tmp_path, way, side, wanted):
    assert beside(placed(tmp_path, way, side)) == wanted


@pytest.mark.parametrize("way, right_of_center", [("ltr", True), ("rtl", False)])
def test_the_end_corner_of_an_anchored_node_follows_the_direction(tmp_path, way, right_of_center):
    view = placed(tmp_path, way, "below")
    corner, target = view.node("root.scope.corner"), view.node("root.scope.target")
    center = corner.get("layout_x") + corner.get("layout_width") / 2
    assert (center > target.get("layout_x") + target.get("layout_width") / 2) == right_of_center


def test_a_layer_takes_the_direction_of_its_anchor_not_the_windows(tmp_path):
    (tmp_path / "r").mkdir()
    (tmp_path / "l").mkdir()
    assert placed(tmp_path / "r", "rtl", "below").node("root.scope.tag.dot").get("resolved_direction") == "rtl"
    assert placed(tmp_path / "l", "ltr", "below").node("root.scope.tag.dot").get("resolved_direction") == "ltr"


def test_place_leaves_below_above_and_center_and_every_ltr_placement_as_they_are():
    class Node:
        def __init__(self, way):
            self.way = way

        def get(self, name):
            return self.way

    rtl, ltr = Node("rtl"), Node("ltr")
    assert [direction.place(p, rtl) for p in ("below", "above", "center", "start", "end", "top_start", "bottom_end")] == ["below", "above", "center", "end", "start", "top_end", "bottom_start"]
    assert [direction.place(p, ltr) for p in ("below", "start", "top_end")] == ["below", "start", "top_end"]
    assert direction.place("start", None) == "start"
