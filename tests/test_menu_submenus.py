"""Submenus of the Python `tess_ui.overlays.Menu` (UI-17), with the keys of the TDL `Menu` (`test_menu_nested_keys.py`): Right (Left in right to left), Enter and Space open the submenu of a row with its first row in
focus; the arrow back and Escape close that submenu only and give the focus back to its row; Home, End and a typed letter move; a press or the pointer entering the row opens it with the focus where it was; choosing
closes every level; `expanded` follows. Driven headless with `simulate`, no clock."""

import pytest

from tess_ui import direction
from tess_ui.overlays import Menu
from tess_ui.widgets import menu_item

from test_overlays import _frames, _outside, _window


def key(window, name, **mods):
    window.simulate("key_down", key=name, **mods)
    window.advance(16)


def focused(*menus):
    return [(i, j) for i, m in enumerate(menus) for j, item in enumerate(m.items) if item.get("focused")]


def nested(chosen):
    """A menu of Cut, Share (Mail, More (Alpha, Beta)) and Zoom."""
    menu = Menu(_WINDOW[0], [
        ("Cut", lambda: chosen.append("cut")),
        ("Share", [("Mail", lambda: chosen.append("mail")),
                   ("More", [("Alpha", lambda: chosen.append("alpha")), ("Beta", lambda: chosen.append("beta"))])]),
        ("Zoom", lambda: chosen.append("zoom")),
    ])
    return menu, menu.submenus[1], menu.submenus[1].submenus[1]


_WINDOW: list = []


def rig(chosen=None):
    window, anchor = _window()
    _WINDOW[:] = [window]
    top, sub, deep = nested([] if chosen is None else chosen)
    return window, anchor, top, sub, deep


def test_a_submenu_is_declared_with_a_list_and_draws_a_chevron():
    window, anchor, top, sub, deep = rig()
    assert list(top.submenus) == [1] and list(sub.submenus) == [1] and not deep.submenus
    assert top.items[1].get("expanded") is False and top.items[0].get("expanded") is None
    assert sub.node.get("label") == "Share" and deep.node.get("label") == "More" and sub.node.get("role") == "menu"
    top.open(anchor)
    window.advance(16)
    assert top.items[1].get("role") == "menuitem" and not sub.is_open


def test_right_opens_each_level_with_its_first_row_in_focus_and_expanded_follows():
    window, anchor, top, sub, deep = rig()
    top.open(anchor)
    top.items[1].focus()
    key(window, "arrow_right")
    assert sub.is_open and focused(top, sub) == [(1, 0)] and top.items[1].get("expanded") is True
    key(window, "arrow_down")
    key(window, "arrow_right")
    assert deep.is_open and focused(top, sub, deep) == [(2, 0)] and sub.items[1].get("expanded") is True
    assert sub.node.get("layout_x") >= top.node.get("layout_x") + top.node.get("layout_width") - 1  # beside the row, at its end


def test_enter_and_space_open_a_submenu_and_a_row_without_one_ignores_right():
    window, anchor, top, sub, deep = rig()
    top.open(anchor)
    top.items[1].focus()
    key(window, "enter")
    assert sub.is_open and focused(top, sub) == [(1, 0)]
    key(window, "arrow_left")
    assert not sub.is_open
    key(window, "space")
    assert sub.is_open and focused(top, sub) == [(1, 0)]
    sub.close()
    top.items[0].focus()
    key(window, "arrow_right")
    assert not sub.is_open and focused(top) == [(0, 0)]


def test_left_and_escape_close_only_the_focused_submenu_and_the_focus_goes_back_to_its_row():
    window, anchor, top, sub, deep = rig()
    top.open(anchor)
    top.items[1].focus()
    key(window, "arrow_right")
    key(window, "arrow_down")
    key(window, "arrow_right")
    key(window, "arrow_left")
    assert top.is_open and sub.is_open and not deep.is_open and focused(top, sub) == [(1, 1)] and sub.items[1].get("expanded") is False
    key(window, "arrow_right")
    key(window, "escape")
    assert top.is_open and sub.is_open and not deep.is_open
    key(window, "arrow_left")
    assert top.is_open and not sub.is_open and focused(top) == [(0, 1)]
    key(window, "arrow_left")  # in the first menu Left does nothing
    assert top.is_open
    key(window, "escape")
    assert not top.is_open


