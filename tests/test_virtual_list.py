"""#228: `widget: VirtualList` -- a long list that builds only the rows in view, and builds more as it scrolls."""

import pytest

from tess_ui import App, Signal, ViewModel
from tess_ui import scrolling
from tess_ui.spec.compose import Virtual
from tess_ui.spec.nodes import LoadError


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.rows = Signal([{"id": i, "name": f"Row {i}"} for i in range(10000)])
        self.top = Signal(True)
        self.end = Signal(False)
        self.offset = Signal(0.0)
        self.picked = Signal(-1)
        self.active = Signal(-1)


HEAD = """---
TDL: 0.2
Name: main
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 300, Height: 200 }
  Children {
    VirtualList {
      Name: list
      Item_Height: 40
      Scroll_Offset: <| offset |>
      At_Top: <| top |>
      At_End: <| end |>
      Style { Width: 300, Height: 200 }
"""
ROWS = """      Children {
        For row In <| rows |> Key <| row.id |> {
          Container {
            Name: row
            Style { Background: surface }
            Handlers { On_Click { Set { Target: picked, Value: <| row.id |> } } }
            Children {
              Text { Name: label, Text: <| row.name |>, Typography_Role: body_large, Style { Foreground: on_surface } }
            }
          }
        }
      }
"""
TAIL = "    }\n  }\n}\n"
VIEW = HEAD + ROWS + TAIL


def opened(tmp_path, text=VIEW):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(text)
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(4):
        view.window.advance(16)
    return view, app.bindings.viewmodel_for("main")


def scroll_to(view, vm, offset):
    vm.offset.set(float(offset))
    for _ in range(4):
        view.window.advance(16)


def built(view):
    return sorted(int(i.rsplit("row", 1)[1].strip("[]")) for i in view._built.specs if ".row[" in i and i.count(".") == 2)


def list_node(view):
    return view._built.outer["root.list"]


def test_only_the_rows_in_view_are_built(tmp_path):
    view, _ = opened(tmp_path)
    rows = built(view)
    assert rows[0] == 0 and rows[-1] <= 5 + 3 + 1 and len(rows) <= 12  # 200 / 40 = 5 in view, 3 more past the edge
    assert len(view._built.specs) < 60


def test_the_list_is_as_tall_as_all_its_rows(tmp_path):
    view, _ = opened(tmp_path)
    assert view._built.nodes["root.list"].get("layout_height") == 10000 * 40.0


def test_rows_sit_at_their_place_in_the_list(tmp_path):
    view, _ = opened(tmp_path)
    for index in (0, 1, 4):
        assert view.node(f"root.list.row[{index}]").get("layout_y") == index * 40.0
    assert view.node("root.list.row[3]").get("layout_height") == 40.0 and view.node("root.list.row[3].label").get("text") == "Row 3"


def test_scrolling_builds_the_rows_that_come_into_view_and_drops_the_ones_that_leave(tmp_path):
    view, vm = opened(tmp_path)
    scroll_to(view, vm, 4000)  # row 100 at the top
    rows = built(view)
    assert 100 in rows and 104 in rows and 0 not in rows and len(rows) <= 14
    assert min(rows) >= 100 - 3 - 1
    assert view.node("root.list.row[100]").get("layout_y") == 0.0 and view.node("root.list.row[102]").get("layout_y") == 80.0  # placed in the list, shown at its scroll position
    assert view.node("root.list.row[100].label").get("text") == "Row 100"


def test_a_row_far_down_is_reached_and_the_scroll_state_follows(tmp_path):
    view, vm = opened(tmp_path)
    scroll_to(view, vm, 10000 * 40 - 200)
    assert vm.end.get() is True and vm.top.get() is False
    assert 9999 in built(view) and len(built(view)) <= 14


def test_a_row_handles_its_own_events_with_its_own_values(tmp_path):
    view, vm = opened(tmp_path)
    scroll_to(view, vm, 2000)
    view.window.simulate("click", node=view.node("root.list.row[52]"))
    assert vm.picked.get() == 52


def test_changing_the_data_updates_the_rows_in_view_and_the_length(tmp_path):
    view, vm = opened(tmp_path)
    scroll_to(view, vm, 400)
    vm.rows.set([{"id": i, "name": f"New {i}"} for i in range(50)])
    for _ in range(4):
        view.window.advance(16)
    assert view.node("root.list.row[12].label").get("text") == "New 12"
    assert view._built.nodes["root.list"].get("layout_height") == 50 * 40.0
    assert max(built(view)) <= 49


def test_an_empty_list_builds_nothing(tmp_path):
    view, vm = opened(tmp_path)
    vm.rows.set([])
    for _ in range(4):
        view.window.advance(16)
    assert built(view) == [] and view._built.nodes["root.list"].get("layout_height") == 0.0


def test_a_short_list_builds_all_its_rows(tmp_path):
    view, vm = opened(tmp_path)
    vm.rows.set([{"id": i, "name": f"Row {i}"} for i in range(3)])
    for _ in range(4):
        view.window.advance(16)
    assert built(view) == [0, 1, 2]


