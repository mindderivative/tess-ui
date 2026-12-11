"""Reordering rows that lie in a row: the arithmetic of `tess_ui.drag` for a row that may wrap, a `Container` with `Flex_Direction: horizontal` and `Reorder_Items`, the Tab strip (`Tabs` with `Reorderable`) and the
chip group (`ChipGroup` with `Reorderable`): Alt+Left and Alt+Right, a pointer drag along the row (and onto another line of a wrapped one), Escape, the announcement, the chosen tab following the tab that moved."""

import pytest

from tess_ui import App, Signal, ViewModel, drag, reorder


def items(*pairs):
    return [{"value": v, "label": label} for v, label in pairs]


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.tabs = Signal(items(("a", "One"), ("b", "Two"), ("c", "Three"), ("d", "Four")))
        self.tab = Signal("b")
        self.chips = Signal(items(("a", "Alpha"), ("b", "Beta"), ("c", "Gamma")))
        self.tags = Signal(items(("x", "Ex"), ("y", "Why")))
        self.typed = Signal("")
        self.rows = Signal([{"id": i, "name": f"Row {i}"} for i in range(4)])
        self.moves = []

    def _move(self, signal, from_index, to_index):
        self.moves.append((from_index, to_index))
        found = list(signal.get())
        found.insert(to_index, found.pop(from_index))
        signal.set(found)

    def move_tab(self, from_index, to_index):
        self._move(self.tabs, from_index, to_index)

    def move_chip(self, from_index, to_index):
        self._move(self.chips, from_index, to_index)

    def move_tag(self, from_index, to_index):
        self._move(self.tags, from_index, to_index)

    def move_row(self, from_index, to_index):
        self._move(self.rows, from_index, to_index)


TABS = """    Tabs {
      Name: t
      Tabs: <| tabs |>
      Selected: <| tab |>
      REORDER
    }"""
CHIPS = """    ChipGroup {
      Name: g
      Chips: <| chips |>
      REORDER
    }"""
TAGS = """    ChipGroup {
      Name: g
      Mode: input
      Chips: <| tags |>
      Entry: <| typed |>
      Reorderable: true
      On_Reorder: "move_tag(event.from_index, event.to_index)"
    }"""
ROW = """    Container {
      Name: strip
      Reorderable: true
      Reorder_Items: item
      Style { Flex_Direction: horizontal, Width: 400, Height: 40 }
      Handlers {
        On_Reorder { Call { Action: move_row, Args: [<| event.from_index |>, <| event.to_index |>] } }
      }
      Children {
        For row In <| rows |> Key <| row.id |> {
          Container {
            Name: item
            Style { Width: 80, Height: 40, Background: surface }
            A11y { Focusable: true }
            Children {
              Text { Name: label, Text: <| row.name |>, Typography_Role: body_large, Style { Foreground: on_surface } }
            }
          }
        }
        Container {
          Name: extra
          Style { Width: 60, Height: 40, Background: surface }
          A11y { Focusable: true }
        }
      }
    }"""


def reorderable(move):
    return f'Reorderable: true\n      On_Reorder: "{move}(event.from_index, event.to_index)"'


