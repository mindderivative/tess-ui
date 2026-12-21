"""Tabs scroll when they do not fit (UX spec Tabs: AC-TBS-3, AC-TBS-13, Layout and overflow, Motion): content widths between 72 and 264 dp, fixed until count x 72 is more than the bar, a bar that scrolls
with a thumb under the divider, the chosen and the focused tab scrolled fully into view, the indicator and divider scrolling with the tabs, reduced motion scrolling at once."""

import pytest

from tess_ui import App, Signal, ViewModel
from tess_ui import tabs as tabs_rules
from tess_ui.tabs import MAX_TAB, MIN_TAB, layout, reveal


def items(count, label="Section number"):
    return [{"value": f"v{i}", "label": f"{label} {i}"} for i in range(count)]


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.tab = Signal("v0")
        self.width = Signal(500.0)
        self.tabs = Signal(items(10))
        self.changes = 0


WIDGET = "Tabs { Name: t, Tabs: <| tabs |>, Selected: <| tab |>, Variant: VARIANT }"


def opened(tmp_path, variant="primary", reduced_motion=False, vm_setup=None):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(
        '---\nTDL: 0.2\nName: main\nTesserae: "0.6"\n---\n'
        "Container {\n  Name: main\n  Style { Flex_Direction: vertical, Align_Content: top_left, Width: <| width |>, Height: 300 }\n  Children {\n    " + WIDGET.replace("VARIANT", variant) + "\n  }\n}\n")
    app = App(root=tmp_path, reduced_motion=reduced_motion)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(3):
        view.window.advance(16)
    return view, app.bindings.viewmodel_for("main")


def settle(view, frames=40):
    for _ in range(frames):
        view.window.advance(16)


def resize(view, vm, width):
    """The region the bar is in changes width (the window resized)."""
    vm.width.set(width)
    settle(view, 4)
    view.window.simulate("resize", width=900, height=300)
    settle(view)


def tab(view, i):
    return view.node(f"root.t.bar.tab[v{i}]")


def bar(view):
    return view._built.outer["root.t.bar"]


def inside(view, i):
    """The tab lies fully in the bar's viewport at the bar's scroll offset."""
    t, b = tab(view, i), bar(view)  # (a node's layout_x is where it is drawn: the scroll offset is in it)
    left = t.get("layout_x") - b.get("layout_x")
    return left >= 0 and left + t.get("layout_width") <= b.get("layout_width")


# -- the rule (pure) ------------------------------------------------------------------------------------------------------------

def test_a_fixed_bar_gives_each_tab_the_tab_width_or_the_bar_over_the_count_but_not_under_72():
    rows = lambda count, avail, tw=120.0: [r["width"] for r in layout(items(count), "v0", avail, tw)["rows"]]  # noqa: E731
    assert rows(3, 500) == [120.0] * 3  # 120 fits: the tab width
    assert rows(5, 500) == [100.0] * 5  # 500 / 5 is less than 120: the share
    assert rows(6, 500) == [500 / 6] * 6 and not layout(items(6), "v0", 500, 120.0)["scrollable"]  # 6 x 72 = 432 still fits
    assert rows(2, 0) == [120.0] * 2  # not laid out yet: a fixed bar


def test_a_bar_scrolls_exactly_when_count_times_72_is_more_than_its_width():
    assert not layout(items(7), "v0", 504, 120.0)["scrollable"]  # 504 = 7 x 72
    assert layout(items(7), "v0", 503, 120.0)["scrollable"]
    assert layout(items(2), "v0", 143.0, 120.0)["scrollable"]


def test_a_scrolling_tab_is_as_wide_as_its_content_between_72_and_264():
    long = "A very long label that does not fit in two hundred sixty-four dp of tab, however wide the bar scrolls"
    info = layout([{"value": "a", "label": "Hi"}, {"value": "b", "label": "Settings"}, {"value": "c", "label": long}], "a", 100, 120.0)
    a, b, c = (r["width"] for r in info["rows"])
    assert info["scrollable"] and a == MIN_TAB and MIN_TAB < b < MAX_TAB and c == MAX_TAB
    assert [r["tooltip"] for r in info["rows"]] == ["", "", long]  # only the cut label has the tooltip
    assert [r["x"] for r in info["rows"]] == [0.0, a, a + b] and info["total"] == a + b + c


def test_the_chosen_tab_is_the_first_when_the_value_is_no_tab():
    assert layout(items(3), "nope", 500, 120.0)["current"] == {"x": 0.0, "width": 120.0, "left": 0.0}
    assert layout(items(3), "v2", 500, 120.0)["current"] == {"x": 240.0, "width": 120.0, "left": 240.0}


def test_the_chosen_tabs_left_edge_is_measured_from_the_right_end_of_the_row_in_rtl():
    assert layout(items(3), "v2", 500, 120.0, rtl=True)["current"] == {"x": 240.0, "width": 120.0, "left": 140.0}  # the row is as wide as the bar when the tabs do not fill it
    assert layout(items(12), "v0", 300, 120.0, rtl=True)["current"]["left"] == layout(items(12), "v0", 300, 120.0)["total"] - layout(items(12), "v0", 300, 120.0)["current"]["width"]


