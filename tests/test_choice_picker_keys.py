"""Choice Picker AC-CHO-2, 4, 6: Alt+Down opens, the menu focuses the selected row, Enter and Space pick."""

import pytest

from test_choice_picker import Rig

MENU = "root.p.button.menu.surface"


@pytest.fixture
def rig(tmp_path):
    return Rig(tmp_path)


def open_with(rig, key, **mods):
    rig.node("root.p.button").focus()
    rig.settle(2)
    rig.view.window.simulate("key_down", key=key, **mods)
    rig.settle()


def test_alt_down_opens_the_menu_AC_CHO_2(rig):
    open_with(rig, "arrow_down", alt=True)
    assert rig.layers() == ["root.p.button.menu"]


def test_the_menu_focuses_the_selected_row_not_the_first_AC_CHO_2(tmp_path):
    r = Rig(tmp_path)
    r.node("root.p.button").focus()
    r.settle(2)
    r.key("arrow_down")
    r.key("arrow_down")
    r.key("enter")
    assert r.value() == "bottom"
    r.node("root.p.button").focus()
    r.settle(2)
    r.key("arrow_down")
    assert r.focused() == [f"{MENU}.row[2].item"]


def test_with_no_value_chosen_the_first_row_has_the_focus(tmp_path):
    r = Rig(tmp_path)
    r.node("root.p.button").focus()
    r.settle(2)
    r.key("arrow_down")
    assert r.focused() == [f"{MENU}.row[0].item"]  # top is the current value and the first row


def test_space_on_a_row_picks_it_once_and_closes_AC_CHO_4(rig):
    open_with(rig, "arrow_down")
    rig.key("arrow_down")  # the first row (the value) has the focus, LEFT is disabled: BOTTOM
    rig.key("space")
    assert rig.layers() == [] and rig.value() == "bottom" and rig.focused() == ["root.p.button"]


def test_enter_and_space_on_the_button_open_the_menu_AC_CHO_4(rig):
    open_with(rig, "enter")
    assert rig.layers() == ["root.p.button.menu"]
    rig.key("escape")
    open_with(rig, "space")
    assert rig.layers() == ["root.p.button.menu"]


def test_the_button_says_it_is_expanded_when_open_AC_CHO_6(rig):
    open_with(rig, "arrow_down")
    assert rig.node("root.p.button").get("expanded") is True
