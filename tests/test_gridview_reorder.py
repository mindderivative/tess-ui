"""Grid View, drag reorder (UI-16): `Reorderable` and `On_Reorder`. The arithmetic (the gap a pointer is nearest across the rows of a grid, the tile under it, where the keys move a tile, the groups rule, right to left)
is tested without a window as pure functions; the view with the engine, driven headless with `simulate` and the window's own clock: Alt with an arrow, a pointer drag across rows, Escape, the announcement, the
event's places, groups, right to left and the remembered rows after the app moved a tile. A real pointer drag across rows, touch and a screen reader are not tested here (UNVERIFIED)."""

import time

import pytest

from tess_ui import App, Signal, ViewModel, direction, drag, gridview

from test_gridview import built_tiles, current, focus, press, settle, tile

# -- the arithmetic, without a window -------------------------------------------------------------------------------------------

BODY = (10.0, 20.0, 400.0)  # left, top, width of the rows' viewport: three tiles of 128 and a gap of 8
SIZES = dict(row_h=128.0, tile_w=128.0, gap=8.0)


def day_items():
    days = ["A"] * 4 + ["B"] + ["C"] * 5
    return [{"id": f"i{i}", "label": f"Photo {i}", "day": day} for i, day in enumerate(days)]


def plain(total=10, count=3):
    return gridview.Layout(total, count)


def grouped(count=3):
    return gridview.Layout.of(day_items(), count, "day")


def drop(layout, source, x, y, offset=0.0, rtl=False):
    return gridview.drop_at(layout, source, (x, y), BODY, offset, SIZES["row_h"], SIZES["tile_w"], SIZES["gap"], rtl)


@pytest.mark.parametrize("across, row, slot", [
    (60.0, 0, 0), (70.0, 0, 1),  # the middle of the first tile is at 64
    (200.0, 0, 1), (201.0, 0, 2), (400.0, 0, 3),  # a row of three has three gaps in it and the one at its end
    (70.0, 1, 4), (2000.0, 1, 6),
    (70.0, 3, 10), (-50.0, 3, 9),  # the last row has one tile: its two gaps; further left or right is the end of the row
    (70.0, 40, 10),  # below the last row: the last row
    (70.0, -3, 1),  # above the first: the first
])
def test_the_gap_is_found_from_the_row_under_the_pointer_and_the_tiles_it_is_past_the_middle_of(across, row, slot):
    y = BODY[1] + row * 128.0 + 20.0
    assert drop(plain(), 0, BODY[0] + across, y).slot == slot


def test_the_scroll_moves_the_row_under_the_pointer_and_a_gap_is_shown_where_it_is():
    found = drop(plain(), 0, 80.0, BODY[1] + 10.0, offset=256.0)  # scrolled two rows: the pointer is over the third
    assert found == gridview.Drop(7, 2, 1)
    assert drop(plain(), 0, 80.0, BODY[1] + 10.0, offset=300.0).slot == 7  # in the room between two rows it is still the row it is in
    assert drop(plain(), 0, 80.0, BODY[1] + 130.0, offset=256.0).slot == 10  # the next row is the last, with one tile


def test_right_to_left_counts_from_the_right_edge():
    right = BODY[0] + BODY[2]
    for across in (60.0, 70.0, 201.0, 400.0):
        assert drop(plain(), 0, right - across, BODY[1] + 5.0, rtl=True) == drop(plain(), 0, BODY[0] + across, BODY[1] + 5.0)
    assert gridview.gap_x(1, 3, 10.0, 400.0, 128.0, 8.0) == 10.0 + 136.0 - 4.0
    assert gridview.gap_x(1, 3, 10.0, 400.0, 128.0, 8.0, rtl=True) == 10.0 + 400.0 - 132.0
    assert [gridview.gap_x(c, 3, 0.0, 400.0, 128.0, 8.0) for c in (0, 3)] == [0.0, 400.0] and gridview.gap_x(2, 2, 0.0, 400.0, 128.0, 8.0, rtl=True) == 400.0 - 264.0


