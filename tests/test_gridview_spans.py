"""Grid View, tiles of different widths (`Span_Field`): a tile may cover several columns of a row. The rules (`pack`, `tile_span`, `rows_of` and `Layout.of` with a span field, the keys, the drop and the tile under a point,
the gap line, right to left, the remembered rows) are tested without a window, against a plain packer written here; the view with the engine (the width of a spanned tile, a row that leaves a gap, the accessibility tree,
Up and Down by cells) is driven headless with `simulate`. A pointer drag with spans on a real window, touch and a screen reader are not tested here (UNVERIFIED)."""

import random

import pytest

from tess_ui import gridview

from test_gridview import current, focus, opened, press, settle, tile

# -- the packing, without a window --------------------------------------------------------------------------------------------


def plain_pack(spans, count):
    """The packing written the long way: rows of tile places, each tile in the open row if it fits, else in a new one."""
    rows, used = [], 0
    for at, span in enumerate(spans):
        span = max(1, min(span, count))
        if not rows or used + span > count:
            rows.append([])
            used = 0
        rows[-1].append(at)
        used += span
    return rows


@pytest.mark.parametrize("spans, count, rows", [
    ([1, 1, 1, 1, 1], 3, [[0, 1, 2], [3, 4]]),  # no spans: as before
    ([2, 1, 1, 2], 3, [[0, 1], [2, 3]]),
    ([2, 2, 1], 3, [[0], [1, 2]]),  # the second 2 does not fit what is left of the row: it starts the next
    ([2, 3, 1], 3, [[0], [1], [2]]),  # and the 1 after it is not put back into the room the first row left
    ([3, 1], 3, [[0], [1]]), ([5, 1], 3, [[0], [1]]),  # a span past the count is the count
    ([1, 2, 2, 1, 1, 1], 3, [[0, 1], [2, 3], [4, 5]]), ([], 3, []), ([2], 1, [[0]]),
    ([0, -4, 1], 3, [[0, 1, 2]]),  # below 1 is 1
])
def test_tiles_are_packed_in_order_and_one_that_does_not_fit_starts_the_next_row(spans, count, rows):
    ends, cols = gridview.pack(spans, count)
    assert [list(range(a, b)) for a, b in zip([0] + ends[:-1], ends)] == rows == plain_pack(spans, count)
    for row in rows:  # the cells of a row run from 0, one after another
        used = 0
        for at in row:
            assert cols[at] == used
            used += max(1, min(spans[at], count))
        assert used <= count


@pytest.mark.parametrize("value, count, span", [
    (2, 3, 2), ("2", 3, 2), (2.9, 3, 2), (9, 3, 3), (0, 3, 1), (-2, 3, 1), (None, 3, 1), ("wide", 3, 1), (float("nan"), 3, 1), (float("inf"), 3, 1), (True, 3, 1), ([2], 3, 1), (2, 1, 1),
])
def test_a_span_is_a_whole_number_from_one_to_the_count(value, count, span):
    assert gridview.tile_span({"span": value}, "span", count) == span


def test_no_field_a_missing_field_and_a_record_that_is_not_a_mapping_are_one_cell():
    assert gridview.tile_span({"span": 3}, "", 4) == 1 and gridview.tile_span({}, "span", 4) == 1 and gridview.tile_span("text", "span", 4) == 1 and gridview.tile_span(None, "span", 4) == 1


def test_a_spanned_tile_is_as_wide_as_its_cells_and_the_gaps_between():
    assert gridview.tile_width(400, 3, 8) == 128 and gridview.tile_width(400, 3, 8, 120, 1) == 128
    assert gridview.tile_width(400, 3, 8, 120, 2) == 264 and gridview.tile_width(400, 3, 8, 120, 3) == 400 and gridview.tile_width(400, 3, 8, 120, 9) == 400  # three cells are the row
    assert gridview.tile_width(0, 3, 8, 120, 2) == 248  # before the width is measured


def spanned(spans, extra=None):
    return [{"id": f"i{i}", "label": f"T{i}", "span": s, **(extra[i] if extra else {})} for i, s in enumerate(spans)]


def places(rows):
    return [[p for p, _ in r] for r in rows]