@pytest.mark.parametrize("children, message", [
    ("      Children {\n        Container { Name: a }\n      }\n", "one child, and it has a 'for:'"),
    ("      Children {\n        For r In <| rows |> Key <| None |> { Container { Name: a } }\n      }\n", "a reactive 'for:' needs a 'key:'"),
    ("      Children {\n        For r In <| rows |> Key <| r.id |> { Container { Name: a } }\n        For r In <| rows |> Key <| r.id |> { Container { Name: b } }\n      }\n",
     "one child"),
])
def test_a_virtual_list_needs_one_looped_child_with_a_key(tmp_path, children, message):
    with pytest.raises(LoadError, match=message):
        opened(tmp_path, HEAD + children + TAIL)


def test_item_height_is_required(tmp_path):
    with pytest.raises(LoadError, match="'item_height' is required"):
        opened(tmp_path, VIEW.replace("      Item_Height: 40\n", ""))


def test_the_rows_built_are_those_in_view_and_the_overscan_each_side(tmp_path):
    view, vm = opened(tmp_path)
    scroll_to(view, vm, 4000)  # rows 100 to 105 are in view (200 / 40 = 5, and the one starting at the bottom edge)
    assert built(view) == list(range(97, 109))


def test_the_overscan_is_a_property(tmp_path):
    view, vm = opened(tmp_path, VIEW.replace("      Item_Height: 40\n", "      Item_Height: 40\n      Overscan: 0\n"))
    scroll_to(view, vm, 4000)
    assert built(view) == list(range(100, 106))


def test_a_row_put_in_front_moves_the_ones_after_it_down(tmp_path):
    view, vm = opened(tmp_path)
    assert view.node("root.list.row[0]").get("layout_y") == 0.0
    vm.rows.set([{"id": -1, "name": "First"}] + vm.rows.get())
    for _ in range(4):
        view.window.advance(16)
    assert view.node("root.list.row[0]").get("layout_y") == 40.0 and view.node("root.list.row[-1]").get("layout_y") == 0.0


def test_setting_the_window_it_already_has_does_nothing():
    window, seen = Virtual(lambda: 40.0, lambda: 3), []
    window._reconcile = lambda: seen.append(1)
    window.set_window(0, Virtual.INITIAL - 1)
    assert seen == []
    window.set_window(5, 20)
    window.set_window(5, 20)
    assert seen == [1]


def test_the_window_for_a_viewport_is_clamped_to_the_list():
    window = Virtual(lambda: 40.0, lambda: 3)
    window.count = 10
    assert window.window_for(0, 200) == (0, 8) and window.window_for(360, 200) == (6, 9)
    window.count = 0
    assert window.window_for(0, 200)[1] < window.window_for(0, 200)[0]  # nothing to build


# -- the active row and the keys; scroll_to_index (the List note's virtualized list) --------------------------------------------------

ACTIVE = VIEW.replace("      Scroll_Offset: <| offset |>\n", "      Scroll_Offset: <| offset |>\n      Active: <| active |>\n")


def press(view, key):
    view.window.simulate("key_down", key=key)
    for _ in range(4):
        view.window.advance(16)


def shows(view, row):
    offset = float(list_node(view).get("scroll_offset"))
    return offset <= row * 40 and (row + 1) * 40 <= offset + 200


def active_list(tmp_path):
    view, vm = opened(tmp_path, ACTIVE)
    list_node(view).focus()
    return view, vm


def test_the_arithmetic_of_a_row_in_view():
    assert scrolling.offset_for_row(3, 40, 200, 0) == 0 and scrolling.offset_for_row(5, 40, 200, 0) == 40  # nearest: none, then the least that shows it
    assert scrolling.offset_for_row(1, 40, 200, 400) == 40 and scrolling.offset_for_row(-1, 40, 200, 400) == 400
    assert scrolling.offset_for_row(50, 40, 200, 0, 100, "start") == 2000 and scrolling.offset_for_row(50, 40, 200, 0, 100, "end") == 1840
    assert scrolling.offset_for_row(50, 40, 200, 0, 100, "center") == 1920
    assert scrolling.offset_for_row(99, 40, 200, 0, 100, "start") == 100 * 40 - 200 and scrolling.offset_for_row(0, 40, 200, 100, 100, "center") == 0  # kept in the list
    assert scrolling.offset_for_row(2, 40, 200, 0, 3, "end") == 0  # a list shorter than its viewport does not scroll
    with pytest.raises(ValueError, match="align"):
        scrolling.offset_for_row(0, 40, 200, 0, 10, "middle")


def test_a_page_is_a_viewport_less_a_tenth_in_rows_rounded_down():
    assert scrolling.page_rows(200, 40) == 4 and scrolling.page_rows(400, 40) == 9 and scrolling.page_rows(20, 40) == 1


