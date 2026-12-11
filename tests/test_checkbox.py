"""#175: the Material 3 checkbox in the view language -- on, off and in between, an error look, a label that is part of what you press."""

import pytest

from tess_ui import App, Signal, ViewModel, tokens


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.agree = Signal(False)
        self.some = Signal(None)
        self.bad = Signal(False)


def opened(tmp_path, body, **kwargs):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(
        "---\nTDL: 0.2\nName: main\n---\nContainer {\n  Name: main\n  Style { Flex_Direction: vertical, Align_Content: top_left, Width: 300, Height: 200, Gap: 8 }\n  Children {\n" + body + "  }\n}\n")
    app = App(root=tmp_path, **kwargs)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(3):
        view.window.advance(16)
    return view, app.bindings.viewmodel_for("main")


def control(view, name="c"):
    return view._built.controls[f"root.{name}"]


def role(view, name):
    return (view._scheme or tokens.BASELINE)[name]


def settle(view):
    for _ in range(40):
        view.window.advance(16)


def click(view, node):
    view.window.simulate("click", node=node)
    settle(view)


def test_a_checkbox_is_an_eighteen_pixel_box_in_a_forty_eight_pixel_target(tmp_path):
    view, _ = opened(tmp_path, "    Checkbox { Name: c }\n")
    c = control(view)
    assert c.box.get("layout_width") == 18.0 and c.node.get("layout_width") == 48.0 and c.checked.get() is False
    assert c.box.get("stroke_color") == role(view, "on_surface_variant") and c.node.get("role") == "checkbox"


def test_clicking_toggles_it_and_writes_a_bound_signal(tmp_path):
    view, vm = opened(tmp_path, "    Checkbox { Name: c, Checked: <| agree |> }\n")
    click(view, view.node("root.c"))
    assert vm.agree.get() is True and control(view).box.get("fill") == role(view, "primary") and control(view).mark.get("trim_end") == 1.0
    click(view, view.node("root.c"))
    assert vm.agree.get() is False and control(view).mark.get("trim_end") == 0.0


def test_space_toggles_it_from_the_keyboard(tmp_path):
    view, vm = opened(tmp_path, "    Checkbox { Name: c, Checked: <| agree |> }\n")
    view.node("root.c").focus()
    view.window.simulate("key_down", key="space")
    assert vm.agree.get() is True


def test_following_a_signal_checks_the_box(tmp_path):
    view, vm = opened(tmp_path, "    Checkbox { Name: c, Checked: <| agree |> }\n")
    vm.agree.set(True)
    settle(view)
    assert control(view).checked.get() is True and view.node("root.c").get("checked") is True


def test_empty_is_in_between_a_dash_in_a_filled_box_and_a_click_turns_it_on(tmp_path):
    view, vm = opened(tmp_path, "    Checkbox { Name: c, Checked: <| some |> }\n")
    settle(view)
    c = control(view)
    assert c.checked.get() is None and view.node("root.c").get("checked") == "mixed"
    assert c.box.get("fill") == role(view, "primary") and c.mark.get("data") == c.DASH and c.mark.get("trim_end") == 1.0
    click(view, view.node("root.c"))
    assert vm.some.get() is True and c.mark.get("data") == c.CHECK


def test_a_literal_null_is_in_between_too(tmp_path):
    view, _ = opened(tmp_path, "    Checkbox { Name: c, Checked: null }\n")
    assert control(view).checked.get() is None


def test_error_draws_the_error_colours_off_and_on(tmp_path):
    view, vm = opened(tmp_path, "    Checkbox { Name: c, Error: <| bad |> }\n")
    c = control(view)
    assert c.box.get("stroke_color") == role(view, "on_surface_variant")
    vm.bad.set(True)
    settle(view)
    assert c.box.get("stroke_color") == role(view, "error")
    click(view, view.node("root.c"))
    assert c.box.get("fill") == role(view, "error") and c.mark.get("stroke_color") == role(view, "on_error")


def test_disabled_is_dimmed_and_does_not_toggle(tmp_path):
    view, vm = opened(tmp_path, "    Checkbox { Name: c, Checked: <| agree |>, Disabled: true }\n")
    click(view, view.node("root.c"))
    assert vm.agree.get() is False and not view.node("root.c").get("focusable") and view.node("root.c").get("disabled") is True