def test_the_rows_hold_the_tiles_the_packing_gives_and_are_remembered():
    items = spanned([2, 2, 1, 1, 3, 1])
    rows = gridview.rows_of(items, 3, "", "span")
    assert places(rows) == [[0], [1, 2], [3], [4], [5]] == plain_pack([2, 2, 1, 1, 3, 1], 3)
    assert gridview.rows_of(items, 3, "", "span") is rows and gridview.rows_of(items, 3, "", "span") is not gridview.rows_of(items, 3)
    assert places(gridview.rows_of(items, 3)) == [[0, 1, 2], [3, 4, 5]]  # with no span field the same list is cut as it was


def test_groups_start_a_new_row_and_the_heading_stays_a_row_of_its_own():
    items = spanned([1, 2, 1, 2, 1, 1], [{"day": "A"}, {"day": "A"}, {"day": "A"}, {"day": "B"}, {"day": "B"}, {"day": "B"}])
    rows = gridview.rows_of(items, 3, "day", "span")
    assert places(rows) == [[-1], [0, 1], [2], [-1], [3, 4], [5]]  # B begins a new row though the last row of A has room
    layout = gridview.Layout.of(items, 3, "day", "span")
    assert layout.starts == [0, 2, 3, 5] and layout.ends == [2, 3, 5, 6] and layout.at == [1, 2, 4, 5] and layout.span_of(1) == (0, 3) and layout.span_of(4) == (3, 6)
    assert layout.cells == [0, 1, 0, 0, 2, 0] and layout.widths == [1, 2, 1, 2, 1, 1] and layout.row_of(4) == 4 and layout.lines == 4


def test_the_rows_match_the_plain_packer_over_random_lists_counts_and_groups():
    rng = random.Random(7)
    for step in range(120):
        n, count = rng.randint(0, 40), rng.randint(1, 6)
        items = [{"id": f"i{i}", "span": rng.choice([1, 1, 1, 2, 3, 9, 0, None, "2"]), "g": rng.choice("AB")} for i in range(n)]
        for group in ("", "g"):
            rows = gridview.rows_of(items, count, group, "span")
            expect, at = [], 0
            while at < n:
                end = at + 1
                while group and end < n and items[end]["g"] == items[at]["g"]:
                    end += 1
                end = end if group else n
                if group:
                    expect.append([-1])
                spans = [gridview.tile_span(item, "span", count) for item in items[at:end]]
                expect.extend([at + p for p in row] for row in plain_pack(spans, count))
                at = end
            assert places(rows) == expect, (step, group, count)
            assert [p for r in rows for p, _ in r if p != gridview.HEADER] == list(range(n))  # the order is the records' own: nothing is reordered


# -- the remembered rows follow spans edited in place --------------------------------------------------------------------------


def test_a_span_edited_in_place_is_seen_by_the_rows_and_the_layout():
    items = spanned([1, 1, 1, 1, 1, 1])
    assert [len(r) for r in gridview.rows_of(items, 3, "", "span")] == [3, 3]
    items[0]["span"] = 2  # the same list, the same records
    assert places(gridview.rows_of(items, 3, "", "span")) == [[0, 1], [2, 3, 4], [5]]
    assert gridview.Layout.of(items, 3, "", "span").widths[0] == 2
    items[0]["span"] = 9  # past the count: the whole row
    assert places(gridview.rows_of(items, 3, "", "span")) == [[0], [1, 2, 3], [4, 5]]
    items[0]["span"] = 1
    assert [len(r) for r in gridview.rows_of(items, 3, "", "span")] == [3, 3]
    items.append({"id": "x", "span": 3})  # an item added in place
    assert places(gridview.rows_of(items, 3, "", "span"))[-1] == [6]
    items[2] = {"id": "y", "span": 2}  # a record replaced in place
    assert places(gridview.rows_of(items, 3, "", "span")) == plain_pack([1, 1, 2, 1, 1, 1, 3], 3)


def test_a_change_that_clamps_to_the_same_span_makes_nothing_again_and_what_is_kept_is_bounded():
    items = spanned([5, 1, 1])
    rows = gridview.rows_of(items, 3, "", "span")
    items[0]["span"] = 7  # both are 3 cells in rows of three
    assert gridview.rows_of(items, 3, "", "span") is rows
    for count in range(1, 9):  # more counts than are kept
        gridview.rows_of(items, count, "", "span")
        gridview.rows_of(items, count, "g", "span")
    entry = gridview._HELD[id(items)]
    assert len(entry.grouped) <= gridview.KEPT_COUNTS and len(entry.rows) <= gridview.KEPT_COUNTS