def test_reveal_moves_the_offset_as_little_as_it_takes_and_stays_within_the_tabs():
    assert reveal(0, 0, 100, 300, 1000) == 0  # in view already
    assert reveal(0, 250, 100, 300, 1000) == 50  # its end lines up with the edge
    assert reveal(400, 100, 100, 300, 1000) == 100  # its start lines up with the edge
    assert reveal(0, 900, 100, 300, 1000) == 700  # the last tab: the end of the tabs
    assert reveal(500, 0, 100, 300, 1000) == 0
    assert reveal(0, 0, 400, 300, 1000) == 0 and reveal(100, 150, 400, 300, 1000) == 150  # wider than the viewport: its start


# -- the view -------------------------------------------------------------------------------------------------------------------

def test_a_bar_that_fits_is_fixed_and_has_no_thumb(tmp_path):
    view, vm = opened(tmp_path)
    vm.tabs.set(items(4))
    settle(view)
    assert [tab(view, i).get("layout_width") for i in range(4)] == [120.0] * 4
    assert bar(view).get("layout_height") == 48.0 and bar(view).get("layout_width") == 500.0
    assert view.node("root.t.bar").get("layout_width") <= bar(view).get("layout_width")  # nothing overflows: no thumb
    assert "root.t.bar.bar_divider" not in view._built.specs and view.node("root.t.divider").get("layout_y") == bar(view).get("layout_y") + 48.0
    assert view.node("root.t.divider").get("layout_width") == 500.0  # the bar is as wide as its region


def test_tabs_share_a_narrow_fixed_bar(tmp_path):
    view, vm = opened(tmp_path)
    vm.tabs.set(items(6))  # 6 x 72 = 432 <= 500: fixed, each tab 500 / 6
    settle(view)
    assert all(abs(tab(view, i).get("layout_width") - 500 / 6) <= 1.0 for i in range(6))  # (the engine lays out in whole pixels)


def test_ten_tabs_scroll_with_a_thumb_under_the_divider(tmp_path):
    view, _ = opened(tmp_path)
    rows = layout(items(10), "v0", 500, 120.0)["rows"]
    assert [tab(view, i).get("layout_width") for i in range(10)] == [r["width"] for r in rows]
    assert view.node("root.t.bar").get("layout_width") > bar(view).get("layout_width") == 500.0  # more tabs than the bar is wide: it overflows
    assert bar(view).get("scrollbar_show") == "overflow" and bar(view).get("scrollbar_width") > 0  # the thumb
    divider = view.node("root.t.bar.bar_divider")
    assert divider.get("layout_y") == 48.0 and divider.get("layout_height") == 1.0 and divider.get("layout_width") == view.node("root.t.bar").get("layout_width")  # the divider scrolls with the tabs
    assert bar(view).get("layout_height") >= 48 + 1 + 12  # the thumb has its own lane below the divider
    assert tab(view, 0).get("layout_height") == 48.0 and bar(view).get("role") == "tablist"


def test_the_tabs_are_still_one_tab_stop(tmp_path):
    view, _ = opened(tmp_path)
    assert [tab(view, i).get("tab_index") for i in range(3)] == [0, -1, -1] and bar(view).get("focusable") is False


def test_the_wheel_scrolls_the_bar_sideways(tmp_path):
    view, _ = opened(tmp_path)
    view.window.simulate("wheel", node=bar(view), delta_x=0.0, delta_y=120.0)
    settle(view)
    assert bar(view).get("scroll_offset") > 0


def test_end_focuses_the_last_tab_and_scrolls_it_into_view_and_home_comes_back(tmp_path):
    view, vm = opened(tmp_path)
    tab(view, 0).focus()
    view.window.simulate("key_down", key="end")
    settle(view)
    assert vm.tab.get() == "v9" and inside(view, 9) and bar(view).get("scroll_offset") > 0
    view.window.simulate("key_down", key="home")
    settle(view)
    assert vm.tab.get() == "v0" and inside(view, 0) and bar(view).get("scroll_offset") == 0


def test_every_arrow_keeps_the_focused_and_the_chosen_tab_inside_the_viewport(tmp_path):
    view, vm = opened(tmp_path)
    tab(view, 0).focus()
    for step in range(10):
        view.window.simulate("key_down", key="arrow_right")
        settle(view)
        assert vm.tab.get() == f"v{(step + 1) % 10}" and inside(view, (step + 1) % 10)  # wrapping from the last to the first too
    view.window.simulate("key_down", key="arrow_left")
    settle(view)
    assert vm.tab.get() == "v9" and inside(view, 9)


def test_a_press_on_a_tab_that_is_partly_out_of_view_shows_it_whole(tmp_path):
    view, vm = opened(tmp_path)
    offset = tab(view, 4).get("layout_x") + tab(view, 4).get("layout_width") - 20  # the fifth tab's start is in view, its end is not
    assert not inside(view, 4)
    view.window.simulate("click", node=tab(view, 4))
    settle(view)
    assert vm.tab.get() == "v4" and inside(view, 4) and offset > 0


