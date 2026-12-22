"""Selection in a right-to-left text field (UI-2): shift with the arrows, select all, a double click and a drag, read against the visual order (the rectangles of the selected bytes). Needs an engine with
right-to-left support (skipped without one)."""

import pytest

from tests._engine import needs_direction
from tests._mirror import open_widget

pytestmark = needs_direction

HEBREW = "שלום עולם"  # two words of four letters, two bytes a letter: the first word is bytes 0..8, the space 8..9, the second 9..17


def _walk(node):
    yield node
    for child in node.children():
        yield from _walk(child)


def field_of(view):
    for node in _walk(view._built.outer["root.x"]):
        try:
            node.caret_rect()
        except ValueError:
            continue
        return node
    raise AssertionError("no text input")


def opened(tmp_path, text=HEBREW, way="rtl"):
    view = open_widget(tmp_path, f"TextInput {{ Name: x, Text: '{text}', Typography_Role: body_large, Style {{ Width: 300, Height: 40, Background: surface }} }}", way)
    field = field_of(view)
    field.focus()
    settle(view)
    return view, field


def settle(view, n=4):
    for _ in range(n):
        view.window.advance(16)


def key(view, name, **mods):
    view.window.simulate("key_down", key=name, **mods)
    settle(view, 2)


def rects(field, a, b):
    return [tuple(round(v, 1) for v in r) for r in field.text_rects(a, b)]


def box(node):
    return tuple(round(float(node.get(k)), 1) for k in ("layout_x", "layout_y", "layout_width", "layout_height"))


def test_shift_with_the_arrows_follows_the_visual_order(tmp_path):
    """From the start (the right) shift+Left selects toward the left, which is later in the text; from the end (the left) shift+Right selects back toward the start."""
    view, field = opened(tmp_path)
    key(view, "home")
    key(view, "arrow_left", shift=True)
    first = field.get("selection")
    key(view, "arrow_left", shift=True)
    assert first == (0, 2) and field.get("selection") == (0, 4)
    key(view, "arrow_right", shift=True)
    assert field.get("selection") == (0, 2)
    key(view, "end")
    key(view, "arrow_right", shift=True)
    assert field.get("selection") == (17, 15)


def test_select_all_and_the_word_keys(tmp_path):
    view, field = opened(tmp_path)
    key(view, "a", ctrl=True)
    assert field.get("selection") == (0, 17)
    key(view, "home")
    key(view, "arrow_left", ctrl=True, shift=True)
    assert field.get("selection") == (0, 8)  # the first word, which is the one at the right


def test_a_double_click_selects_the_word_under_the_pointer_and_a_drag_follows_the_pointer(tmp_path):
    view, field = opened(tmp_path)
    ox, oy = box(field)[:2]
    first = field.text_rects(0, 8)[0]
    x, y = ox + first[0] + first[2] / 2, oy + first[1] + first[3] / 2
    for _ in range(2):
        view.window.simulate("pointer_down", x=x, y=y)
        view.window.simulate("pointer_up", x=x, y=y)
    settle(view, 2)
    assert field.get("selection") == (0, 8)
    key(view, "home")
    full = field.text_rects(0, 17)[0]
    start, middle = ox + full[0] + full[2] - 2, ox + full[0] + full[2] / 2
    view.window.simulate("pointer_down", x=start, y=y)
    view.window.simulate("pointer_move", x=middle, y=y)
    view.window.simulate("pointer_up", x=middle, y=y)
    settle(view, 2)
    a, b = field.get("selection")
    assert a == 0 and 8 <= b <= 9  # from the right edge of the text to its middle: the first word and perhaps the space


@pytest.mark.xfail(strict=True, reason="the engine lays the text of a right-to-left text input out from the left edge of the node, not from its start edge (the right)")
def test_the_text_of_a_field_starts_at_its_right_edge(tmp_path):
    view, field = opened(tmp_path)
    width = box(field)[2]
    full = field.text_rects(0, 17)[0]
    assert abs((full[0] + full[2]) - width) <= 2.0, (full, width)