def test_the_keys_move_the_row_by_index_and_stop_at_the_ends():
    after = scrolling.row_after_key
    assert after("arrow_down", -1, 20, 4) == 0 and after("arrow_up", 0, 20, 4) == 0 and after("arrow_down", 19, 20, 4) == 19
    assert after("page_down", 0, 20, 4) == 4 and after("page_down", 18, 20, 4) == 19 and after("page_up", 2, 20, 4) == 0
    assert after("home", 7, 20, 4) == 0 and after("end", 7, 20, 4) == 19
    assert after("enter", 7, 20, 4) is None and after("end", 0, 0, 4) is None


def test_down_up_page_home_and_end_move_the_active_row_and_keep_it_in_view(tmp_path):
    view, vm = active_list(tmp_path)
    for key, want in [("arrow_down", 0), ("arrow_down", 1), ("arrow_down", 2), ("arrow_up", 1), ("page_down", 5), ("page_down", 9), ("page_up", 5), ("home", 0), ("arrow_up", 0)]:
        press(view, key)
        assert vm.active.get() == want and shows(view, want), (key, vm.active.get(), list_node(view).get("scroll_offset"))
    for _ in range(40):
        press(view, "arrow_down")
        assert shows(view, vm.active.get())
    assert vm.active.get() == 40


def test_end_and_home_reach_the_ends_of_ten_thousand_rows(tmp_path):
    view, vm = active_list(tmp_path)
    press(view, "end")
    assert vm.active.get() == 9999 and shows(view, 9999) and vm.end.get() is True
    rows = built(view)
    assert 9999 in rows and len(rows) <= 5 + 20  # the rows in view and no more than 20 more
    press(view, "arrow_down")
    assert vm.active.get() == 9999
    press(view, "home")
    assert vm.active.get() == 0 and list_node(view).get("scroll_offset") == 0.0 and vm.top.get() is True and 0 in built(view)


def test_the_list_says_which_row_is_active_while_it_is_built(tmp_path):
    view, vm = active_list(tmp_path)
    press(view, "arrow_down")
    press(view, "arrow_down")
    assert list_node(view).get("active_descendant") == view.node("root.list.row[1]")
    press(view, "end")
    assert list_node(view).get("active_descendant") == view.node("root.list.row[9999]")


def test_a_row_the_app_makes_active_is_scrolled_into_view(tmp_path):
    view, vm = opened(tmp_path, ACTIVE)
    vm.active.set(500)
    for _ in range(4):
        view.window.advance(16)
    assert shows(view, 500) and 500 in built(view)
    vm.active.set(3)
    for _ in range(4):
        view.window.advance(16)
    assert shows(view, 3)


def test_the_keys_are_the_engines_when_the_list_has_no_active_row(tmp_path):
    view, vm = opened(tmp_path)
    list_node(view).focus()
    press(view, "arrow_down")
    assert list_node(view).get("scroll_offset") > 0 and vm.active.get() == -1


def test_scroll_to_index_aligns_the_row(tmp_path):
    view, vm = opened(tmp_path)
    assert view.scroll_to_index("list", 5000, "center") is True
    for _ in range(4):
        view.window.advance(16)
    assert list_node(view).get("scroll_offset") == 5000 * 40 - 80 and vm.offset.get() == 5000 * 40 - 80  # the row in the middle, and the bound offset follows
    assert 5000 in built(view) and view.node("root.list.row[5000]").get("layout_y") == 80.0  # in the middle of the viewport
    view.scroll_to_index("list", 100, "start")
    assert list_node(view).get("scroll_offset") == 4000
    view.scroll_to_index("list", 100, "end")
    assert list_node(view).get("scroll_offset") == 101 * 40 - 200
    assert view.scroll_to_index("list", 100, "nearest") is False  # it shows already
    view.scroll_to_index("list", 9999, "start")
    assert list_node(view).get("scroll_offset") == 10000 * 40 - 200  # not past the end
    view.scroll_to_index("list", 0)
    assert list_node(view).get("scroll_offset") == 0


def test_scroll_to_index_refuses_what_is_not_a_row_of_a_list_on_the_screen(tmp_path):
    view, _ = opened(tmp_path)
    with pytest.raises(ValueError, match="not one of the list's 10000 rows"):
        view.scroll_to_index("list", 10000)
    with pytest.raises(ValueError, match="not one of"):
        view.scroll_to_index("list", -1)
    with pytest.raises(ValueError, match="no VirtualList by that name"):
        view.scroll_to_index("main", 0)
    with pytest.raises(ValueError, match="align"):
        view.scroll_to_index("list", 5, "middle")


def test_a_handler_scrolls_a_row_into_view_by_name(tmp_path):
    button = '    Container {\n      Name: go\n      Style { Width: 50, Height: 20 }\n      Handlers { On_Click: "scroll_to_index(\'list\', 7000, \'start\')" }\n    }\n'
    view, vm = opened(tmp_path, VIEW.replace("  Children {\n    VirtualList", "  Children {\n" + button + "    VirtualList", 1))
    view.window.simulate("click", node=view.node("root.go"))
    for _ in range(4):
        view.window.advance(16)
    assert list_node(view).get("scroll_offset") == 7000 * 40 and 7000 in built(view)
