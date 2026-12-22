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
    view = open_widget(tmp_path, f"TextInput {{ Name: x, Text: '{text}', Typography_Role: body_large, Style {{ Width: 300, Background: surface }} }}", way)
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


def test_report(tmp_path):
    out = []
    view, field = opened(tmp_path)
    out.append(f"caret at start {field.caret_rect()} selection {field.get('selection')}")
    out.append(f"rect of the first word {rects(field, 0, 8)} second word {rects(field, 9, 17)}")
    key(view, "home")
    out.append(f"home: {field.get('selection')} caret {field.caret_rect()}")
    for n in range(2):
        key(view, "arrow_left", shift=True)
        out.append(f"shift+left {n + 1}: {field.get('selection')} rects {rects(field, *sorted(field.get('selection')))}")
    key(view, "arrow_right", shift=True)
    out.append(f"then shift+right: {field.get('selection')}")
    key(view, "a", ctrl=True)
    out.append(f"ctrl+a: {field.get('selection')} rects {rects(field, *sorted(field.get('selection')))}")
    key(view, "end")
    key(view, "arrow_right", shift=True)
    out.append(f"end then shift+right: {field.get('selection')}")
    key(view, "home")
    key(view, "arrow_left", ctrl=True, shift=True)
    out.append(f"home then ctrl+shift+left: {field.get('selection')}")
    key(view, "home")
    key(view, "arrow_left", ctrl=True)
    out.append(f"home then ctrl+left: {field.get('selection')}")
    # a double click on the first word (at the right) and the second (at the left)
    for name, (a, b) in (("first", (0, 8)), ("second", (9, 17))):
        key(view, "home")
        r = rects(field, a, b)[0]
        x, y = r[0] + r[2] / 2, r[1] + r[3] / 2
        for _ in range(2):
            view.window.simulate("pointer_down", node=field, x=x, y=y)
            view.window.simulate("pointer_up", node=field, x=x, y=y)
        settle(view, 2)
        out.append(f"double click on the {name} word at x={x:g}: {field.get('selection')}")
    # a drag from the right edge of the text to the middle
    full = rects(field, 0, 17)[0]
    key(view, "home")
    start_x, mid_x, y = full[0] + full[2] - 2, full[0] + full[2] / 2, full[1] + full[3] / 2
    view.window.simulate("pointer_down", node=field, x=start_x, y=y)
    view.window.simulate("pointer_move", node=field, x=mid_x, y=y)
    view.window.simulate("pointer_up", node=field, x=mid_x, y=y)
    settle(view, 2)
    out.append(f"drag from x={start_x:g} to x={mid_x:g}: {field.get('selection')} rects {rects(field, *sorted(field.get('selection')))}")
    assert False, "\n" + "\n".join(out)
