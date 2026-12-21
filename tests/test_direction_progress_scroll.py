"""Right to left, AC-DIR-9 (a progress bar fills from the start edge, a slider's thumb is that far from the right and Right Arrow lowers it) and AC-DIR-5 (a horizontal scroll view starts at its
right end, Home goes there and End to the left end). Needs an engine with right-to-left support (skipped without one)."""

import pytest

from tests._engine import needs_direction
from tests._mirror import mirror_widget, mirrored_pixels, open_widget

pytestmark = needs_direction


def fill(view, name="p"):
    """The visible part of a determinate bar: the bar's rectangle (it is slid out of the track by the unfilled share) cut to the track, as `(left, right)` in the window."""
    control = view._built.controls[f"root.{name}"]
    track = view.node(f"root.{name}")
    left, right = track.get("layout_x"), track.get("layout_x") + track.get("layout_width")
    bar_left = control.bar.get("layout_x")
    return max(left, bar_left), min(right, bar_left + control.bar.get("layout_width")), left, right


@pytest.mark.parametrize("way", ["ltr", "rtl"])
def test_a_progress_bar_at_30_percent_fills_30_percent_from_the_start_edge(tmp_path, way):
    view = open_widget(tmp_path, "LinearProgress { Name: p, Value: 0.3, Style { Width: 200 } }", way)
    low, high, left, right = fill(view)
    assert high - low == pytest.approx(60.0, abs=0.5)
    assert (low if way == "ltr" else high) == pytest.approx(left if way == "ltr" else right, abs=0.5)  # it starts at the start edge


@pytest.mark.parametrize("way", ["ltr", "rtl"])
def test_the_fill_keeps_the_start_edge_as_the_value_grows(tmp_path, way):
    view = open_widget(tmp_path, "LinearProgress { Name: p, Value: <| v |>, Style { Width: 200 } }", way, state={"v": 0.3})
    view.window.advance(16)
    for value, width in ((0.0, 0.0), (0.5, 100.0), (1.0, 200.0)):
        view._app.bindings.viewmodel_for("main").v.set(value)
        for _ in range(40):
            view.window.advance(16)
        low, high, left, right = fill(view)
        assert max(high - low, 0.0) == pytest.approx(width, abs=0.5)
        if width:
            assert (low if way == "ltr" else high) == pytest.approx(left if way == "ltr" else right, abs=0.5)


def test_a_linear_progress_with_a_stop_indicator_and_a_buffer_is_the_mirror_image_in_rtl(tmp_path):
    mirror_widget(tmp_path, "LinearProgress { Name: p, Value: 0.3, Buffer: 0.6, Stop_Indicator: true, Style { Width: 200 } }")


@pytest.mark.parametrize("props", ["Value: 0.3", "Value: 0.3, Buffer: 0.6, Stop_Indicator: true", "Value: 0.7, Thickness: 8"])
def test_a_linear_progress_is_painted_as_the_mirror_image(tmp_path, props):
    assert mirrored_pixels(lambda way: open_widget(tmp_path, f"LinearProgress {{ Name: p, {props}, Style {{ Width: 100, Margin_Start: 10 }} }}", way, width=140, height=40)) == 0


SLIDER = "Slider { Name: s, Min: 0, Max: 100, Value: 30, Style { Width: 220 } }"


def thumb(view):
    control = view._built.controls["root.s"]
    track = view.node("root.s")
    center = control.handle.get("layout_x") + control.handle.get("layout_width") / 2
    return control, track, center


def test_a_slider_thumb_at_30_percent_is_30_percent_from_the_left_in_ltr(tmp_path):
    control, track, center = thumb(open_widget(tmp_path, SLIDER, "ltr"))
    assert center == pytest.approx(track.get("layout_x") + control._edge + 0.3 * control._span, abs=0.5)


def test_a_slider_thumb_at_30_percent_is_30_percent_from_the_right_in_rtl(tmp_path):
    control, track, center = thumb(open_widget(tmp_path, SLIDER, "rtl"))
    assert center == pytest.approx(track.get("layout_x") + track.get("layout_width") - control._edge - 0.3 * control._span, abs=0.5)