def test_a_list_with_no_span_field_is_cut_as_before_with_no_cells():
    items = [{"id": i, "g": "AB"[i // 5]} for i in range(10)]
    assert gridview.Layout.of(items, 3).cells is None and gridview.Layout.of(items, 3, "g").cells is None
    assert gridview.Layout.of(items, 3, "g", "span").cells is not None  # asking for a span field is what makes them (every record is then one cell)
    assert gridview.Layout.of(items, 3, "g", "span").starts == gridview.Layout.of(items, 3, "g").starts


# -- the keys, by cells ------------------------------------------------------------------------------------------------------


def layout_of(spans, count=4):
    return gridview.Layout.of(spanned(spans), count, "", "span")


# [A A B C]   A at 0 (cells 0-1), B at 1 (cell 2), C at 2 (cell 3)
# [D E E E]   D at 3 (cell 0), E at 4 (cells 1-3)
# [F F G .]   F at 5 (cells 0-1), G at 6 (cell 2)
SHAPE = [2, 1, 1, 1, 3, 2, 1]


@pytest.mark.parametrize("index, key, expected", [
    (0, "arrow_down", 3),  # A starts at cell 0, which D holds
    (1, "arrow_down", 4),  # B at cell 2: E covers cells 1-3
    (2, "arrow_down", 4), (3, "arrow_down", 5),  # D at cell 0: F covers 0-1
    (4, "arrow_down", 5),  # E starts at cell 1: F covers it
    (5, "arrow_down", 5), (6, "arrow_down", 6),  # the last row: stays
    (6, "arrow_up", 4), (5, "arrow_up", 3), (4, "arrow_up", 0), (3, "arrow_up", 0), (0, "arrow_up", 0), (2, "arrow_up", 2),
    (2, "arrow_left", 1), (2, "arrow_right", 3), (6, "arrow_right", 6), (0, "arrow_left", 0),  # left and right are tile by tile
])
def test_up_and_down_pick_the_tile_over_the_same_cells_not_the_same_index(index, key, expected):
    assert layout_of(SHAPE).move(index, key) == expected


def test_up_and_down_with_nothing_over_the_cell_go_to_the_last_tile_of_the_row():
    short = layout_of([1, 1, 1, 1, 1], 4)  # [a b c d] [e]
    assert short.move(3, "arrow_down") == 4 and short.move(4, "arrow_up") == 0
    mixed = layout_of([1, 1, 2, 2, 1, 1], 4)  # [a b C C] [d d e f]
    assert mixed.starts == [0, 3] and mixed.move(2, "arrow_down") == 4 and mixed.move(3, "arrow_up") == 0 and mixed.move(5, "arrow_up") == 2
    tall = layout_of([1, 3, 1, 1, 1, 1], 4)  # [a B B B] [c d e f]
    assert tall.move(1, "arrow_down") == 3 and tall.move(0, "arrow_down") == 2 and tall.move(4, "arrow_up") == 1


def test_home_and_end_go_to_the_ends_of_the_row_of_tiles_and_with_ctrl_of_the_grid():
    layout = layout_of(SHAPE)
    assert [layout.move(i, "home") for i in range(7)] == [0, 0, 0, 3, 3, 5, 5] and [layout.move(i, "end") for i in range(7)] == [2, 2, 2, 4, 4, 6, 6]
    assert layout.move(4, "home", ctrl=True) == 0 and layout.move(4, "end", ctrl=True) == 6
    assert layout.move(-1, "arrow_down") == 0 and layout.move(-1, "end", ctrl=True) == 6


def test_pages_move_whole_rows_of_tiles_by_cells():
    layout = layout_of(SHAPE)
    assert layout.move(0, "page_down", page=2) == 5 and layout.move(0, "page_down", page=9) == 5 and layout.move(6, "page_up", page=1) == 4
    assert layout.move(6, "page_up", page=2) == 1 and layout.move(6, "page_up", page=9) == 1  # G is at cell 2: B holds it
    assert layout.move(0, "page_up") == 0 and layout.move(6, "page_down") == 6


def test_alt_with_up_or_down_moves_a_tile_to_where_the_arrow_goes():
    layout = layout_of(SHAPE)
    assert layout.shift(4, "arrow_up") == 0 and layout.shift(0, "arrow_down") == 3 and layout.shift(0, "arrow_up") is None and layout.shift(2, "arrow_right") == 3 and layout.shift(6, "arrow_right") is None


# -- the drop and the tile under a point, by cells -----------------------------------------------------------------------------

BODY = (10.0, 20.0, 400.0)  # three cells of 128 and a gap of 8: a cell is 136 from the next
SIZES = dict(row_h=128.0, tile_w=128.0, gap=8.0)


def drop(layout, source, x, y, rtl=False):
    return gridview.drop_at(layout, source, (x, y), BODY, 0.0, SIZES["row_h"], SIZES["tile_w"], SIZES["gap"], rtl)


def at(layout, x, y, rtl=False):
    return gridview.tile_at(layout, (x, y), BODY, 0.0, SIZES["row_h"], SIZES["tile_w"], 120.0, SIZES["gap"], rtl)


def three():
    return gridview.Layout.of(spanned([2, 1, 3, 1]), 3, "", "span")  # [A A B] [C C C] [D]: A is 264 wide (middle 132), B starts at 272 (middle 336), C is 400 wide (middle 200)


@pytest.mark.parametrize("across, row, slot", [
    (100.0, 0, 0), (140.0, 0, 1),  # past A's middle (132): the gap after A
    (300.0, 0, 1), (340.0, 0, 2),  # B's middle is 336
    (190.0, 1, 2), (210.0, 1, 3),  # C alone in its row: its middle is 200, and the row ends after it
    (60.0, 2, 3), (70.0, 2, 4),  # D is one cell: middle 64
])
def test_the_drop_counts_the_tiles_whose_middle_the_pointer_is_past(across, row, slot):
    assert drop(three(), 0, BODY[0] + across, BODY[1] + row * 128.0 + 10.0).slot == slot


def test_the_drop_is_the_same_as_before_for_tiles_of_one_cell():
    plain = gridview.Layout(10, 3)
    ones = gridview.Layout.of(spanned([1] * 10), 3, "", "span")
    for across in range(-20, 460, 7):
        for row in range(0, 4):
            assert drop(ones, 0, BODY[0] + across, BODY[1] + row * 128.0 + 5.0) == drop(plain, 0, BODY[0] + across, BODY[1] + row * 128.0 + 5.0), (across, row)


def test_the_drop_in_right_to_left_counts_from_the_right_edge():
    right = BODY[0] + BODY[2]
    for across in (50.0, 140.0, 300.0, 340.0, 390.0):
        for row in range(3):
            y = BODY[1] + row * 128.0 + 10.0
            assert drop(three(), 3, right - across, y, rtl=True) == drop(three(), 3, BODY[0] + across, y)


def test_the_tile_under_a_point_is_the_one_whose_cells_hold_it_and_nothing_in_the_gaps_or_past_the_row():
    layout = three()
    assert at(layout, BODY[0] + 100.0, BODY[1] + 10.0) == 0 and at(layout, BODY[0] + 262.0, BODY[1] + 10.0) == 0  # A reaches 264
    assert at(layout, BODY[0] + 268.0, BODY[1] + 10.0) is None  # the gap between A and B
    assert at(layout, BODY[0] + 280.0, BODY[1] + 10.0) == 1 and at(layout, BODY[0] + 399.0, BODY[1] + 10.0) == 1
    assert at(layout, BODY[0] + 399.0, BODY[1] + 128.0 + 10.0) == 2 and at(layout, BODY[0] + 150.0, BODY[1] + 256.0 + 10.0) is None  # C is the whole row; past D
    assert at(layout, BODY[0] + 50.0, BODY[1] + 120.0) is None and at(layout, BODY[0] - 5.0, BODY[1] + 5.0) is None  # the room under a tile, and left of the grid
    right = BODY[0] + BODY[2]
    assert at(layout, right - 100.0, BODY[1] + 10.0, rtl=True) == 0 and at(layout, right - 280.0, BODY[1] + 10.0, rtl=True) == 1


def test_the_line_of_a_gap_is_at_its_cell_and_a_row_that_left_room_ends_at_its_last_tile():
    layout = gridview.Layout.of(spanned([2, 2, 1]), 3, "", "span")  # [A A .] [B B C]
    assert layout.row_cells(0) == 2 and layout.row_cells(1) == 3 and layout.gap_cell(0, 0) == 0 and layout.gap_cell(0, 1) == 2 and layout.gap_cell(1, 1) == 2 and layout.gap_cell(1, 2) == 3
    assert gridview.gap_x(layout.gap_cell(0, 1), layout.row_cells(0), 10.0, 400.0, 128.0, 8.0) == 10.0 + 264.0  # the right edge of A, where its row ends (the room after it is empty)
    assert gridview.gap_x(layout.gap_cell(1, 1), layout.row_cells(1), 10.0, 400.0, 128.0, 8.0) == 10.0 + 2 * 136.0 - 4.0  # between B and C: the middle of the gap
    assert gridview.gap_x(layout.gap_cell(1, 0), layout.row_cells(1), 10.0, 400.0, 128.0, 8.0, True) == 410.0
    plain = gridview.Layout(7, 3)
    assert [plain.gap_cell(2, c) for c in range(3)] == [0, 1, 2] and plain.row_cells(2) == 1 and plain.cell_of(6) == 0 and plain.width_of(6) == 1


def test_a_pointer_in_the_room_a_row_left_drops_at_the_end_of_that_row():
    layout = gridview.Layout.of(spanned([2, 2, 1]), 3, "", "span")  # [A A .] [B B C]
    found = drop(layout, 2, BODY[0] + 390.0, BODY[1] + 10.0)  # right of A in the first row, where the room is empty
    assert found.slot == 1 and (found.line, found.col) == (0, 1)
    assert layout.place_of(1, at_end=True) == (0, 1) and layout.place_of(1) == (1, 0)


# -- the view ----------------------------------------------------------------------------------------------------------------


def spanned_view(tmp_path, spans, **kw):
    view, vm = opened(tmp_path, props="      Span_Field: span\n", **kw)
    vm.items.set(spanned(spans, [{"icon": "image"} for _ in spans]))
    settle(view)
    return view, vm


def test_a_spanned_tile_is_wider_a_row_leaves_room_and_every_row_is_as_tall_as_before(tmp_path):
    view, vm = spanned_view(tmp_path, [2, 2, 1, 1, 1])  # 400 dp: three cells of 128 and 8 between; [A A .] [B B C] [D E]
    a, b, c, d = tile(view, (0, "i0")), tile(view, (1, "i1")), tile(view, (1, "i2")), tile(view, (2, "i3"))
    assert a.get("layout_width") == 264 and b.get("layout_width") == 264 and c.get("layout_width") == 128
    assert c.get("layout_x") - b.get("layout_x") == 272 and b.get("layout_x") == a.get("layout_x") and d.get("layout_x") == a.get("layout_x")
    assert b.get("layout_y") - a.get("layout_y") == 128 and d.get("layout_y") - b.get("layout_y") == 128 and a.get("layout_height") == 120


def test_the_accessibility_tree_counts_tiles_not_cells(tmp_path):
    view, vm = spanned_view(tmp_path, [2, 2, 1, 1, 1])
    first, last = tile(view, (0, "i0")), tile(view, (2, "i4"))
    assert (first.get("set_size"), first.get("pos_in_set")) == (5, 1) and (last.get("set_size"), last.get("pos_in_set")) == (5, 5)
    assert view.node("root.g").get("set_size") == 5


def test_up_and_down_in_the_view_move_by_cells(tmp_path):
    view, vm = spanned_view(tmp_path, [2, 2, 1, 1, 1])  # [A A .] [B B C] [D E]
    focus(view)
    press(view, "arrow_right")
    press(view, "arrow_down")
    assert current(view) == 1  # A starts at cell 0: B holds it
    press(view, "arrow_right")
    press(view, "arrow_down")
    assert current(view) == 4  # C is at cell 2 and the last row has two cells: its last tile
    press(view, "arrow_up")
    assert current(view) == 1  # E is at cell 1: B holds it
    press(view, "end", ctrl=True)
    assert current(view) == 4


def test_a_span_changed_in_a_new_list_is_seen_by_the_built_view(tmp_path):
    view, vm = spanned_view(tmp_path, [1, 1, 1, 1])
    assert tile(view, (0, "i0")).get("layout_width") == 128
    items = [dict(item) for item in vm.items.get()]
    items[0]["span"] = 3
    vm.items.set(items)  # a new list: the app's list is an equal one when only a record changed in place, which a signal does not announce
    settle(view)
    assert tile(view, (0, "i0")).get("layout_width") == 400 and tile(view, (1, "i1")).get("layout_y") - tile(view, (0, "i0")).get("layout_y") == 128


def test_a_grid_with_no_span_field_ignores_the_field(tmp_path):
    view, vm = opened(tmp_path)
    vm.items.set(spanned([2, 2, 3], [{"icon": "image"}] * 3))
    settle(view)
    assert tile(view, (0, "i0")).get("layout_width") == 128 and tile(view, (0, "i2")).get("layout_width") == 128