def test_without_groups_a_tile_may_go_to_any_gap_and_a_gap_beside_it_moves_nothing():
    layout = plain()
    assert [drag.move_target(4, drop(layout, 4, BODY[0] + x, BODY[1] + y).slot) for x, y in ((70, 20), (60, 148), (300, 148), (400, 148), (10, 276))] == [1, 3, 4, 5, 5]
    assert drag.move_target(4, 4) == 4 and drag.move_target(4, 5) == 4  # the gaps before and after it
    assert drop(plain(0), 0, 50.0, 50.0) is None and drop(layout, 99, 50.0, 50.0) is None


def test_with_groups_a_tile_goes_no_further_than_its_group():
    layout = grouped()  # A: 0-3 (rows 3 and 1), B: 4, C: 5-9 (rows 3 and 2); list rows: heading, A, A, heading, B, heading, C, C
    row = lambda r: BODY[1] + r * 128.0 + 20.0
    assert drop(layout, 1, BODY[0] + 200.0, row(6)) == gridview.Drop(4, 1, 1)  # from A, over C: the end of A, shown at the end of its last row
    assert drop(layout, 6, BODY[0] + 70.0, row(1)) == gridview.Drop(5, 3, 0)  # from C, over A: the start of C
    assert drop(layout, 6, BODY[0] + 70.0, row(5)) == gridview.Drop(6, 3, 1)  # over C's own heading: its first row
    assert drop(layout, 4, BODY[0] + 70.0, row(6)).slot == 5 and drop(layout, 4, BODY[0] + 70.0, row(1)).slot == 4  # B holds one tile: its two gaps
    assert drop(layout, 7, BODY[0] + 400.0, row(7)) == gridview.Drop(10, 4, 2)  # the end of the last group


@pytest.mark.parametrize("index, key, expected", [
    (4, "arrow_right", 5), (4, "arrow_left", 3), (9, "arrow_right", None), (0, "arrow_left", None),
    (4, "arrow_down", 7), (7, "arrow_down", 9), (8, "arrow_down", 9),  # a row above a short last row: its last tile
    (9, "arrow_down", None), (4, "arrow_up", 1), (2, "arrow_up", None), (4, "home", None),
])
def test_alt_with_an_arrow_moves_a_tile_a_place_or_a_whole_row_and_not_past_the_ends(index, key, expected):
    assert plain().shift(index, key) == expected


@pytest.mark.parametrize("index, key, expected", [
    (3, "arrow_right", None), (4, "arrow_left", None), (0, "arrow_down", 3), (3, "arrow_up", 0), (4, "arrow_down", None), (4, "arrow_up", None),
    (6, "arrow_up", None), (7, "arrow_down", 9), (9, "arrow_right", None), (5, "arrow_right", 6), (1, "arrow_right", 2),
])
def test_with_groups_a_key_moves_a_tile_inside_its_group_only(index, key, expected):
    assert grouped().shift(index, key) == expected


def test_a_tile_at_a_point_is_found_in_the_rows_that_have_one():
    layout, row = grouped(), (lambda r, d=20.0: BODY[1] + r * 128.0 + d)
    found = lambda x, y, rtl=False, offset=0.0: gridview.tile_at(layout, (x, y), BODY, offset, 128.0, 128.0, 120.0, 8.0, rtl)
    assert found(BODY[0] + 140.0, row(1)) == 1 and found(BODY[0] + 140.0, row(0)) is None  # a heading is no tile
    assert found(BODY[0] + 140.0, row(1, 124.0)) is None and found(BODY[0] + 130.0, row(1)) is None  # the room between tiles
    assert found(BODY[0] + 300.0, row(2)) is None and found(BODY[0] + 10.0, row(2)) == 3  # the last row of A has one tile
    assert found(BODY[0] + 390.0, row(7), rtl=True) == 8 and found(BODY[0] + 390.0, row(7)) is None and found(BODY[0] + 10.0, row(99)) is None
    assert gridview.tile_at(gridview.Layout(0, 3), (50.0, 50.0), BODY, 0.0, 128.0, 128.0, 120.0, 8.0) is None