def test_home_end_and_a_letter_move_in_a_submenu_and_in_the_first_menu():
    window, anchor, top, sub, deep = rig()
    top.open(anchor)
    top.items[1].focus()
    key(window, "end")
    assert focused(top) == [(0, 2)]
    key(window, "home")
    assert focused(top) == [(0, 0)]
    key(window, "z")
    assert focused(top) == [(0, 2)]
    key(window, "arrow_up")
    key(window, "arrow_right")
    key(window, "end")
    assert focused(top, sub) == [(1, 1)]
    key(window, "home")
    key(window, "m")
    assert focused(top, sub) == [(1, 0)] and sub.is_open  # "m" is Mail, the first row: the letter wraps over the rest
    key(window, "m")
    assert focused(top, sub) == [(1, 1)]  # the next row that starts with it is More


def test_choosing_in_a_submenu_runs_it_and_closes_every_level():
    chosen = []
    window, anchor, top, sub, deep = rig(chosen)
    top.open(anchor)
    top.items[1].focus()
    key(window, "arrow_right")
    key(window, "arrow_down")
    key(window, "arrow_right")
    key(window, "enter")
    assert chosen == ["alpha"] and not (top.is_open or sub.is_open or deep.is_open)
    assert top.items[1].get("expanded") is False and sub.items[1].get("expanded") is False


def test_a_press_opens_a_submenu_without_moving_the_focus_and_hovering_a_plain_row_closes_it():
    window, anchor, top, sub, deep = rig()
    top.open(anchor)
    window.simulate("click", node=top.items[1])
    window.advance(16)
    assert sub.is_open and top.is_open and focused(top) == [(0, 1)] and focused(top, sub) == [(0, 1)]  # the press focused its own row
    window.simulate("pointer_move", x=top.items[0].get("layout_x") + 5, y=top.items[0].get("layout_y") + 5)
    window.advance(16)
    assert not sub.is_open and top.is_open


def test_the_pointer_entering_a_row_opens_its_submenu_at_once_and_one_submenu_is_open_at_a_time():
    window, anchor, top, sub, deep = rig()
    top.open(anchor)
    window.advance(16)
    window.simulate("pointer_move", x=top.items[1].get("layout_x") + 5, y=top.items[1].get("layout_y") + 5)
    window.advance(16)
    assert sub.is_open and focused(top) == [(0, 0)]


def test_an_outside_press_closes_the_whole_chain():
    window, anchor, top, sub, deep = rig()
    top.open(anchor)
    top.items[1].focus()
    key(window, "arrow_right")
    _outside(window)
    _frames(window, 32)
    assert not top.is_open and not sub.is_open


def test_menu_item_widgets_take_a_submenu_list():
    window, anchor = _window()
    chosen = []
    more = menu_item(window, "More", submenu=[("Deep", lambda: chosen.append("deep"))])
    plain = menu_item(window, "Chevron only", submenu=True)
    top = Menu(window, [more, plain])
    top.open(anchor)
    top.items[0].focus()
    key(window, "arrow_right")
    sub = top.submenus[0]
    assert list(top.submenus) == [0] and sub.is_open and more.part("submenu") is not None and plain.part("submenu") is not None
    key(window, "enter")
    assert chosen == ["deep"] and not top.is_open


@pytest.mark.skipif(not direction.supported(), reason="the engine has no right-to-left support")
def test_in_right_to_left_the_submenu_opens_at_the_start_and_the_arrows_swap():
    window, anchor, top, sub, deep = rig()
    window.root.set(direction="rtl")
    window.advance(16)
    top.open(anchor)
    top.items[1].focus()
    key(window, "arrow_right")
    assert not sub.is_open
    key(window, "arrow_left")
    assert sub.is_open and focused(top, sub) == [(1, 0)]
    assert sub.node.get("layout_x") + sub.node.get("layout_width") <= top.node.get("layout_x") + 1  # the left of the row
    key(window, "arrow_right")
    assert not sub.is_open and focused(top) == [(0, 1)]
