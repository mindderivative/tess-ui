"""The popup of a field in a right-to-left layout opens under the field's start edge (its right edge), not the left one (UI-2): the date range picker's popup, in a field that is narrower than the
popup and in one that fills its row. Needs an engine with right-to-left support (skipped without one)."""

import pytest

from tests._engine import needs_direction
from tests.test_date_range_picker import BUTTON, D, S, Rig

pytestmark = needs_direction


def edges(r):
    pair = r.rect(D + ".pair")
    x, y, w, h = r.rect(S)
    return {"pair": pair, "popup": (x, y, w, h), "pair_right": pair[0] + pair[2], "popup_right": x + w}


@pytest.mark.parametrize("way", ["ltr", pytest.param("rtl", marks=pytest.mark.xfail(strict=True, reason="on the dev engine (0.6.18.dev11) the engine's `align` is logical, so the toolkit's `align: end` for an rtl anchor lands at the anchor's LEFT edge: the popup is x 20 to 636 under a pair at 20 to 880 (its right edge should be 880); the toolkit follows the engine in a separate change"))])
def test_the_popup_is_aligned_with_the_start_edge_of_the_pair(tmp_path, way):
    r = Rig(tmp_path / way, direction=way)
    r.click(BUTTON)
    assert r.is_open
    e = edges(r)
    start_pair, start_popup = (e["pair_right"], e["popup_right"]) if way == "rtl" else (e["pair"][0], e["popup"][0])
    assert abs(start_pair - start_popup) <= 1.0, e


@pytest.mark.xfail(strict=True, reason="on the dev engine (0.6.18.dev11) the engine's `align` is logical, so the toolkit's `align: end` for an rtl anchor lands at the anchor's LEFT edge: the popup is x 20 to 636 under a pair at 20 to 680 (its right edge should be 680); the toolkit follows the engine in a separate change")
def test_a_pair_that_fills_the_row_opens_its_popup_at_its_start_edge_in_rtl(tmp_path):
    r = Rig(tmp_path, props="Style { Width: 100% }", direction="rtl", width=700)
    r.click(BUTTON)
    assert r.is_open
    e = edges(r)
    x, _, w, _ = e["popup"]
    window = float(r.view.window.root.get("layout_width"))
    assert x + w <= window + 0.5 and x >= -0.5, e
    assert abs(e["pair_right"] - e["popup_right"]) <= 1.0, e


HEBREW = "שלום עולם"


def _walk(node):
    yield node
    for child in node.children():
        yield from _walk(child)


def _is_input(node):
    try:
        node.caret_rect()
    except ValueError:
        return False
    return True


def test_the_caret_of_a_hebrew_field_starts_at_the_right_and_arrow_left_moves_it_left(tmp_path):
    """The caret of a right-to-left field: at the start of the text it is at the right edge of the text, at its end at the left, Home and End are the logical ones, and the arrow
    toward the left moves it toward the end of the text. Written to show what the engine gives (the numbers are in the message of a failure)."""
    from tests._mirror import open_widget

    view = open_widget(tmp_path, f"TextInput {{ Name: x, Text: '{HEBREW}', Typography_Role: body_large, Style {{ Width: 300, Background: surface }} }}", "rtl")
    field = next(n for n in _walk(view._built.outer["root.x"]) if _is_input(n))
    field.focus()
    seen = {}
    for name in ("home", "end"):
        view.window.simulate("key_down", key=name)
        for _ in range(4):
            view.window.advance(16)
        seen[name] = field.caret_rect()
    box = tuple(float(field.get(k)) for k in ("layout_x", "layout_width"))
    assert seen["home"][0] > seen["end"][0], (seen, box)
    view.window.simulate("key_down", key="arrow_right")
    for _ in range(4):
        view.window.advance(16)
    after_right = field.caret_rect()
    view.window.simulate("key_down", key="arrow_left")
    for _ in range(4):
        view.window.advance(16)
    after_left = field.caret_rect()
    assert after_left[0] < after_right[0], (seen, after_right, after_left, box)