def test_the_rows_follow_a_list_the_app_moved_in_place_and_a_tile_that_changed_group():
    items = day_items()
    rows = gridview.rows_of(items, 3, "day")
    items.insert(0, items.pop(2))  # moved in place: the very list, in another order
    moved = gridview.rows_of(items, 3, "day")
    assert moved is not rows and [p for row in moved for p, _ in row if p >= 0] == list(range(10)) and moved[1][0][1]["id"] == "i2"
    assert gridview.Layout.of(items, 3, "day").span_of(0) == (0, 4)
    flat = gridview.rows_of(items, 3)
    items.insert(5, items.pop(0))
    assert gridview.rows_of(items, 3) is not flat and gridview.rows_of(items, 3)[0][0][1]["id"] == "i0"
    items = day_items()
    items[4] = {**items[4], "day": "A"}  # a record replaced with another group: the groups are cut again
    assert gridview.Layout.of(items, 3, "day").span_of(0) == (0, 5)


# -- the view -----------------------------------------------------------------------------------------------------------------------


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.items = Signal(day_items())
        self.picked = Signal([])
        self.moves = []

    def move_photo(self, from_index, to_index, reason):
        self.moves.append((from_index, to_index, reason))
        found = list(self.items.get())
        found.insert(to_index, found.pop(from_index))
        self.items.set(found)

    def ignore(self, from_index, to_index, reason):
        self.moves.append((from_index, to_index, reason))  # the app that does not move the tile


