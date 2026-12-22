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


def test_report(tmp_path):
    out = []
    view, field = opened(tmp_path)
    out.append(f"field resolved_direction {field.get('resolved_direction')} text_align {field.get('text_align') if True else ''} box {tuple(float(field.get(k)) for k in ('layout_x', 'layout_width', 'layout_height'))}")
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
    box = lambda n: tuple(round(float(n.get(k)), 1) for k in ("layout_x", "layout_y", "layout_width", "layout_height"))
    chain, n = [], field
    while n is not None:
        chain.append(box(n))
        n = n.parent()
    out.append(f"field box and its parents' boxes: {chain}")
    r = rects(field, 0, 8)[0]
    x, y = r[0] + r[2] / 2, r[1] + r[3] / 2
    key(view, "end")
    view.window.simulate("click", node=field, x=x, y=y)
    settle(view, 2)
    out.append(f"single click (event click, local x={x:g}) on the first word: {field.get('selection')} caret {field.caret_rect()}")
    key(view, "end")
    ox, oy = box(field)[0], box(field)[1]
    view.window.simulate("pointer_down", x=ox + x, y=oy + y)
    view.window.simulate("pointer_up", x=ox + x, y=oy + y)
    settle(view, 2)
    out.append(f"pointer down and up in window space ({ox + x:g}, {oy + y:g}): {field.get('selection')}")
    view.window.simulate("pointer_down", x=ox + x, y=oy + y)
    view.window.simulate("pointer_up", x=ox + x, y=oy + y)
    settle(view, 2)
    out.append(f"and again at once (a double click): {field.get('selection')}")
    key(view, "home")
    full = rects(field, 0, 17)[0]
    sx, mx, wy = ox + full[0] + full[2] - 2, ox + full[0] + full[2] / 2, oy + full[1] + full[3] / 2
    view.window.simulate("pointer_down", x=sx, y=wy)
    view.window.simulate("pointer_move", x=mx, y=wy)
    view.window.simulate("pointer_up", x=mx, y=wy)
    settle(view, 2)
    out.append(f"drag in window space from {sx:g} to {mx:g}: {field.get('selection')} rects {rects(field, *sorted(field.get('selection')))}")
    assert False, "\n" + "\n".join(out)
