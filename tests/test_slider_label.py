"""The Slider spec's value label (the handle's tooltip), stop indicator, ticks, density sizes and keys: AC-SLD-1, 3, 4, 6, 9, 10, 12, 14."""

import pytest

from tess_ui import App, Signal, ViewModel, tokens
from tess_ui.controls import DISABLED_CONTAINER, DISABLED_CONTENT, RangeSlider, Slider, with_alpha

from test_density_cascade import opened


def role(view, name):
    return (view._scheme or tokens.BASELINE)[name]


def one(tmp_path, extra="", density=None, pad=60, widget="Slider", style="Width: 220"):
    """A view with one slider (`s`) and a checkbox after it, `pad` below the top of the window; returns the view and the slider's control."""
    body = (f"Container {{\n  Name: main\n  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 400, Height: 300, Padding {{ Top: {pad} }} }}\n  Children {{\n"
            f"    {widget} {{ Name: s, Min: 0, Max: 100, {'Low: 20, High: 70' if widget == 'RangeSlider' else 'Value: 30'}, Value_Indicator: true{extra}, Style {{ {style} }} }}\n"
            "    Checkbox { Name: x }\n  }\n}\n")
    view = opened(tmp_path, body, density)
    return view, view._built.controls["root.s"]


def settle(view, ms=16):
    view.window.advance(ms)


def press_key(view, key, **held):
    view.window.simulate("key_down", key=key, **held)
    settle(view)


def hover(view, c, along, y=24):
    """The pointer, free (no press), `along` the track of control `c`."""
    node = c.node
    view.window.simulate("pointer_move", x=node.get("layout_x") + along, y=node.get("layout_y") + y)


def handle_at(c, fraction):
    return c._edge + fraction * c._span


# -- AC-SLD-1: the sizes of the level ----------------------------------------------------------------------------------------------


@pytest.mark.parametrize("level, band, handle, layer, label, length", [
    (None, 48, 20, 40, 28, 200),
    ("default", 40, 20, 40, 28, 200),
    ("compact", 32, 20, 32, 28, 200),
    ("dense", 28, 16, 28, 24, 160),
])
def test_the_band_the_handle_the_state_layer_and_the_label_follow_the_density(tmp_path, level, band, handle, layer, label, length):
    view, c = one(tmp_path, density=level, style="Min_Width: 100")
    assert c.node.get("layout_height") == band and c.surface.get("layout_height") == layer
    assert (c.handle.get("layout_width"), c.handle.get("layout_height")) == (handle, handle)
    assert c.active.get("layout_height") == 4 and c.inactive.get("layout_height") == 4
    assert c.bubble.get("height") == label and c.bubble.get("corner_radius") == label / 2
    assert c.length == length


def test_the_expressive_sizes_are_for_the_default_density_only(tmp_path):
    view, c = one(tmp_path, ", Size: l", density="default")
    assert c.active.get("layout_height") == 56 and c.handle.get("layout_height") == 68
    for level in ("compact", "dense"):
        view, c = one(tmp_path, ", Size: l", density=level)
        assert c.size is None and c.active.get("layout_height") == 4


def test_a_slider_is_never_shorter_than_ninety_six(tmp_path):
    view, c = one(tmp_path, style="Width: 40")
    assert c.node.get("min_width") == 96.0
    assert view.node("root.s").get("layout_width") >= 96.0


# -- AC-SLD-10, 11, 14: the label and the stop indicator ----------------------------------------------------------------------------------


def test_the_label_is_the_primary_container_with_on_primary_text_and_is_wider_for_a_longer_number(tmp_path):
    view, c = one(tmp_path)
    assert c.bubble.get("fill") == role(view, "primary") and c.bubble_text.get("fill") == role(view, "on_primary")
    assert c.bubble.get("height") == 28
    short = c.bubble.get("width")
    assert short == c._label_width("30") and short >= 28.0  # the text and 8 px either side, never narrower than it is high
    c.value.set(100.0)
    settle(view)
    assert c.bubble.get("width") > short and c.bubble.get("width") >= c._label_width("100")


def test_the_stop_indicator_is_a_four_pixel_dot_at_the_end_of_the_inactive_track(tmp_path):
    view, c = one(tmp_path)
    assert (c.stop.get("layout_width"), c.stop.get("layout_height")) == (4.0, 4.0)
    assert c.stop.get("layout_x") + 4.0 == pytest.approx(c.inactive.get("layout_x") + c.inactive.get("layout_width") + c._edge)
    assert c.stop.get("fill") == role(view, "on_surface_variant")
    view, c = one(tmp_path, ", Disabled: true")
    assert c.stop.get("fill") == with_alpha(role(view, "on_surface"), DISABLED_CONTENT)


def test_an_expressive_stop_indicator_goes_when_the_last_piece_of_track_has_no_room(tmp_path):
    view, c = one(tmp_path, ", Size: m")
    assert c.stop.get("visible") is True and c.stop.get("layout_x") + 4.0 == pytest.approx(220.0 - 18.0)  # inset to the middle of the 40 px track
    c.value.set(100.0)
    settle(view)
    assert c.stop.get("visible") is False


