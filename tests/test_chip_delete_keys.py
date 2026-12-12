"""Chip AC-CHP-8, 10, 11, 12: Delete on an input chip, the 256 dp width with a tooltip, radio chips in a radiogroup."""

from test_chip_group import CHIPS, VM, chip, opened, settle


def focused(view):
    return [i for i, n in view._built.nodes.items() if n.get("focused") is True]


def input_group(tmp_path):
    return opened(tmp_path, "Mode: input, Chips: <| tags |>, Entry: <| typed |>")


def test_delete_removes_the_focused_input_chip_and_focuses_the_next_AC_CHP_8(tmp_path):
    view, vm = input_group(tmp_path)
    chip(view, "x").focus()
    settle(view, 2)
    view.window.simulate("key_down", key="delete")
    settle(view, 8)
    assert [c["value"] for c in vm.tags.get()] == ["y"]
    assert focused(view) == ["root.g.chip[y]"]


def test_backspace_on_the_last_chip_focuses_the_previous_one_AC_CHP_8(tmp_path):
    view, vm = input_group(tmp_path)
    chip(view, "y").focus()
    settle(view, 2)
    view.window.simulate("key_down", key="backspace")
    settle(view, 8)
    assert [c["value"] for c in vm.tags.get()] == ["x"] and focused(view) == ["root.g.chip[x]"]


def test_removing_the_only_chip_focuses_the_entry_field_AC_CHP_8(tmp_path):
    view, vm = input_group(tmp_path)
    vm.tags.set([{"value": "x", "label": "Ex"}])
    settle(view, 8)
    chip(view, "x").focus()
    settle(view, 2)
    view.window.simulate("key_down", key="delete")
    settle(view, 8)
    assert vm.tags.get() == [] and len(focused(view)) == 1 and focused(view)[0].startswith("root.g.entry")


def test_delete_does_nothing_on_a_chip_that_is_not_removable(tmp_path):
    view, vm = opened(tmp_path, "Mode: none, Chips " + CHIPS)
    chip(view, "a").focus()
    settle(view, 2)
    view.window.simulate("key_down", key="delete")
    settle(view, 8)
    assert chip(view, "a") is not None and vm.last.get() == ""


def test_a_long_label_is_cut_at_256_with_the_whole_label_as_its_tooltip_AC_CHP_11_12(tmp_path):
    long = "A very long chip label " * 8
    view, vm = opened(tmp_path, "Mode: input, Chips: <| tags |>", width=600)
    vm.tags.set([{"value": "l", "label": long}, {"value": "s", "label": "Short"}])
    settle(view, 6)
    big, small = chip(view, "l"), chip(view, "s")
    assert big.get("layout_width") == 256.0 and small.get("layout_width") < 256.0
    view.window.simulate("pointer_move", x=big.get("layout_x") + 20, y=big.get("layout_y") + 10)
    settle(view, 40)
    assert long in [t.get("text") for layer in view._tips.values() for t in layer[0].children()]


def test_a_short_chip_has_no_tooltip(tmp_path):
    view, _ = opened(tmp_path)
    small = chip(view, "a")
    view.window.simulate("pointer_move", x=small.get("layout_x") + 10, y=small.get("layout_y") + 10)
    settle(view, 40)
    assert not view._tips


def test_single_mode_chips_are_radios_in_a_radiogroup_AC_CHP_10(tmp_path):
    view, _ = opened(tmp_path, "Mode: single, Selected: <| one |>, Chips " + CHIPS)
    assert view.node("root.g").get("role") == "radiogroup"
    assert [chip(view, v).get("role") for v in "abc"] == ["radio"] * 3 and chip(view, "b").get("checked") is True


def test_multiple_mode_chips_stay_checkboxes_in_a_group(tmp_path):
    view, _ = opened(tmp_path, "Mode: multiple, Selected: <| many |>, Chips " + CHIPS)
    assert view.node("root.g").get("role") == "group" and chip(view, "a").get("role") == "checkbox"