def opened(tmp_path, body, width=500):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: {width}, Height: 300 }}
  Children {{
{body}
  }}
}}
""")
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(4):
        view.window.advance(16)
    return view, app.bindings.viewmodel_for("main")


def tabs_view(tmp_path, on=True):
    return opened(tmp_path, TABS.replace("REORDER", reorderable("move_tab") if on else ""))


def chips_view(tmp_path, width=500, on=True):
    return opened(tmp_path, CHIPS.replace("REORDER", reorderable("move_chip") if on else ""), width)


def tab(view, value):
    return view.node(f"root.t.bar.tab[{value}]")


def chip(view, value):
    return view.node(f"root.g.chip[{value}]")


def strip_rows(view):
    inst = next(i for i in view.handle.composition.walk() if i.id == "root.strip")
    return [view._built.outer[c.id] for c in inst.children if c.name == "item"]


def middle(node):
    return node.get("layout_x") + node.get("layout_width") / 2, node.get("layout_y") + node.get("layout_height") / 2


def settle(view, n=40):
    for _ in range(n):
        view.window.advance(16)


def press(view, node, key, **modifiers):
    node.focus()
    view.window.advance(16)
    view.window.simulate("key_down", key=key, **modifiers)
    settle(view, 3)


def drag_along(view, node, to, after=False, end=True, dy=0.0):
    """Press `node`, move a little, then to the near (or, `after`, the far) end of node `to`, and let go when `end`."""
    x, y = middle(node)
    view.window.simulate("pointer_down", x=x, y=y)
    view.window.simulate("pointer_move", x=x + 10, y=y)
    tx = to.get("layout_x") + (to.get("layout_width") - 4 if after else 4)
    ty = to.get("layout_y") + to.get("layout_height") / 2 + dy
    view.window.simulate("pointer_move", x=tx, y=ty)
    if end:
        view.window.simulate("pointer_up", x=tx, y=ty)
        settle(view, 3)


# -- the arithmetic of a row ---------------------------------------------------------------------------------------------------


ONE_LINE = [(0.0, 0.0, 100.0, 40.0), (100.0, 0.0, 100.0, 40.0), (200.0, 0.0, 100.0, 40.0)]
WRAPPED = [(0.0, 0.0, 100.0, 32.0), (108.0, 0.0, 100.0, 32.0), (0.0, 40.0, 100.0, 32.0)]


def test_a_row_that_does_not_wrap_is_one_line():
    assert drag.flow_lines(ONE_LINE) == [(0, 3)]
    assert drag.flow_lines([]) == []


def test_a_row_that_wraps_is_a_line_for_each_run_of_items_at_one_height():
    assert drag.flow_lines(WRAPPED) == [(0, 2), (2, 3)]


@pytest.mark.parametrize("x, slot, mark", [(-5.0, 0, 0.0), (49.0, 0, 0.0), (51.0, 1, 100.0), (151.0, 2, 200.0), (299.0, 3, 300.0), (900.0, 3, 300.0)])
def test_the_gap_in_a_row_is_the_one_the_pointer_is_nearest(x, slot, mark):
    found, at_x, at_y, length = drag.gap_at(ONE_LINE, (x, 20.0), "horizontal")
    assert (found, at_x, at_y, length) == (slot, mark, 0.0, 40.0)


def test_the_gap_in_a_wrapped_row_is_looked_for_in_the_nearest_line():
    assert drag.gap_at(WRAPPED, (150.0, 10.0), "horizontal") == (1, 104.0, 0.0, 32.0)  # between the two items of the first line
    assert drag.gap_at(WRAPPED, (150.0, 10.0), "horizontal")[0] == 1
    assert drag.gap_at(WRAPPED, (20.0, 45.0), "horizontal") == (2, 0.0, 40.0, 32.0)  # before the only item of the second line
    assert drag.gap_at(WRAPPED, (150.0, 45.0), "horizontal") == (3, 100.0, 40.0, 32.0)  # after it
    assert drag.gap_at(WRAPPED, (150.0, 500.0), "horizontal")[0] == 3  # far below: the last line
    assert drag.gap_at(WRAPPED, (150.0, -50.0), "horizontal")[0] == 1  # far above: the first line


def test_the_end_of_a_line_that_is_not_the_last_is_the_start_of_the_next_for_a_move():
    slot = drag.gap_at(WRAPPED, (500.0, 10.0), "horizontal")[0]
    assert slot == 2 and drag.move_target(0, slot) == 1 and drag.move_target(2, slot) == 2


def test_a_column_is_still_the_default_and_its_line_runs_across():
    rects = [(10.0, 0.0, 300.0, 40.0), (10.0, 40.0, 300.0, 40.0), (10.0, 80.0, 300.0, 40.0)]
    assert drag.gap_at(rects, (50.0, 70.0), "vertical", (10.0, 300.0)) == (2, 10.0, 80.0, 300.0)
    assert drag.gap_at(rects, (50.0, 500.0), across=(10.0, 300.0)) == (3, 10.0, 120.0, 300.0)


def test_a_drop_line_down_and_across_is_a_line_either_way(tmp_path):
    view, _ = chips_view(tmp_path)
    line = drag.DropLine(view.window, (255, 0, 0, 255))
    line.show(30.0, 10.0, 40.0, vertical=True)
    assert line.up
    line.show(0.0, 10.0, 80.0)
    line.hide()
    assert not line.up


# -- a container of rows in a row -----------------------------------------------------------------------------------------------


def test_the_axis_is_the_flex_direction_and_a_sideways_scroll_view_is_horizontal(tmp_path):
    view, _ = opened(tmp_path, ROW)
    assert view._reorder.axes == {"root.strip": "horizontal"}
    (tmp_path / "t").mkdir()
    other, _ = tabs_view(tmp_path / "t")
    assert other._reorder.axes == {"root.t.bar": "horizontal"}


def test_alt_right_moves_a_row_of_a_row_and_up_and_down_do_not(tmp_path):
    view, vm = opened(tmp_path, ROW)
    press(view, strip_rows(view)[1], "arrow_right", alt=True)
    assert vm.moves == [(1, 2)]
    press(view, strip_rows(view)[2], "arrow_down", alt=True)
    press(view, strip_rows(view)[2], "arrow_up", alt=True)
    assert vm.moves == [(1, 2)]


def test_the_child_that_is_not_a_row_is_not_counted_or_moved_to(tmp_path):
    view, vm = opened(tmp_path, ROW)
    press(view, strip_rows(view)[3], "arrow_right", alt=True)  # the last row: `extra` after it is not a place
    assert vm.moves == []
    press(view, strip_rows(view)[2], "arrow_right", alt=True)
    assert vm.moves == [(2, 3)] and view._reorder.announcer.get("label") == "Moved to position 4 of 4"


def test_a_drag_along_a_container_of_rows_in_a_row_moves_the_row(tmp_path):
    view, vm = opened(tmp_path, ROW)
    rows = strip_rows(view)
    drag_along(view, rows[0], rows[2], after=True)
    assert vm.moves == [(0, 2)]


# -- the tab strip ------------------------------------------------------------------------------------------------------------------


def test_the_tabs_are_the_rows_and_the_indicator_and_the_divider_are_not(tmp_path):
    view, vm = tabs_view(tmp_path)
    assert len(view._reorder._rows("root.t.bar")) == 4
    press(view, tab(view, "c"), "arrow_right", alt=True)
    assert view._reorder.announcer.get("label") == "Moved to position 4 of 4"


def test_alt_right_moves_a_tab_one_place_and_the_chosen_tab_stays_the_chosen_one(tmp_path):
    view, vm = tabs_view(tmp_path)
    press(view, tab(view, "b"), "arrow_right", alt=True)
    assert vm.moves == [(1, 2)]
    assert [t["value"] for t in vm.tabs.get()] == ["a", "c", "b", "d"]
    assert vm.tab.get() == "b"  # the focus did not move on to the next tab and choose it
    settle(view)
    assert tab(view, "b").get("layout_x") > tab(view, "c").get("layout_x")
    assert tab(view, "b").get("selected") is True
    assert view.node("root.t.bar.indicator").get("layout_x") == pytest.approx(tab(view, "b").get("layout_x") + 12)


def test_alt_left_moves_a_tab_back(tmp_path):
    view, vm = tabs_view(tmp_path)
    press(view, tab(view, "d"), "arrow_left", alt=True)
    assert vm.moves == [(3, 2)]
    assert vm.tab.get() == "d"  # the focus is on it, so it is the chosen tab, and it stays so


def test_the_first_tab_does_not_go_left_and_the_last_not_right(tmp_path):
    view, vm = tabs_view(tmp_path)
    press(view, tab(view, "a"), "arrow_left", alt=True)
    press(view, tab(view, "d"), "arrow_right", alt=True)
    assert vm.moves == []


def test_the_arrow_keys_without_alt_move_the_focus_and_no_tab(tmp_path):
    view, vm = tabs_view(tmp_path)
    press(view, tab(view, "b"), "arrow_right")
    assert vm.moves == [] and vm.tab.get() == "c"


def test_a_tab_dragged_along_the_bar_goes_where_it_is_let_go(tmp_path):
    view, vm = tabs_view(tmp_path)
    drag_along(view, tab(view, "a"), tab(view, "c"), after=True)
    assert vm.moves == [(0, 2)]
    assert [t["value"] for t in vm.tabs.get()] == ["b", "c", "a", "d"]
    assert view._reorder.session is None and view._reorder.announcer.get("label") == "Moved to position 3 of 4"


def test_a_tab_dragged_back_goes_before_the_one_it_is_over(tmp_path):
    view, vm = tabs_view(tmp_path)
    drag_along(view, tab(view, "d"), tab(view, "b"))
    assert vm.moves == [(3, 1)]


def test_a_tab_let_go_where_it_was_calls_nothing(tmp_path):
    view, vm = tabs_view(tmp_path)
    drag_along(view, tab(view, "c"), tab(view, "c"))
    assert vm.moves == []


def test_a_drag_of_a_tab_shows_a_ghost_and_a_line_and_escape_takes_them_down(tmp_path):
    view, vm = tabs_view(tmp_path)
    drag_along(view, tab(view, "a"), tab(view, "d"), after=True, end=False)
    state = view._reorder
    assert state.session is not None and state.session.active and state.ghost.up and state.line.up
    view.window.simulate("key_down", key="escape")
    settle(view, 3)
    x, y = middle(tab(view, "d"))
    view.window.simulate("pointer_up", x=x, y=y)
    settle(view, 3)
    assert vm.moves == [] and state.session is None and state.ghost is None and state.line is None


def test_a_bar_that_is_not_reorderable_has_no_drag(tmp_path):
    view, vm = tabs_view(tmp_path, on=False)
    assert getattr(view, "_reorder", None) is None or not view._reorder.lists
    press(view, tab(view, "b"), "arrow_right", alt=True)
    assert vm.moves == []


# -- the chip group -----------------------------------------------------------------------------------------------------------


def test_alt_right_and_alt_left_move_a_chip(tmp_path):
    view, vm = chips_view(tmp_path)
    press(view, chip(view, "b"), "arrow_right", alt=True)
    assert vm.moves == [(1, 2)] and [c["value"] for c in vm.chips.get()] == ["a", "c", "b"]
    press(view, chip(view, "b"), "arrow_left", alt=True)
    assert vm.moves == [(1, 2), (2, 1)]
    assert view._reorder.announcer.get("label") == "Moved to position 2 of 3"


def test_the_ends_of_a_chip_group_hold(tmp_path):
    view, vm = chips_view(tmp_path)
    press(view, chip(view, "a"), "arrow_left", alt=True)
    press(view, chip(view, "c"), "arrow_right", alt=True)
    assert vm.moves == []


def test_a_chip_dragged_along_its_row_goes_where_it_is_let_go(tmp_path):
    view, vm = chips_view(tmp_path)
    drag_along(view, chip(view, "a"), chip(view, "c"), after=True)
    assert vm.moves == [(0, 2)]
    drag_along(view, chip(view, "c"), chip(view, "b"))  # the order is b, c, a now: c goes before b
    assert vm.moves == [(0, 2), (1, 0)]


def test_a_chip_can_be_dragged_onto_the_line_a_wrapped_group_has_put_its_last_chip_on(tmp_path):
    view, vm = chips_view(tmp_path, width=140)
    assert chip(view, "c").get("layout_y") > chip(view, "a").get("layout_y")
    drag_along(view, chip(view, "a"), chip(view, "c"), after=True)
    assert vm.moves == [(0, 2)]


def test_a_chip_dragged_from_the_last_line_to_the_first_goes_there(tmp_path):
    view, vm = chips_view(tmp_path, width=140)
    drag_along(view, chip(view, "c"), chip(view, "a"))
    assert vm.moves == [(2, 0)]


def test_a_chip_dropped_where_it_was_calls_nothing(tmp_path):
    view, vm = chips_view(tmp_path)
    drag_along(view, chip(view, "b"), chip(view, "b"))
    assert vm.moves == []


def test_a_press_on_a_chip_that_does_not_become_a_drag_still_presses_it(tmp_path):
    view, vm = chips_view(tmp_path)
    view.window.simulate("click", node=chip(view, "a"))
    settle(view, 3)
    assert vm.moves == [] and view._reorder.session is None


def test_the_text_field_of_an_input_group_is_not_a_chip(tmp_path):
    view, vm = opened(tmp_path, TAGS)
    assert len(view._reorder._rows("root.g")) == 2
    press(view, view.node("root.g.chip[y]"), "arrow_right", alt=True)  # the last chip: the field after it is not a place
    assert vm.moves == []
    press(view, view.node("root.g.chip[x]"), "arrow_right", alt=True)
    assert vm.moves == [(0, 1)] and view._reorder.announcer.get("label") == "Moved to position 2 of 2"


def test_a_group_that_is_not_reorderable_has_no_drag(tmp_path):
    view, vm = chips_view(tmp_path, on=False)
    assert getattr(view, "_reorder", None) is None or not view._reorder.lists
    press(view, chip(view, "b"), "arrow_right", alt=True)
    assert vm.moves == []


def test_the_announcement_is_the_one_a_row_gives():
    assert reorder.announcement(2, 5) == "Moved to position 2 of 5"