def test_disabled_colors_are_thirty_eight_and_twelve_percent(tmp_path):
    view, c = one(tmp_path, ", Disabled: true")
    settle(view, 300)  # the colors fade
    on_surface = role(view, "on_surface")
    assert c.active.get("fill") == c.handle.get("fill") == with_alpha(on_surface, DISABLED_CONTENT)
    assert c.inactive.get("fill") == with_alpha(on_surface, DISABLED_CONTAINER) and (DISABLED_CONTENT, DISABLED_CONTAINER) == (0.38, 0.12)


# -- AC-SLD-9: when the label shows ------------------------------------------------------------------------------------------------------------


def test_the_label_shows_after_the_pointer_rests_on_the_handle_for_half_a_second(tmp_path):
    view, c = one(tmp_path)
    hover(view, c, handle_at(c, 0.3))
    settle(view, 400)
    assert c.bubble.get("visible") is False
    settle(view, 150)
    assert c.bubble.get("visible") is True


def test_the_pointer_on_the_track_shows_no_label(tmp_path):
    view, c = one(tmp_path)
    hover(view, c, handle_at(c, 0.8))
    settle(view, 1000)
    assert c.bubble.get("visible") is False


def test_leaving_the_handle_before_the_half_second_cancels_the_label_and_leaving_after_it_hides_it_after_the_grace(tmp_path):
    view, c = one(tmp_path)
    hover(view, c, handle_at(c, 0.3))
    settle(view, 300)
    hover(view, c, handle_at(c, 0.8))
    settle(view, 600)
    assert c.bubble.get("visible") is False
    hover(view, c, handle_at(c, 0.3))
    settle(view, 600)
    assert c.bubble.get("visible") is True
    hover(view, c, handle_at(c, 0.8))
    settle(view, 100)
    assert c.bubble.get("visible") is True  # within the 150 ms grace
    settle(view, 100)
    assert c.bubble.get("visible") is False


def test_coming_back_to_the_handle_within_the_grace_keeps_the_label(tmp_path):
    view, c = one(tmp_path)
    hover(view, c, handle_at(c, 0.3))
    settle(view, 600)
    hover(view, c, handle_at(c, 0.8))
    settle(view, 100)
    hover(view, c, handle_at(c, 0.3))
    settle(view, 300)
    assert c.bubble.get("visible") is True


def test_a_press_on_the_handle_shows_the_label_at_once_and_the_release_hides_it(tmp_path):
    view, c = one(tmp_path)
    hover(view, c, handle_at(c, 0.3))
    settle(view, 600)
    view.window.simulate("pointer_down", c.node, x=handle_at(c, 0.3), y=24)
    assert c.bubble.get("visible") is True
    view.window.simulate("pointer_up", x=c.node.get("layout_x") + handle_at(c, 0.3), y=c.node.get("layout_y") + 24)
    settle(view)
    assert c.bubble.get("visible") is False  # after the drag ends, though the pointer is still on the handle


def test_keyboard_focus_shows_the_label_blur_and_escape_hide_it_and_a_key_shows_it_again(tmp_path):
    view, c = one(tmp_path)
    press_key(view, "tab")
    assert c.bubble.get("visible") is True
    press_key(view, "escape")
    assert c.bubble.get("visible") is False and c.node.get("focused")  # focus did not move
    press_key(view, "arrow_right")
    assert c.bubble.get("visible") is True and c.bubble_text.get("text") == "31"
    press_key(view, "tab")  # on to the checkbox
    assert c.bubble.get("visible") is False


def test_one_label_of_a_range_slider_shows_at_a_time_with_the_focus(tmp_path):
    view, c = one(tmp_path, widget="RangeSlider")
    press_key(view, "tab")
    shown = [t.bubble.get("visible") for t in c.thumbs]
    assert shown == [True, False]
    press_key(view, "tab")
    assert [t.bubble.get("visible") for t in c.thumbs] == [False, True]
    press_key(view, "escape")
    assert [t.bubble.get("visible") for t in c.thumbs] == [False, False]


def test_a_range_handle_label_shows_after_the_pointer_rests_on_that_handle(tmp_path):
    view, c = one(tmp_path, widget="RangeSlider")
    hover(view, c, handle_at(c, 0.7))
    settle(view, 600)
    assert [t.bubble.get("visible") for t in c.thumbs] == [False, True]


def test_a_disabled_slider_shows_no_label(tmp_path):
    view, c = one(tmp_path, ", Disabled: true")
    hover(view, c, handle_at(c, 0.3))
    settle(view, 600)
    assert c.bubble.get("visible") is False


# -- AC-SLD-10: the label stays inside the window ----------------------------------------------------------------------------------------


