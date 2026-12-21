"""Right to left, the spacing of the shipped views: the leading side of a list item, a menu item, a chip, a divider and a slider is the right in a right-to-left subtree and the left otherwise.
Left to right looks the same on an engine with right-to-left support and on one without; right to left needs one (without it the views lay out as left to right)."""

import pytest

from tess_ui import App
from tests._engine import has_direction, needs_direction

BODY = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Width: 400, Height: 300, Flex_Direction: vertical, Align_Content: top_left }
  Children {
    ListItem { Name: li, Headline: Hello, Leading_Icon: home, Style { Width: 300 } }
    Chip { Name: chip, Label: Filter, Icon: home }
    MenuItem { Name: mi, Label: Open, Icon: home, Trailing_Text: "Ctrl+O" }
    Divider { Name: dv, Variant: inset, Style { Width: 300 } }
  }
}
"""


def opened(tmp_path, way):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(BODY)
    app = App(root=tmp_path, width=400, height=300, direction=way)
    view = app.open_view("Main")
    app.show("main")
    view.window.advance(50)
    return view


def x(view, path):
    return view.node(path).get("layout_x")


def right(view, path):
    return x(view, path) + view.node(path).get("layout_width")


PAIRS = [("root.li.leading_icon", "root.li.text"), ("root.chip.icon", "root.chip.label"), ("root.mi.lead", "root.mi.label")]


@pytest.mark.parametrize("icon, text", PAIRS)
def test_the_leading_icon_is_left_of_the_text_in_ltr(tmp_path, icon, text):
    view = opened(tmp_path, "ltr")
    assert x(view, icon) < x(view, text)


def test_ltr_keeps_the_pixels_it_always_had(tmp_path):
    view = opened(tmp_path, "ltr")
    assert (x(view, "root.li.leading_icon"), x(view, "root.li.text")) == (16, 56)  # 16 in from the left, then the icon and a 16 gap
    assert (x(view, "root.chip.icon"), x(view, "root.chip.label")) == (8, 34)
    assert (x(view, "root.mi.lead"), x(view, "root.mi.label"), x(view, "root.mi.trailing")) == (12, 48, 348)
    assert x(view, "root.dv") == 16  # an inset divider starts 16 in from the left


@needs_direction
@pytest.mark.parametrize("icon, text", PAIRS)
def test_the_leading_icon_is_right_of_the_text_in_rtl(tmp_path, icon, text):
    view = opened(tmp_path, "rtl")
    assert x(view, icon) > x(view, text)


@needs_direction
def test_rtl_mirrors_the_gaps_and_the_trailing_text(tmp_path):
    view = opened(tmp_path, "rtl")
    assert 400 - right(view, "root.li.leading_icon") == 16  # 16 in from the right
    assert 400 - right(view, "root.chip.icon") == 8
    assert 400 - right(view, "root.mi.lead") == 12
    assert x(view, "root.mi.trailing") == 12  # the shortcut text is at the left end
    assert right(view, "root.dv") == 400 - 16  # an inset divider starts 16 in from the right


@pytest.mark.skipif(has_direction, reason="only an engine with no right-to-left support lays an rtl app out as ltr")
def test_an_engine_without_right_to_left_lays_an_rtl_app_out_as_ltr(tmp_path):
    view = opened(tmp_path, "rtl")
    assert (x(view, "root.li.leading_icon"), x(view, "root.li.text")) == (16, 56)
    assert (x(view, "root.mi.lead"), x(view, "root.mi.label"), x(view, "root.mi.trailing")) == (12, 48, 348)
    assert x(view, "root.dv") == 16


def centers(view):
    from test_slider import control

    c = control(view)
    return c.handle.get("layout_x") + c.handle.get("layout_width") / 2, c.node.get("layout_x") + c.node.get("layout_width") / 2


def test_a_low_slider_has_its_handle_left_of_the_middle_in_ltr(tmp_path):
    from test_slider import SLIDER, opened as slider_opened

    view, _ = slider_opened(tmp_path, SLIDER % "")  # 30 of 100
    handle, middle = centers(view)
    assert handle < middle


@needs_direction
def test_a_low_slider_has_its_handle_right_of_the_middle_in_rtl(tmp_path):
    from test_slider import SLIDER, opened as slider_opened

    view, _ = slider_opened(tmp_path, SLIDER % "")
    view.window.root.set(direction="rtl")
    view.window.advance(32)
    handle, middle = centers(view)
    assert handle > middle


def press_at(view, side):
    from test_slider import control

    node = control(view).node
    edge = node.get("layout_x") + (8 if side == "left" else node.get("layout_width") - 8)
    view.window.simulate("pointer_down", x=edge, y=node.get("layout_y") + 24)
    view.window.advance(16)
    view.window.simulate("pointer_up", x=edge, y=node.get("layout_y") + 24)
    view.window.advance(16)
    return control(view).value.get()


@needs_direction
def test_a_press_at_the_left_end_of_an_rtl_slider_is_its_largest_value(tmp_path):
    from test_slider import SLIDER, opened as slider_opened

    view, _ = slider_opened(tmp_path, SLIDER % "")
    view.window.root.set(direction="rtl")
    view.window.advance(32)
    assert press_at(view, "left") == 100.0 and press_at(view, "right") == 0.0


def test_a_press_at_the_left_end_of_an_ltr_slider_is_its_smallest_value(tmp_path):
    from test_slider import SLIDER, opened as slider_opened

    view, _ = slider_opened(tmp_path, SLIDER % "")
    assert press_at(view, "left") == 0.0 and press_at(view, "right") == 100.0