@pytest.mark.parametrize(("way", "lowers"), [("ltr", "arrow_left"), ("rtl", "arrow_right")])
def test_the_arrow_toward_the_start_edge_lowers_a_slider_and_the_other_raises_it(tmp_path, way, lowers):
    view = open_widget(tmp_path, SLIDER, way)
    control = view._built.controls["root.s"]
    view.node("root.s").focus()
    raises = "arrow_left" if lowers == "arrow_right" else "arrow_right"
    view.window.simulate("key_down", key=lowers)
    assert control.value.get() < 30
    view.window.simulate("key_down", key=raises)
    view.window.simulate("key_down", key=raises)
    assert control.value.get() > 30


STRIP = """ScrollView { Name: sv, Orientation: horizontal, Style { Width: 200, Height: 60, Flex_Direction: horizontal }, Children {
      Rect { Name: a, Style { Width: 100, Height: 40, Background: primary } }
      Rect { Name: b, Style { Width: 100, Height: 40, Background: secondary } }
      Rect { Name: c, Style { Width: 100, Height: 40, Background: tertiary } }
      Rect { Name: d, Style { Width: 100, Height: 40, Background: error } }
      Rect { Name: e, Style { Width: 100, Height: 40, Background: outline } } } }"""


def strip(tmp_path, way):
    view = open_widget(tmp_path, STRIP, way, width=300)
    view._built.outer["root.sv"].focus()
    return view


def press(view, key):
    view.window.simulate("key_down", key=key)
    for _ in range(12):
        view.window.advance(16)


def seen(view):
    """The names of the items inside the viewport and the offset, in the order they are drawn from the viewport's start edge."""
    scroll = view._built.outer["root.sv"]
    left, right = scroll.get("layout_x"), scroll.get("layout_x") + scroll.get("layout_width")
    items = {n: view.node(f"root.sv.{n}").get("layout_x") for n in "abcde"}
    inside = [n for n, x in items.items() if x >= left and x + 100 <= right]
    return sorted(inside, key=lambda n: items[n], reverse=scroll.get("resolved_direction") == "rtl"), scroll.get("scroll_offset")


def test_a_horizontal_scroll_view_starts_at_the_left_end_in_ltr_and_home_goes_there(tmp_path):
    view = strip(tmp_path, "ltr")
    assert seen(view) == (["a", "b"], 0.0)
    press(view, "end")
    assert seen(view) == (["d", "e"], 300.0)
    press(view, "home")
    assert seen(view) == (["a", "b"], 0.0)


def test_a_horizontal_scroll_view_starts_at_the_right_end_in_rtl_with_offset_0_and_home_goes_there_and_end_to_the_left_end(tmp_path):
    view = strip(tmp_path, "rtl")
    assert seen(view) == (["a", "b"], 0.0)  # `a` is at the right edge: the start
    scroll = view._built.outer["root.sv"]
    assert view.node("root.sv.a").get("layout_x") + 100 == scroll.get("layout_x") + scroll.get("layout_width")
    press(view, "end")
    assert seen(view) == (["d", "e"], 300.0) and view.node("root.sv.e").get("layout_x") == scroll.get("layout_x")  # `e` is at the left edge: the end
    press(view, "home")
    assert seen(view) == (["a", "b"], 0.0)


def test_the_arrow_that_points_at_unseen_content_scrolls_to_it_in_rtl(tmp_path):
    view = strip(tmp_path, "rtl")
    press(view, "arrow_right")  # at the start (the right end) there is nothing further right
    assert seen(view)[1] == 0.0
    press(view, "arrow_left")  # the unseen content is at the left: the offset grows
    assert seen(view)[1] == 40.0
    press(view, "arrow_right")
    assert seen(view)[1] == 0.0


def test_a_horizontal_scroll_view_is_the_mirror_image_at_its_start(tmp_path):
    mirror_widget(tmp_path, STRIP, width=300)