def test_the_label_is_above_the_handle_with_room_and_below_it_at_the_top_of_the_window(tmp_path):
    view, c = one(tmp_path, pad=60)
    press_key(view, "tab")
    assert c.bubble.get("layout_y") + 28 + 8 <= c.handle.get("layout_y") + 0.5  # eight above the handle's upper edge
    assert c.bubble.get("layout_y") == pytest.approx(c.handle.get("layout_y") - 8 - 28, abs=0.5)
    view, c = one(tmp_path, pad=0)
    press_key(view, "tab")
    assert c.bubble.get("layout_y") == pytest.approx(c.handle.get("layout_y") + 20 + 8, abs=0.5)
    assert c.bubble.get("layout_y") >= 0


def test_a_label_that_is_below_goes_back_above_when_there_is_room_again(tmp_path):
    view, c = one(tmp_path, pad=0)
    press_key(view, "tab")
    assert c._flipped == [True]
    c.node.set(margin_top=80.0)
    settle(view)
    press_key(view, "tab")
    press_key(view, "tab", shift=True)
    assert c._flipped == [False]


# -- AC-SLD-6: ticks ---------------------------------------------------------------------------------------------------------------------------


def test_a_discrete_slider_has_a_mark_at_each_step_and_the_value_snaps_to_them(tmp_path):
    view, c = one(tmp_path, ", Step: 5, Ticks: true")
    s = Slider(view.window, min=0, max=20, step=5, ticks=True, value=0, width=220)
    assert len(s.tick_marks) == 5
    for raw, snapped in ((1.0, 0.0), (3.0, 5.0), (7.4, 5.0), (7.5, 10.0), (12.6, 15.0), (19.0, 20.0)):
        assert s._snap(raw) == snapped
    assert all((m.get("width"), m.get("height")) == (2.0, 2.0) for m in s.tick_marks)


def test_ticks_are_thirty_eight_percent_of_the_on_color_over_the_active_part_and_of_the_variant_over_the_rest(tmp_path):
    view, c = one(tmp_path, ", Step: 25, Ticks: true")
    on, off = with_alpha(role(view, "on_primary"), 0.38), with_alpha(role(view, "on_surface_variant"), 0.38)
    assert [m.get("fill") for m in c.tick_marks] == [on, on, off, off, off]  # the value is 30


# -- AC-SLD-4: the keys ---------------------------------------------------------------------------------------------------------------------------


def test_a_key_with_ctrl_alt_or_meta_is_not_the_sliders(tmp_path):
    view, c = one(tmp_path, ", Step: 5")
    heard = []
    c.on_change(heard.append)
    press_key(view, "tab")
    for held in ({"ctrl": True}, {"alt": True}, {"meta": True}):
        press_key(view, "arrow_right", **held)
        press_key(view, "end", **held)
    assert c.value.get() == 30.0 and heard == []
    press_key(view, "arrow_right")
    assert c.value.get() == 35.0 and heard == [35.0]


def test_a_key_that_cannot_move_the_value_fires_nothing(tmp_path):
    view, c = one(tmp_path, ", Step: 5")
    heard, live = [], []
    c.on_change(heard.append)
    c.on_input(live.append)
    press_key(view, "tab")
    press_key(view, "end")
    press_key(view, "end")
    press_key(view, "arrow_up")
    assert (c.value.get(), heard, live) == (100.0, [100.0], [100.0])


def test_a_range_handle_ignores_a_modified_key(tmp_path):
    view, c = one(tmp_path, widget="RangeSlider")
    press_key(view, "tab")
    press_key(view, "arrow_right", ctrl=True)
    assert c._pair() == (20.0, 70.0)


# -- AC-SLD-12: the tree --------------------------------------------------------------------------------------------------------------------------


def test_the_node_says_its_value_range_step_and_a_value_text(tmp_path):
    view, c = one(tmp_path, ", Label: Volume, A11y { Value_Text: \"30 percent\" }")
    node = c.node
    assert node.get("role") == "slider" and (node.get("value"), node.get("value_min"), node.get("value_max")) == (30.0, 0.0, 100.0)
    assert node.get("value_step") == 1.0 and node.get("value_text") == "30 percent" and node.get("disabled") is False
    view, c = one(tmp_path, ", Step: 5, Disabled: true")
    assert c.node.get("value_step") == 5.0 and c.node.get("disabled") is True


def test_the_state_layer_opacities_are_eight_ten_ten_and_sixteen_percent():
    assert tuple(tokens.STATE_LAYER[k] for k in ("hover", "focus", "pressed", "dragged")) == (0.08, 0.10, 0.10, 0.16)


# -- density, in Python ------------------------------------------------------------------------------------------------------------------------


def test_a_slider_built_in_python_at_a_density_takes_its_sizes():
    from tess_re import Window

    window = Window()
    dense = Slider(window, density="dense")
    assert (dense.length, dense.cross, dense.layer, dense._across, dense._label_h) == (160.0, 28.0, 28.0, 16.0, 24.0)
    plain = Slider(window)
    assert (plain.length, plain.cross, plain.layer, plain._across, plain._label_h) == (200.0, 48.0, 40.0, 20.0, 28.0)
    pair = RangeSlider(window, density="compact")
    assert (pair.cross, pair.layer, pair._thumb) == (32.0, 32.0, 32.0)
    with pytest.raises(ValueError):
        Slider(window, density="huge")