def test_the_colour_is_the_foreground(tmp_path):
    view, _ = opened(tmp_path, "    Checkbox { Name: c, Checked: true, Style { Foreground: \"#00AA00\" } }\n")
    settle(view)
    assert control(view).box.get("fill") == (0, 170, 0, 255)


# -- the label ------------------------------------------------------------------------------------------------------------


def test_a_label_sits_beside_the_box_and_names_it_for_a_screen_reader(tmp_path):
    view, _ = opened(tmp_path, "    Checkbox { Name: c, Label: \"Remember me\" }\n")
    box, label = view.node("root.c"), view.node("root.c.label")
    assert label.get("text") == "Remember me" and label.get("layout_x") > box.get("layout_x") + box.get("layout_width") - 1
    assert abs((label.get("layout_y") + label.get("layout_height") / 2) - (box.get("layout_y") + box.get("layout_height") / 2)) <= 1.5
    assert box.get("label") == "Remember me"


def test_pressing_the_label_toggles_the_box_and_focuses_it(tmp_path):
    view, vm = opened(tmp_path, "    Checkbox { Name: c, Checked: <| agree |>, Label: \"Remember me\" }\n")
    click(view, view.node("root.c.label"))
    assert vm.agree.get() is True and view.node("root.c").get("focused") is True


def test_pressing_the_box_of_a_labelled_one_toggles_it_once(tmp_path):
    view, vm = opened(tmp_path, "    Checkbox { Name: c, Checked: <| agree |>, Label: \"Remember me\" }\n")
    click(view, view.node("root.c"))
    assert vm.agree.get() is True


def test_pressing_the_label_of_a_disabled_one_does_nothing(tmp_path):
    view, vm = opened(tmp_path, "    Checkbox { Name: c, Checked: <| agree |>, Label: \"Remember me\", Disabled: true }\n")
    click(view, view.node("root.c.label"))
    assert vm.agree.get() is False and view.node("root.c.label").get("opacity") == 0.38


def test_an_unlabelled_one_has_no_row_around_it(tmp_path):
    view, _ = opened(tmp_path, "    Checkbox { Name: c }\n")
    assert "root.c.field" not in view._built.specs


def test_the_in_between_box_tells_assistive_technology_mixed_and_leaves_it_on_a_press(tmp_path):
    view, vm = opened(tmp_path, "    Checkbox { Name: c, Checked: <| some |> }\n")
    settle(view)
    n = view.node("root.c")
    assert n.get("role") == "checkbox" and n.get("checked") == "mixed"
    click(view, n)
    assert n.get("checked") is True and vm.some.get() is True
    vm.some.set(None)
    settle(view)
    assert n.get("checked") == "mixed"
    vm.some.set(False)
    settle(view)
    assert n.get("checked") is False


def test_the_mixed_box_at_each_density_is_the_size_of_its_level(tmp_path):
    from tess_ui.controls import Checkbox
    for level, box in (("default", 18.0), ("compact", 16.0), ("dense", 14.0)):
        view, _ = opened(tmp_path, "    Checkbox { Name: c, Checked: null, Density: " + level + " }\n")
        c = control(view)
        assert c.box.get("layout_width") == Checkbox.SIZES[level] == box and c.mark.get("data") == c.DASH


def test_an_error_box_is_invalid_to_assistive_technology(tmp_path):
    view, vm = opened(tmp_path, "    Checkbox { Name: c, Error: <| bad |> }\n")
    n = view.node("root.c")
    assert not n.get("invalid")
    vm.bad.set(True)
    settle(view)
    assert n.get("invalid") is True
    vm.bad.set(False)
    settle(view)
    assert not n.get("invalid")


def test_the_pressed_layer_is_primary_off_and_on_surface_on_and_error_in_error(tmp_path):
    view, vm = opened(tmp_path, "    Checkbox { Name: c, Checked: <| agree |>, Error: <| bad |> }\n")
    c = control(view)
    assert c.interaction.press_tint == role(view, "primary")
    vm.agree.set(True)
    settle(view)
    assert c.interaction.press_tint == role(view, "on_surface")
    vm.bad.set(True)
    settle(view)
    assert c.interaction.press_tint == role(view, "error")
    vm.agree.set(False)
    settle(view)
    assert c.interaction.press_tint == role(view, "error")