def test_a_chosen_value_that_a_signal_sets_is_scrolled_to(tmp_path):
    view, vm = opened(tmp_path)
    vm.tab.set("v9")
    settle(view)
    assert inside(view, 9) and bar(view).get("scroll_offset") == view.node("root.t.bar").get("layout_width") - 500.0  # the last tab ends at the end of the bar
    vm.tab.set("v2")
    settle(view)
    assert inside(view, 2) and not inside(view, 9)


def test_a_wheel_scroll_is_not_undone_by_the_next_change_elsewhere(tmp_path):
    view, vm = opened(tmp_path)
    view.window.simulate("wheel", node=bar(view), delta_x=0.0, delta_y=300.0)
    settle(view)
    held = bar(view).get("scroll_offset")
    resize(view, vm, 500.0)  # nothing about the tabs changed
    assert held > 0 and bar(view).get("scroll_offset") == held


def test_the_chosen_tab_stays_in_view_when_the_bar_is_resized(tmp_path):
    view, vm = opened(tmp_path)
    vm.tab.set("v9")
    settle(view)
    resize(view, vm, 300.0)
    assert bar(view).get("layout_width") == 300.0 and inside(view, 9)
    vm.tab.set("v5")
    settle(view)
    assert inside(view, 5)
    resize(view, vm, 250.0)
    assert inside(view, 5)


def test_a_bar_that_grows_wide_enough_is_fixed_again_and_at_its_start(tmp_path):
    view, vm = opened(tmp_path)
    vm.tab.set("v9")
    settle(view)
    assert bar(view).get("scroll_offset") > 0
    resize(view, vm, 800.0)  # 10 x 72 = 720 <= 800: fixed, every tab 80
    assert bar(view).get("scroll_offset") == 0 and tab(view, 9).get("layout_width") == 80.0 and "root.t.bar.bar_divider" not in view._built.specs


def test_the_indicator_scrolls_with_the_tabs_and_sits_under_the_chosen_one(tmp_path):
    view, vm = opened(tmp_path)
    vm.tab.set("v7")
    settle(view)
    ind = view.node("root.t.bar.indicator")
    assert ind.get("layout_x") == tab(view, 7).get("layout_x") + 12 and ind.get("layout_width") == tab(view, 7).get("layout_width") - 24
    assert inside(view, 7)  # in the same scrolling box as the tab: it moves with it


def test_the_secondary_indicator_spans_a_scrolling_tab(tmp_path):
    view, vm = opened(tmp_path, variant="secondary")
    vm.tab.set("v6")
    settle(view)
    ind = view.node("root.t.bar.indicator")
    assert ind.get("layout_x") == tab(view, 6).get("layout_x") and ind.get("layout_width") == tab(view, 6).get("layout_width")


def test_the_scroll_to_the_chosen_tab_takes_time_and_with_reduced_motion_none(tmp_path):
    view, vm = opened(tmp_path)
    vm.tab.set("v9")
    view.window.advance(16)
    view.window.advance(16)
    last = view.node("root.t.bar").get("layout_width") - 500.0
    assert 0 < bar(view).get("scroll_offset") < last  # on its way
    settle(view)
    assert bar(view).get("scroll_offset") == last
    (tmp_path / "rm").mkdir()
    still, vm = opened(tmp_path / "rm", reduced_motion=True)
    vm.tab.set("v9")
    still.window.advance(16)
    assert bar(still).get("scroll_offset") == still.node("root.t.bar").get("layout_width") - 500.0  # there within one frame


def test_a_cut_label_ends_with_an_ellipsis_and_the_tab_says_the_whole_label(tmp_path):
    view, vm = opened(tmp_path)
    long = "A very long label that does not fit in two hundred sixty-four dp of tab, however wide the bar scrolls"
    vm.tabs.set([{"value": f"v{i}", "label": long if i == 3 else f"Tab {i}"} for i in range(10)])
    settle(view)
    assert tab(view, 3).get("layout_width") == MAX_TAB
    tips = {i.id: i.tooltip["text"].get() for i in view.handle.composition.walk() if i.id in ("root.t.bar.tab[v2]", "root.t.bar.tab[v3]")}
    assert tips["root.t.bar.tab[v3]"] == long and not tips["root.t.bar.tab[v2]"]
    label = view.node("root.t.bar.tab[v3].label")
    assert label.get("overflow") == "ellipsis" and label.get("max_lines") == 1 and label.get("layout_width") == MAX_TAB - 24


def test_new_tabs_are_measured_again(tmp_path):
    view, vm = opened(tmp_path)
    vm.tabs.set(items(12))
    settle(view)
    assert tab(view, 11).get("layout_x") > 500 and view.node("root.t.bar.bar_divider").get("layout_width") == view.node("root.t.bar").get("layout_width")
