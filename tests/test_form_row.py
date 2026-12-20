"""The Form Row (spec AC-FRM): one setting of a form, its label column, the controls, the reset button, the help and error lines.

What is built: the label column per density and the shared control x, the label centered on the first control line, the 2 line label with an ellipsis, the tooltip on the label alone, the reset
button (enabled when modified, its room kept, focus to the first control), the Tab order, the required marker, the error line, the help line on focus within, the disabled row, the stacked layout below 400 dp
and the contrast of the label and the error. What is not built is in the component page."""

import pytest

from tess_ui import App, Signal, ViewModel, tokens
from tess_ui.shipped import shipped_views


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.modified = Signal(True)
        self.error = Signal("")
        self.resets = Signal(0)
        self.name = Signal("x")

    def reset(self):
        self.resets.set(self.resets.get() + 1)
        self.modified.set(False)


def row(i, props="", control=None):
    return f"""    FormRow {{
      Name: r{i}
      Label: "Setting {i}"
      Description: "What setting {i} does"
{props}
      Children {{
        {control or "Button { Name: c" + str(i) + ", Label: Edit, Style { Width: 100% } }"}
      }}
    }}"""


def opened(tmp_path, rows=None, density="compact", width=600, height=400, **app_options):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    body = "\n".join(rows) if rows is not None else row(1, "      Modified: <| modified |>\n      Error: <| error |>\n      On_Reset: reset")
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 100%, Height: 100%, Gap: 4 }}
  Children {{
    Button {{ Name: before, Label: Before }}
{body}
    Button {{ Name: after, Label: After }}
  }}
}}
""")
    options = {"density": density} if density else {}
    app = App(root=tmp_path, width=width, height=height, **options, **app_options)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    app.show("main")
    settle(view, 4)
    return view, vm


def settle(view, n=6):
    for _ in range(n):
        view.window.advance(16)


def role(view, name):
    return (view._scheme or tokens.BASELINE)[name]


def r(view, i=1, part=""):
    return view.node(f"root.r{i}" + (f".{part}" if part else ""))


def box(node):
    return (node.get("layout_x"), node.get("layout_y"), node.get("layout_width"), node.get("layout_height"))


def key(view, name, **mods):
    view.window.simulate("key_down", key=name, **mods)
    view.window.simulate("key_up", key=name, **mods)


def tips(view):
    return [t.get("text") for layer in view._tips.values() for t in layer[0].children()]


def hover(view, node, dx=4, dy=4):
    view.window.simulate("pointer_move", x=node.get("layout_x") + dx, y=node.get("layout_y") + dy)


def run(view, ms):
    for _ in range(max(1, ms // 16)):
        view.window.advance(16)


def focused(view):
    return [i for i, n in view._built.nodes.items() if n.get("focused") is True]


def test_it_is_shipped():
    assert "FormRow" in shipped_views()


# -- AC-FRM-01 / 02: the grid ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("level, label, gap", [("default", 160, 12), ("compact", 120, 8), ("dense", 96, 8)])
def test_every_control_starts_at_the_same_x_and_the_label_column_is_the_table_width_AC_FRM_01(tmp_path, level, label, gap):
    rows = [row(i, control=f"Button {{ Name: c{i}, Label: Edit{'x' * (i % 5)} }}") for i in range(1, 13)]
    view, _ = opened(tmp_path, rows, density=level, height=900)
    xs = {r(view, i, "line.control_column").get("layout_x") for i in range(1, 13)}
    assert xs == {float(label + gap)} and tokens.density_token(level, "form_label_width") == label and tokens.density_token(level, "form_label_gap") == gap
    assert {r(view, i, "line.label_box").get("layout_width") for i in range(1, 13)} == {float(label)}
    assert {r(view, i, "c%d" % i).get("layout_x") for i in range(1, 13)} == {float(label + gap)}  # the control itself, not only its column


def test_a_label_width_param_sets_the_column_for_a_form(tmp_path):
    view, _ = opened(tmp_path, [row(1, "      Label_Width: 200"), row(2, "      Label_Width: 200")])
    assert {r(view, i, "line.control_column").get("layout_x") for i in (1, 2)} == {208.0}


@pytest.mark.parametrize("level, height", [("default", 40), ("compact", 32), ("dense", 28)])
def test_a_single_control_row_is_as_high_as_the_control_and_the_label_is_centered_on_it_AC_FRM_02(tmp_path, level, height):
    view, _ = opened(tmp_path, [row(1, "      Modified: true")], density=level)
    control = r(view, 1, "c1")
    assert control.get("layout_height") == float(height) == tokens.density_token(level, "control_height")
    assert r(view).get("layout_height") == float(height)
    label = r(view, 1, "line.label_box.label_text")
    center = lambda n: n.get("layout_y") + n.get("layout_height") / 2  # noqa: E731
    first_line = label.get("layout_y") + (height - 20) / 2 + 10  # the line box of the first line is 20 dp (18 at dense) under the padding
    assert abs(center(control) - first_line) <= 0.5 + (1.0 if level == "dense" else 0)
    reset = r(view, 1, "line.control_column.reset_box.reset_button")
    assert reset.get("layout_height") == float(tokens.density_token(level, "icon_button_container")) and abs(center(reset) - center(control)) <= 0.5


def test_the_row_has_no_fill_border_or_corner_of_its_own(tmp_path):
    view, _ = opened(tmp_path)
    node = r(view)
    assert not node.get("stroke_width") and not node.get("shadows") and not node.get("corner_radius")
    assert node.get("fill")[3] == 0


# -- AC-FRM-03: the label -----------------------------------------------------------------------------------------------------


def test_a_long_label_wraps_at_two_lines_and_ends_in_an_ellipsis_within_the_column_AC_FRM_03(tmp_path):
    view, _ = opened(tmp_path, [row(1).replace('Label: "Setting 1"', 'Label: "' + "wordy " * 34 + '"')])
    label = r(view, 1, "line.label_box.label_text")
    column = r(view, 1, "line.label_box")
    assert label.get("max_lines") == 2 and label.get("overflow") == "ellipsis"
    assert label.get("layout_height") == 6.0 + 40.0  # the padding (compact) and two 20 dp lines
    assert label.get("layout_x") + label.get("layout_width") <= column.get("layout_x") + column.get("layout_width")
    assert column.get("layout_width") == 120.0
    assert label.get("fill") == role(view, "on_surface") and label.get("font_size") == 14.0


# -- AC-FRM-04 / 05: the tooltips ---------------------------------------------------------------------------------------------


def test_only_the_label_and_the_reset_button_carry_a_tooltip_AC_FRM_04_AC_FRM_05(tmp_path):
    view, _ = opened(tmp_path)
    hover(view, r(view, 1, "line.label_box"))
    run(view, 300)
    assert not view._tips
    run(view, 300)
    assert tips(view) == ["What setting 1 does"]  # one tooltip, the description
    for name in ("c1", "line.control_column.cells"):
        hover(view, r(view, 1, name))
        run(view, 2000)
        assert not view._tips, name
    gap = r(view, 1, "line.label_box")
    view.window.simulate("pointer_move", x=gap.get("layout_x") + gap.get("layout_width") + 4, y=gap.get("layout_y") + 4)  # between the label and the control
    run(view, 2000)
    assert not view._tips
    hover(view, reset_button(view), 16, 16)  # in the circle
    run(view, 700)
    assert tips(view) == ["Reset Setting 1 to its default"]
    assert len(view._tips) == 1
    view.window.simulate("pointer_move", x=590, y=300)  # the row's background and the gap
    run(view, 2000)
    assert not view._tips


def test_a_disabled_row_ignores_a_press_on_its_control_and_gives_the_control_back(tmp_path):
    view, vm = opened(tmp_path, [row(1, "      Disabled: <| modified |>\n      Modified: <| modified |>\n      On_Reset: reset", control="Button { Name: c1, Label: Edit, Handlers { On_Click { Set { Target: name, Value: <| 'pressed' |> } } } }")])
    control = r(view, 1, "c1")
    view.window.simulate("click", node=control)
    settle(view)
    assert vm.name.get() == "x" and control.get("focusable") is False and control.get("disabled") is True
    vm.modified.set(False)  # the row is enabled again
    settle(view)
    assert control.get("focusable") is True and control.get("disabled") is False
    view.window.simulate("click", node=control)
    settle(view)
    assert vm.name.get() == "pressed"


def test_no_group_or_row_node_of_a_row_carries_a_tooltip_AC_FRM_05(tmp_path):
    view, _ = opened(tmp_path)
    with_tips = {inst.id for inst in view.handle.composition.root.walk() if inst.id.startswith("root.r1") and inst.tooltip}
    assert with_tips == {"root.r1.line.label_box", "root.r1.line.control_column.reset_box.reset_button"}


# -- AC-FRM-06 / 07: the reset button -----------------------------------------------------------------------------------------


def reset_button(view, i=1):
    return r(view, i, "line.control_column.reset_box.reset_button")


def test_reset_is_enabled_only_when_modified_keeps_its_place_and_restores_the_default_AC_FRM_06(tmp_path):
    view, vm = opened(tmp_path)
    button = reset_button(view)
    assert button.get("disabled") is False
    before = (button.get("layout_x"), button.get("layout_width"), r(view, 1, "c1").get("layout_width"))
    view.window.simulate("click", node=button)
    settle(view)
    assert vm.resets.get() == 1 and vm.modified.get() is False
    assert button.get("disabled") is True
    assert (button.get("layout_x"), button.get("layout_width"), r(view, 1, "c1").get("layout_width")) == before  # nothing moved
    assert focused(view) == ["root.r1.c1"]  # the focus went to the first control
    vm.modified.set(True)
    settle(view)
    assert button.get("disabled") is False


def test_a_disabled_reset_does_nothing_and_a_row_without_the_button_keeps_no_room(tmp_path):
    view, vm = opened(tmp_path)
    vm.modified.set(False)
    settle(view)
    view.window.simulate("click", node=reset_button(view))
    settle(view)
    assert vm.resets.get() == 0
    view, _ = opened(tmp_path / "n", [row(1, "      Resettable: false")])
    assert "root.r1.line.control_column.reset_box" not in view._built.nodes
    assert r(view, 1, "line.control_column.cells").get("layout_width") == 600.0 - 128.0


def test_the_reset_button_is_named_for_the_row_and_a_disabled_one_is_not_a_tab_stop_AC_FRM_07(tmp_path):
    view, vm = opened(tmp_path)
    button = reset_button(view)
    assert button.get("label") == "Reset Setting 1 to its default" and button.get("role") == "button"
    vm.modified.set(False)
    settle(view)
    assert button.get("focusable") is False and button.get("disabled") is True


# -- AC-FRM-08: the Tab order -------------------------------------------------------------------------------------------------


def test_tab_goes_control_reset_next_row_control_and_shift_tab_reverses_AC_FRM_08(tmp_path):
    rows = [row(1, "      Modified: true"), row(2)]
    view, _ = opened(tmp_path, rows)
    view.node("root.before").focus()
    settle(view)
    order = []
    for _ in range(4):
        key(view, "tab")
        settle(view, 2)
        order += focused(view)
    assert order == ["root.r1.c1", "root.r1.line.control_column.reset_box.reset_button", "root.r2.c2", "root.after"]  # r2's reset is disabled: no stop
    back = []
    for _ in range(3):
        key(view, "tab", shift=True)
        settle(view, 2)
        back += focused(view)
    assert back == ["root.r2.c2", "root.r1.line.control_column.reset_box.reset_button", "root.r1.c1"]
    assert not any(n.get("focusable") for i, n in view._built.nodes.items() if "label" in i.split(".")[-1] or i.endswith("label_box"))


# -- AC-FRM-09 / 10: the error line and the required marker -------------------------------------------------------------------


def test_an_invalid_value_shows_the_error_line_with_an_icon_and_a_polite_live_region_AC_FRM_09(tmp_path):
    view, vm = opened(tmp_path)
    assert "root.r1.error_line" not in view._built.nodes and r(view).get("invalid") in (None, False)
    vm.error.set("Not a number")
    settle(view)
    line, text, icon = r(view, 1, "error_line"), r(view, 1, "error_line.error_text"), r(view, 1, "error_line.error_icon")
    assert icon.get("layout_x") == 128.0  # under the control column
    assert text.get("text") == "Not a number" and text.get("fill") == role(view, "error") and icon.get("fill") == role(view, "error")
    assert text.get("live") == "polite" and text.get("font_size") == 12.0
    assert line.get("layout_y") >= r(view, 1, "line").get("layout_y") + r(view, 1, "line").get("layout_height")  # below the controls
    assert r(view).get("invalid") is True
    vm.error.set("")
    settle(view)
    assert "root.r1.error_line" not in view._built.nodes and not r(view).get("invalid")


def test_a_required_and_missing_row_shows_the_marker_in_label_small_error_AC_FRM_10(tmp_path):
    view, _ = opened(tmp_path, [row(1, "      Required: true\n      Missing: true"), row(2, "      Required: true"), row(3, "      Markers: [modified by file]")])
    marker = r(view, 1, "line.label_box.required")
    assert marker.get("text") == "required" and marker.get("fill") == role(view, "error") and marker.get("font_size") == 11.0
    assert marker.get("layout_y") >= r(view, 1, "line.label_box.label_text").get("layout_y") + r(view, 1, "line.label_box.label_text").get("layout_height")  # under the label
    assert "root.r2.line.label_box.required" not in view._built.nodes  # required but present: no marker
    note = r(view, 3, "line.label_box.marker_text[modified by file]")
    assert note.get("text") == "modified by file" and note.get("fill") == role(view, "on_surface_variant")
    assert "required" in r(view, 2).get("description").lower()


# -- AC-FRM-12: the help line --------------------------------------------------------------------------------------------------


def test_the_help_line_shows_on_focus_within_below_the_controls_and_nothing_moves_AC_FRM_12(tmp_path):
    view, _ = opened(tmp_path)
    assert "root.r1.help_box" not in view._built.nodes
    control = r(view, 1, "c1")
    where = box(control)
    control.focus()
    settle(view)
    help_line = r(view, 1, "help_box.help_line")
    assert help_line.get("text") == "What setting 1 does" and help_line.get("font_size") == 12.0
    assert box(control) == where  # the focused control did not move
    assert help_line.get("layout_y") >= where[1] + where[3] and help_line.get("layout_x") == 128.0
    view.node("root.after").focus()
    settle(view)
    assert "root.r1.help_box" not in view._built.nodes


def test_help_always_and_never(tmp_path):
    view, _ = opened(tmp_path, [row(1, "      Help: always"), row(2, "      Help: never")])
    assert "root.r1.help_box" in view._built.nodes
    r(view, 2, "c2").focus()
    settle(view)
    assert "root.r2.help_box" not in view._built.nodes


# -- AC-FRM-13: disabled -------------------------------------------------------------------------------------------------------


def test_a_disabled_row_is_faded_and_has_no_focus_stops_AC_FRM_13(tmp_path):
    view, vm = opened(tmp_path, [row(1, "      Disabled: true\n      Modified: true"), row(2)])
    assert r(view).get("opacity") == pytest.approx(0.38)
    assert reset_button(view).get("focusable") is False
    assert r(view, 1, "c1").get("focusable") is False
    view.node("root.before").focus()
    settle(view)
    key(view, "tab")
    settle(view, 2)
    assert focused(view) == ["root.r2.c2"]
    assert r(view, 2).get("opacity") == 1.0


# -- AC-FRM-14: the stacked layout ----------------------------------------------------------------------------------------------


def test_below_400_dp_the_label_sits_above_the_controls_AC_FRM_14(tmp_path):
    view, _ = opened(tmp_path, [row(1, "      Modified: true")], width=360)
    label, control = r(view, 1, "line.label_box"), r(view, 1, "c1")
    assert label.get("layout_x") == control.get("layout_x") == 0.0
    assert control.get("layout_y") >= label.get("layout_y") + label.get("layout_height")
    assert label.get("layout_width") == 360.0
    right = r(view, 1, "line.control_column.reset_box").get("layout_x") + r(view, 1, "line.control_column.reset_box").get("layout_width")
    assert right <= 360.0
    view, _ = opened(tmp_path / "wide", [row(1, "      Modified: true")], width=480)
    assert r(view, 1, "line.label_box").get("layout_width") == 120.0 and r(view, 1, "c1").get("layout_x") == 128.0
    assert r(view, 1, "c1").get("layout_y") == r(view, 1, "line.label_box").get("layout_y")


def test_layout_beside_and_stacked_override_the_width(tmp_path):
    view, _ = opened(tmp_path, [row(1, "      Layout: beside")], width=360)
    assert r(view, 1, "c1").get("layout_x") == 128.0
    view, _ = opened(tmp_path / "s", [row(1, "      Layout: stacked")], width=800)
    assert r(view, 1, "c1").get("layout_x") == 0.0


# -- the group, the cells and AC-FRM-16 ------------------------------------------------------------------------------------------


def test_the_row_is_a_group_named_by_the_label_and_described_by_the_help_and_the_state(tmp_path):
    view, _ = opened(tmp_path)
    node = r(view)
    assert node.get("role") == "group" and node.get("label") == "Setting 1"
    assert node.get("description") == "What setting 1 does Modified."


def test_several_cells_stack_two_dp_apart(tmp_path):
    two = "Button { Name: a, Label: A }\n        Button { Name: b, Label: B }"
    view, _ = opened(tmp_path, [row(1, control=two)])
    a, b = r(view, 1, "a"), r(view, 1, "b")
    assert b.get("layout_y") - (a.get("layout_y") + a.get("layout_height")) == 2.0 and a.get("layout_x") == b.get("layout_x")


def contrast(a, b):
    def lum(color):
        parts = [c / 255 for c in color[:3]]
        parts = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
        return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@pytest.mark.parametrize("dark", [False, True])
def test_the_label_and_the_error_reach_4_5_to_1_on_the_surface_AC_FRM_16(tmp_path, dark):
    view, vm = opened(tmp_path, dark=dark) if dark else opened(tmp_path)
    vm.error.set("Not a number")
    settle(view)
    surface = role(view, "surface")
    for name in ("line.label_box.label_text", "error_line.error_text"):
        assert contrast(r(view, 1, name).get("fill"), surface) >= 4.5, name
