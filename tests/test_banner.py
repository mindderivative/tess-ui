"""The Banner (spec AC-BNR): a persistent in-flow message at the top of an area, with up to two actions and a dismiss control.

What is built: the three variants (color roles, icons that carry the severity), the density geometry, the room it takes in the layout, the live roles, the actions, the
dismiss control and Escape, no timeout, no focus on appearance, the stacked layout below 480 dp and the high contrast stroke. What is not built (AC-BNR-4 queue, AC-BNR-7 chord and
focus return, AC-BNR-11 height animation) is in the component page."""

import pytest

from tess_ui import App, Signal, ViewModel, tokens
from tess_ui.shipped import shipped_views


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.open = Signal(True)
        self.result = Signal("")
        self.text = Signal("File changed on disk")


ACTIONS = """      Actions {
        Item { Label: Reload, Value: reload }
        Item { Label: "Keep mine", Value: keep }
      }"""


def opened(tmp_path, props="", density=None, width=600, height=400, banner=True, actions=ACTIONS, **app_options):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    shown = f"""    Banner {{
      Name: b
      Open: <| open |>
      Result: <| result |>
      Text: <| text |>
{props}
{actions}
    }}""" if banner else ""
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 100%, Height: 100% }}
  Children {{
    Button {{ Name: before, Label: Before }}
{shown}
    Container {{ Name: content, Style {{ Width: 100%, Flex: fill }} }}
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


def b(view, part=""):
    return view.node("root.b" + (f".{part}" if part else ""))


def bar(view, part=""):
    return b(view, "shell.bar" + (f".{part}" if part else ""))


def box(node):
    return (node.get("layout_x"), node.get("layout_y"), node.get("layout_width"), node.get("layout_height"))


def message(view):
    """The live text node, whichever of the three (status, alert, urgent) the banner built."""
    found = [i for i in view._built.nodes if i.startswith("root.b.shell.bar.lead.text_box.message")]
    assert len(found) == 1, found
    return view.node(found[0])


def action(view, value):
    return bar(view, f"end.action[{value}]")


def key(view, name, **mods):
    view.window.simulate("key_down", key=name, **mods)
    view.window.simulate("key_up", key=name, **mods)


def test_it_is_shipped():
    assert "Banner" in shipped_views()


# -- AC-BNR-1: the roles -----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("variant, fill, on", [("info", "surface_container_low", "on_surface_variant"), ("warning", "tertiary_container", "on_tertiary_container"), ("error", "error_container", "on_error_container")])
def test_the_variants_are_the_roles_of_the_spec_AC_BNR_1(tmp_path, variant, fill, on):
    view, _ = opened(tmp_path, f"      Variant: {variant}")
    assert bar(view).get("fill") == role(view, fill) and bar(view).get("corner_radius") == 0.0 and bar(view).get("shadows")  # level 1, shape none
    msg = message(view)
    assert msg.get("fill") == role(view, on) and msg.get("font_size") == 14.0 and msg.get("layout_height") == 20.0  # body_medium 14/20
    icon = bar(view, "lead.icon_box.icon")
    assert icon.get("fill") == role(view, on)
    label = bar(view, "end.action[reload].action_text")
    assert label.get("fill") == role(view, "primary" if variant == "info" else on)  # the action: primary on info, the variant's on_ role otherwise
    assert label.get("font_size") == 14.0 and label.get("font_weight") == 500  # label_large


def test_the_default_is_the_info_variant_with_one_polite_status(tmp_path):
    view, _ = opened(tmp_path)
    assert bar(view).get("fill") == role(view, "surface_container_low")
    assert message(view).get("role") == "status" and message(view).get("live") == "polite"


def test_the_divider_is_one_outline_variant_pixel_along_the_bottom_edge(tmp_path):
    view, _ = opened(tmp_path, "      Divider: true")
    line = b(view, "shell.divider")
    assert line.get("fill") == role(view, "outline_variant") and line.get("layout_height") == 1.0
    assert line.get("layout_y") == bar(view).get("layout_y") + bar(view).get("layout_height")
    assert b(view).get("layout_height") == 53.0
    view, _ = opened(tmp_path / "n")
    assert "root.b.shell.divider" not in view._built.nodes


def test_high_contrast_draws_a_one_pixel_outline_and_no_shadow_AC_BNR_8(tmp_path):
    view, _ = opened(tmp_path, high_contrast=True)
    assert bar(view).get("stroke_width") == 1.0 and bar(view).get("stroke_color") == role(view, "outline") and not bar(view).get("shadows")
    view, _ = opened(tmp_path / "n", high_contrast=False)
    assert not bar(view).get("stroke_width") and bar(view).get("shadows")


# -- AC-BNR-2: the geometry --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("level, height, button, pad_x, pad_y, icon, gap", [("default", 52, 40, 16, 6, 24, 8), ("compact", 44, 32, 12, 6, 20, 8), ("dense", 36, 28, 8, 4, 20, 4)])
def test_a_single_line_banner_is_52_44_and_36_high_AC_BNR_2(tmp_path, level, height, button, pad_x, pad_y, icon, gap):
    view, _ = opened(tmp_path, "      Dismissible: true", density=level)
    x, y, w, h = box(bar(view))
    assert (x, w, h) == (0.0, 600.0, float(height)) and tokens.density_token(level, "banner_height") == height
    reload_button = action(view, "reload")
    assert reload_button.get("layout_height") == float(button) and bar(view, "end.dismiss").get("layout_height") == float(button)
    assert bar(view, "lead").get("layout_x") == float(pad_x)  # horizontal padding
    assert bar(view, "lead").get("layout_y") - bar(view).get("layout_y") == float(pad_y)  # vertical padding
    assert bar(view, "lead.icon_box.icon").get("layout_width") == float(icon)
    assert bar(view, "end").get("layout_y") - bar(view).get("layout_y") == float(pad_y)
    end = bar(view, "end")
    assert bar(view).get("layout_x") + bar(view).get("layout_width") - (end.get("layout_x") + end.get("layout_width")) == float(pad_x)
    first, second = action(view, "reload"), action(view, "keep")
    assert second.get("layout_x") - (first.get("layout_x") + first.get("layout_width")) == float(gap)


@pytest.mark.parametrize("level, height", [("default", 52), ("compact", 44), ("dense", 36)])
def test_a_single_line_is_centered_on_the_icon_and_the_buttons_within_a_pixel_AC_BNR_2(tmp_path, level, height):
    view, _ = opened(tmp_path, "      Dismissible: true", density=level)
    center = lambda n: n.get("layout_y") + n.get("layout_height") / 2  # noqa: E731
    middle = center(bar(view))
    for node in (message(view), bar(view, "lead.icon_box.icon"), action(view, "reload"), bar(view, "end.dismiss")):
        assert abs(center(node) - middle) <= 1.0


@pytest.mark.parametrize("level, line, single", [("default", 20, 52), ("compact", 20, 44), ("dense", 20, 36)])
def test_a_second_line_adds_20_and_the_third_is_the_last_AC_BNR_2(tmp_path, level, line, single):
    view, vm = opened(tmp_path, density=level, width=600)
    assert bar(view).get("layout_height") == float(single)
    vm.text.set("word " * 70)  # more than three lines
    settle(view)
    assert message(view).get("layout_height") == 60.0  # three lines at most
    assert bar(view).get("layout_height") == single + 40.0
    vm.text.set("A message that needs a second line to say all of it. " * 2)  # two lines
    settle(view)
    assert bar(view).get("layout_height") == single + 20.0


def test_the_icon_and_the_actions_sit_on_the_first_line_of_a_tall_banner_AC_BNR_2(tmp_path):
    view, vm = opened(tmp_path, "      Dismissible: true")
    vm.text.set("word " * 70)
    settle(view)
    top = bar(view).get("layout_y") + 6.0
    assert bar(view, "lead.icon_box").get("layout_y") == top and action(view, "reload").get("layout_y") == top and bar(view, "end.dismiss").get("layout_y") == top


# -- AC-BNR-3: it takes room in the layout ----------------------------------------------------------------------------------


def test_the_banner_takes_layout_room_and_gives_it_back_AC_BNR_3(tmp_path):
    view, vm = opened(tmp_path)
    content = view.node("root.content")
    top, height = view.node("root.before").get("layout_height"), 400.0 - view.node("root.before").get("layout_height")
    assert b(view).get("layout_y") == top and b(view).get("layout_height") == 52.0
    assert content.get("layout_y") == top + 52.0 and content.get("layout_height") == height - 52.0  # starts at its bottom edge, shrinks by its height
    vm.open.set(False)
    settle(view)
    assert content.get("layout_y") == top and content.get("layout_height") == height  # removing it restores the content
    plain, _ = opened(tmp_path / "plain", banner=False)
    assert box(plain.node("root.content")) == box(content)  # bounds equal to a view that never had one


def test_it_is_not_an_overlay_and_a_closed_banner_has_no_nodes_AC_BNR_3(tmp_path):
    view, vm = opened(tmp_path)
    assert not view._shown_layers
    vm.open.set(False)
    settle(view)
    assert not [i for i in view._built.nodes if i.startswith("root.b.")] and b(view).get("layout_height") == 0.0
    vm.open.set(True)
    settle(view)
    assert bar(view).get("layout_height") == 52.0


# -- AC-BNR-5: the tree ----------------------------------------------------------------------------------------------------


def test_info_is_a_polite_status_named_group_with_named_buttons_AC_BNR_5(tmp_path):
    view, _ = opened(tmp_path, "      Summary: File changed on disk\n      Dismissible: true")
    assert bar(view).get("role") == "group" and bar(view).get("label") == "File changed on disk"
    msg = message(view)
    assert msg.get("role") == "status" and msg.get("live") == "polite" and msg.get("label") == "File changed on disk"
    assert (action(view, "reload").get("role"), action(view, "reload").get("label")) == ("button", "Reload")
    assert (action(view, "keep").get("role"), action(view, "keep").get("label")) == ("button", "Keep mine")
    assert (bar(view, "end.dismiss").get("role"), bar(view, "end.dismiss").get("label")) == ("button", "Dismiss")


def test_the_container_is_named_by_the_text_without_a_summary_AC_BNR_5(tmp_path):
    view, _ = opened(tmp_path)
    assert bar(view).get("label") == "File changed on disk"


@pytest.mark.parametrize("variant", ["warning", "error"])
def test_a_warning_or_error_is_a_polite_alert_AC_BNR_5(tmp_path, variant):
    view, _ = opened(tmp_path, f"      Variant: {variant}")
    assert message(view).get("role") == "alert" and message(view).get("live") == "polite"


@pytest.mark.parametrize("variant", ["info", "warning", "error"])
def test_a_banner_that_asks_for_a_decision_is_an_assertive_alert_AC_BNR_5(tmp_path, variant):
    view, _ = opened(tmp_path, f"      Variant: {variant}\n      Decision: true")
    assert message(view).get("role") == "alert" and message(view).get("live") == "assertive"


def test_the_icon_gives_the_severity_without_color_AC_BNR_12(tmp_path):
    glyphs, named = {}, {}
    for variant in ("info", "warning", "error"):
        view, _ = opened(tmp_path / variant, f"      Variant: {variant}")
        glyphs[variant] = bar(view, "lead.icon_box.icon").get("data")
        named[variant] = (bar(view, "lead.icon_box").get("label"), bar(view, "lead.icon_box").get("a11y_hidden"))
    assert len(set(glyphs.values())) == 3 and all(glyphs.values())  # three different shapes
    assert named == {"info": ("", True), "warning": ("Warning", False), "error": ("Error", False)}  # a warning and an error name their icon, an info one is decorative


def test_the_icon_can_be_replaced_or_dropped(tmp_path):
    plain, _ = opened(tmp_path / "p")
    view, _ = opened(tmp_path, "      Icon: settings")
    assert bar(view, "lead.icon_box.icon").get("data") != bar(plain, "lead.icon_box.icon").get("data")
    view, _ = opened(tmp_path / "n", "      Show_Icon: false")
    assert "root.b.shell.bar.lead.icon_box" not in view._built.nodes and message(view).get("layout_x") == 16.0


# -- actions --------------------------------------------------------------------------------------------------------------


def test_an_action_writes_its_value_and_closes_the_banner(tmp_path):
    view, vm = opened(tmp_path)
    view.window.simulate("click", node=action(view, "reload"))
    settle(view)
    assert vm.result.get() == "reload" and vm.open.get() is False
    assert not [i for i in view._built.nodes if i.startswith("root.b.")]


def test_an_action_with_keep_leaves_the_banner_open(tmp_path):
    actions = """      Actions {
        Item { Label: Retry, Value: retry, Keep: true }
        Item { Label: Close, Value: close }
      }"""
    view, vm = opened(tmp_path, actions=actions)
    view.window.simulate("click", node=action(view, "retry"))
    settle(view)
    assert vm.result.get() == "retry" and vm.open.get() is True and bar(view).get("layout_height") == 52.0
    view.window.simulate("click", node=action(view, "close"))
    settle(view)
    assert vm.result.get() == "close" and vm.open.get() is False


def test_at_most_two_actions_show(tmp_path):
    actions = """      Actions {
        Item { Label: One, Value: one }
        Item { Label: Two, Value: two }
        Item { Label: Three, Value: three }
      }"""
    view, _ = opened(tmp_path, actions=actions)
    shown = [i for i in view._built.nodes if i.startswith("root.b.shell.bar.end.action[") and i.endswith("]")]
    assert sorted(shown) == ["root.b.shell.bar.end.action[one]", "root.b.shell.bar.end.action[two]"]


def test_a_disabled_action_does_nothing(tmp_path):
    actions = """      Actions {
        Item { Label: Reload, Value: reload, Disabled: true }
      }"""
    view, vm = opened(tmp_path, actions=actions)
    assert action(view, "reload").get("disabled") is True
    view.window.simulate("click", node=action(view, "reload"))
    settle(view)
    assert vm.result.get() == "" and vm.open.get() is True


def test_an_action_runs_from_the_keyboard(tmp_path):
    view, vm = opened(tmp_path)
    action(view, "keep").focus()
    settle(view, 2)
    key(view, "enter")
    settle(view)
    assert vm.result.get() == "keep" and vm.open.get() is False


def test_a_banner_without_actions_has_no_end_part(tmp_path):
    view, _ = opened(tmp_path, actions="")
    assert "root.b.shell.bar.end" not in view._built.nodes


# -- AC-BNR-9: dismiss, Escape, no timeout ------------------------------------------------------------------------------------


def test_the_dismiss_control_closes_a_dismissible_banner_AC_BNR_9(tmp_path):
    view, vm = opened(tmp_path, "      Dismissible: true")
    vm.result.set("stale")
    view.window.simulate("click", node=bar(view, "end.dismiss"))
    settle(view)
    assert vm.open.get() is False and vm.result.get() == ""  # dismissed: no action value


def test_escape_closes_a_dismissible_banner_while_it_has_the_focus_AC_BNR_9(tmp_path):
    view, vm = opened(tmp_path, "      Dismissible: true")
    action(view, "reload").focus()
    settle(view, 2)
    key(view, "escape")
    settle(view)
    assert vm.open.get() is False and vm.result.get() == ""


def test_escape_elsewhere_does_nothing(tmp_path):
    view, vm = opened(tmp_path, "      Dismissible: true")
    view.node("root.before").focus()
    settle(view, 2)
    key(view, "escape")
    settle(view)
    assert vm.open.get() is True


def test_a_banner_that_is_not_dismissible_has_no_dismiss_control_and_ignores_escape_AC_BNR_9(tmp_path):
    view, vm = opened(tmp_path)
    assert "root.b.shell.bar.end.dismiss" not in view._built.nodes
    action(view, "reload").focus()
    settle(view, 2)
    key(view, "escape")
    settle(view)
    assert vm.open.get() is True and bar(view).get("layout_height") == 52.0


def test_a_banner_never_times_out_AC_BNR_9(tmp_path):
    view, vm = opened(tmp_path, "      Dismissible: true")
    for _ in range(12):
        view.window.advance(5000)  # 60 s
        assert vm.open.get() is True and bar(view).get("layout_height") == 52.0


# -- AC-BNR-7: no focus on appearance, Tab order ------------------------------------------------------------------------------


def test_it_takes_no_focus_when_it_appears_and_tab_reaches_the_first_action_AC_BNR_7(tmp_path):
    view, vm = opened(tmp_path, "      Dismissible: true")
    vm.open.set(False)
    settle(view)
    view.node("root.before").focus()
    settle(view, 2)
    vm.open.set(True)
    settle(view)
    assert view.node("root.before").get("focused") is True  # still where it was
    assert not any(view.node(i).get("focused") for i in view._built.nodes if i.startswith("root.b."))
    key(view, "tab")
    assert action(view, "reload").get("focused") is True  # the first action is next in the Tab order
    key(view, "tab")
    assert action(view, "keep").get("focused") is True
    key(view, "tab")
    assert bar(view, "end.dismiss").get("focused") is True


# -- text changes ---------------------------------------------------------------------------------------------------------


def test_the_text_follows_its_binding(tmp_path):
    view, vm = opened(tmp_path)
    vm.text.set("3 files changed on disk")
    settle(view)
    assert message(view).get("text") == "3 files changed on disk" and bar(view).get("label") == "3 files changed on disk"


# -- AC-BNR-10: narrow ----------------------------------------------------------------------------------------------------


def test_below_480_the_actions_are_on_their_own_row_below_the_text_at_the_end_AC_BNR_10(tmp_path):
    view, _ = opened(tmp_path, width=400)
    settle(view)
    text, end = bar(view, "lead"), bar(view, "end")
    assert end.get("layout_y") >= text.get("layout_y") + text.get("layout_height")  # below the text
    assert end.get("layout_x") + end.get("layout_width") == 400.0 - 16.0  # end-aligned
    assert bar(view).get("layout_height") == 6 + 40 + 8 + 40 + 6  # text row and button row


def test_at_480_and_above_the_actions_are_at_the_end_of_the_text_row_AC_BNR_10(tmp_path):
    for width in (480, 600):
        view, _ = opened(tmp_path / str(width), width=width)
        settle(view)
        text, end = bar(view, "lead"), bar(view, "end")
        assert end.get("layout_y") == text.get("layout_y") and end.get("layout_x") >= text.get("layout_x") + 1
        assert end.get("layout_x") + end.get("layout_width") == width - 16.0
        assert bar(view).get("layout_height") == 52.0


def test_a_narrow_banner_without_actions_keeps_one_row(tmp_path):
    view, _ = opened(tmp_path, width=400, actions="")
    settle(view)
    assert bar(view).get("layout_height") == 52.0


# -- AC-BNR-8: contrast ------------------------------------------------------------------------------------------------------


def _luminance(rgba):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b_ = (lin(c) for c in rgba[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b_


def _ratio(a, b_):
    hi, lo = sorted((_luminance(a), _luminance(b_)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@pytest.mark.parametrize("variant", ["info", "warning", "error"])
@pytest.mark.parametrize("mode", [{"dark": False}, {"dark": True}, {"dark": False, "high_contrast": True}, {"dark": True, "high_contrast": True}])
def test_text_icon_and_action_labels_have_the_contrast_of_the_spec_AC_BNR_8(tmp_path, variant, mode):
    view, _ = opened(tmp_path, f"      Variant: {variant}", **mode)
    ground = bar(view).get("fill")
    assert _ratio(message(view).get("fill"), ground) >= 4.5
    assert _ratio(bar(view, "lead.icon_box.icon").get("fill"), ground) >= 3.0
    for value in ("reload", "keep"):
        assert _ratio(bar(view, f"end.action[{value}].action_text").get("fill"), ground) >= 4.5