def opened(tmp_path, props="", count=10, height=300, width=400, mode="SINGLE", handler="move_photo", rtl=False):
    (tmp_path / "Views").mkdir(exist_ok=True)
    on = f'      On_Reorder: "{handler}(event.from_index, event.to_index, event.reason)"\n' if handler else ""
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 100%, Height: 100% }}
  Children {{
    GridView {{
      Name: g
      Label: Photos
      Items: <| items |>
      Selection_Mode: {mode}
      Selected: <| picked |>
{on}{props}      Style {{ Height: {height}, Width: {width} }}
    }}
  }}
}}
""")
    app = App(root=tmp_path, width=width + 40, height=height + 40)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    vm.items.set(day_items() if count == 10 else [{"id": f"i{i}", "label": f"Photo {i}"} for i in range(count)])
    app.show("main")
    if rtl:
        view.window.root.set(direction="rtl")
    settle(view)
    return view, vm


REORDER = "      Reorderable: true\n"


def middle(node):
    return node.get("layout_x") + node.get("layout_width") / 2, node.get("layout_y") + node.get("layout_height") / 2


def told(view):
    return view.node("root.g.announce.told").get("text")


def order(vm):
    return [item["id"] for item in vm.items.get()]


def pointer_drag(view, source, x, y, end=True):
    """Press the middle of tile `source`, move a little, then to the window point `(x, y)`, and let go there when `end`."""
    sx, sy = middle(source)
    view.window.simulate("pointer_down", x=sx, y=sy)
    view.window.simulate("pointer_move", x=sx + 10, y=sy)
    view.window.simulate("pointer_move", x=x, y=y)
    if end:
        view.window.simulate("pointer_up", x=x, y=y)
        settle(view, 3)


def test_alt_with_an_arrow_moves_the_current_tile_and_tells_the_app_the_places(tmp_path):
    view, vm = opened(tmp_path, REORDER, mode="NONE")
    focus(view)
    press(view, "arrow_right")
    press(view, "arrow_right", alt=True)
    assert vm.moves == [(0, 1, "keyboard")] and order(vm)[:3] == ["i1", "i0", "i2"]
    assert current(view) == 1  # the current tile is the one that moved
    press(view, "arrow_down", alt=True)
    assert vm.moves[-1] == (1, 4, "keyboard") and current(view) == 4  # a whole row of tiles (three places)
    before = len(vm.moves)
    press(view, "home", ctrl=True)
    press(view, "arrow_up", alt=True)  # nothing above the first row
    press(view, "arrow_left", alt=True)
    assert len(vm.moves) == before


def test_the_move_is_announced_with_its_place_and_the_total(tmp_path):
    view, vm = opened(tmp_path, REORDER)
    focus(view)
    press(view, "arrow_right")
    press(view, "arrow_right", alt=True)
    settle(view, 40)
    assert told(view) == "Moved to position 2 of 10"


def test_the_grid_does_not_change_its_items_and_a_tile_the_app_left_alone_keeps_the_current_place(tmp_path):
    view, vm = opened(tmp_path, REORDER, handler="ignore")
    focus(view)
    press(view, "arrow_right")
    press(view, "arrow_right", alt=True)
    assert vm.moves == [(0, 1, "keyboard")] and order(vm) == [f"i{i}" for i in range(10)] and current(view) == 0


def test_without_reorderable_alt_with_an_arrow_still_moves_the_current_tile_and_the_pointer_does_not_drag(tmp_path):
    view, vm = opened(tmp_path)
    focus(view)
    press(view, "arrow_right")
    press(view, "arrow_right", alt=True)
    assert current(view) == 1 and vm.moves == []
    pointer_drag(view, tile(view, (0, "i0")), *middle(tile(view, (1, "i4"))))
    assert vm.moves == [] and "_grid_drag" not in view.__dict__


def test_reorderable_with_no_handler_moves_nothing_and_says_nothing(tmp_path):
    view, vm = opened(tmp_path, REORDER, handler=None)
    focus(view)
    press(view, "arrow_right")
    press(view, "arrow_right", alt=True)
    settle(view, 40)
    assert vm.moves == [] and told(view) == "" and current(view) == 0


def test_alt_with_ctrl_or_shift_and_a_disabled_grid_do_not_move_a_tile(tmp_path):
    view, vm = opened(tmp_path, REORDER)
    focus(view)
    press(view, "arrow_right")
    press(view, "arrow_right", alt=True, ctrl=True)
    press(view, "arrow_right", alt=True, shift=True)
    assert vm.moves == []
    (tmp_path / "d").mkdir()
    other, vm2 = opened(tmp_path / "d", REORDER + "      Disabled: true\n")
    pointer_drag(other, tile(other, (0, "i0")), *middle(tile(other, (1, "i4"))))
    assert vm2.moves == []


def test_in_groups_a_tile_moves_inside_its_group_and_stops_at_its_edge(tmp_path):
    view, vm = opened(tmp_path, REORDER + "      Group_By: day\n", height=500)
    focus(view)
    press(view, "arrow_right")
    press(view, "end")  # the end of the first row of tiles: tile 2
    press(view, "arrow_right", alt=True)  # tile 2 goes to 3: the last place of group A
    assert vm.moves == [(2, 3, "keyboard")]
    press(view, "arrow_right", alt=True)  # past A: it stays in A
    assert vm.moves == [(2, 3, "keyboard")]
    press(view, "arrow_up", alt=True)  # tile 3 is in A's second row; the row above is A's first
    assert vm.moves[-1] == (3, 0, "keyboard") and current(view) == 0
    press(view, "arrow_up", alt=True)
    assert len(vm.moves) == 2


@pytest.mark.skipif(not direction.supported(), reason="the engine has no right-to-left support")
def test_right_to_left_swaps_the_keys_and_the_pointer_counts_from_the_right(tmp_path):
    view, vm = opened(tmp_path, REORDER, rtl=True)
    focus(view)
    press(view, "arrow_left")  # forward in right to left: the first tile
    press(view, "arrow_left", alt=True)  # and the same Alt+arrow moves it forward
    assert vm.moves == [(0, 1, "keyboard")]
    press(view, "arrow_right", alt=True)
    assert vm.moves[-1] == (1, 0, "keyboard")
    first, third = tile(view, (0, "i0")), tile(view, (0, "i2"))
    assert first.get("layout_x") > third.get("layout_x")  # the first tile is at the right
    pointer_drag(view, first, third.get("layout_x") + third.get("layout_width") - 4.0, middle(third)[1])  # the right half of the left-most tile: the gap before it
    assert vm.moves[-1] == (0, 2, "pointer") and order(vm)[:3] == ["i1", "i2", "i0"] or vm.moves[-1][:2] == (0, 1)


def test_a_pointer_drag_across_rows_tells_the_app_the_places_of_tiles_and_never_a_row(tmp_path):
    view, vm = opened(tmp_path, REORDER, mode="NONE")
    x, y = middle(tile(view, (2, "i7")))  # the third row: tiles 6 7 8
    pointer_drag(view, tile(view, (0, "i0")), x + 10.0, y)  # past the middle of tile 7: the gap before 8
    assert vm.moves == [(0, 7, "pointer")] and order(vm)[7] == "i0"
    settle(view, 40)
    assert told(view) == "Moved to position 8 of 10"


def test_a_drag_to_an_earlier_row_and_the_first_gap(tmp_path):
    view, vm = opened(tmp_path, REORDER, mode="NONE")
    x, y = middle(tile(view, (0, "i0")))
    pointer_drag(view, tile(view, (1, "i4")), x - 30.0, y)  # before the first tile
    assert vm.moves == [(4, 0, "pointer")] and order(vm)[0] == "i4"


def test_a_drop_beside_the_tile_or_a_short_move_or_escape_moves_nothing(tmp_path):
    view, vm = opened(tmp_path, REORDER, mode="NONE")
    x, y = middle(tile(view, (0, "i1")))
    pointer_drag(view, tile(view, (0, "i1")), x + 5.0, y)  # the gap right after the tile
    pointer_drag(view, tile(view, (0, "i1")), x - 5.0, y)  # the gap right before it
    sx, sy = middle(tile(view, (0, "i2")))
    view.window.simulate("pointer_down", x=sx, y=sy)
    view.window.simulate("pointer_move", x=sx + 2, y=sy)
    view.window.simulate("pointer_up", x=sx + 2, y=sy)
    ex, ey = middle(tile(view, (2, "i7")))
    pointer_drag(view, tile(view, (0, "i0")), ex, ey, end=False)
    view.window.simulate("key_down", key="escape")
    view.window.simulate("pointer_up", x=ex, y=ey)
    settle(view, 3)
    assert vm.moves == [] and order(vm) == [item["id"] for item in day_items()]


def test_a_drag_does_not_choose_the_tile(tmp_path):
    view, vm = opened(tmp_path, REORDER)
    x, y = middle(tile(view, (2, "i7")))
    pointer_drag(view, tile(view, (0, "i0")), x + 10.0, y)
    assert vm.moves and vm.picked.get() == []


def test_in_groups_a_pointer_drag_into_another_group_goes_to_the_end_of_its_own(tmp_path):
    view, vm = opened(tmp_path, REORDER + "      Group_By: day\n", height=900, mode="NONE")
    pointer_drag(view, tile(view, (1, "i0")), *middle(tile(view, (6, "i5"))))  # A's first tile, dropped over C
    assert vm.moves == [(0, 3, "pointer")]  # the end of A (the last of its four places)


def test_dragging_to_the_edge_scrolls_the_rows_and_a_drop_there_is_in_tiles_of_the_whole_list(tmp_path):
    view, vm = opened(tmp_path, REORDER, count=300, mode="NONE")
    body = view._built.outer["root.g.body"]
    sx, sy = middle(tile(view, (0, "i0")))
    view.window.simulate("pointer_down", x=sx, y=sy)
    view.window.simulate("pointer_move", x=sx + 10, y=sy)
    edge = body.get("layout_y") + body.get("layout_height") - 2.0
    view.window.simulate("pointer_move", x=sx, y=edge)
    settle(view, 60)
    assert float(body.get("scroll_offset") or 0.0) > 100.0
    view.window.simulate("pointer_up", x=sx, y=edge)
    settle(view, 3)
    assert vm.moves and vm.moves[0][0] == 0 and vm.moves[0][1] > 3 and vm.moves[0][2] == "pointer"  # a place in the list of 300, not in the rows built


def test_a_big_reorderable_grid_builds_the_same_tiles_and_cuts_the_rows_as_fast(tmp_path):
    start = time.perf_counter()
    view, vm = opened(tmp_path, REORDER, count=10000)
    elapsed = time.perf_counter() - start
    assert 0 < len(built_tiles(view)) < 60 and elapsed < 20
    items = vm.items.get()
    begin = time.perf_counter()
    for _ in range(20):
        gridview.rows_of(items, 3)
    assert (time.perf_counter() - begin) / 20 < 0.05
    print(f"10000 tiles, reorderable: {len(built_tiles(view))} built, {elapsed * 1000:.0f} ms to build the view")
