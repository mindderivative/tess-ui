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


@pytest.mark.parametrize("way", ["ltr", "rtl"])
def test_the_popup_is_aligned_with_the_start_edge_of_the_pair(tmp_path, way):
    r = Rig(tmp_path / way, direction=way)
    r.click(BUTTON)
    assert r.is_open
    e = edges(r)
    start_pair, start_popup = (e["pair_right"], e["popup_right"]) if way == "rtl" else (e["pair"][0], e["popup"][0])
    assert abs(start_pair - start_popup) <= 1.0, e


def test_a_pair_that_fills_the_row_opens_its_popup_at_its_start_edge_in_rtl(tmp_path):
    r = Rig(tmp_path, props="Style { Width: 100% }", direction="rtl", width=700)
    r.click(BUTTON)
    assert r.is_open
    e = edges(r)
    x, _, w, _ = e["popup"]
    window = float(r.view.window.root.get("layout_width"))
    assert x + w <= window + 0.5 and x >= -0.5, e
    assert abs(e["pair_right"] - e["popup_right"]) <= 1.0, e
