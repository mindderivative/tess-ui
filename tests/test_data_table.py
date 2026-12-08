"""Data Table (UX spec Data Table, AC-TBL-*): columns, rows, a header that stays, sorting, selection by key, grid keys, resizing, virtual rows, the grid's accessibility tree.

The rules (`tess_ui.datatable`) are tested without a window; the view is tested with the engine: geometry per density, roles and names, the call log of the host's handlers, and
the state the grid holds (`cur_row`, `cur_col`, `anchor`, the widths). Time is the window's own (`advance`)."""

import pytest

from tess_ui import App, Signal, ViewModel, datatable, tokens
from tess_ui.shipped import shipped_views

# -- the rules, without a window -----------------------------------------------------------------------------------------------

COLUMNS = [
    {"key": "name", "title": "Name", "width": 200, "sortable": True, "resizable": True},
    {"key": "size", "title": "Size", "width": 100, "align": "END", "sortable": True, "resizable": True},
    {"key": "kind", "title": "Kind"},
]


def keys_of(count, prefix="r"):
    return [f"{prefix}{i}" for i in range(count)]


def grid(count=5, mode="MULTIPLE", **kw):
    keys = keys_of(count)
    return datatable.Grid(keys, datatable.columns_of(COLUMNS, {}, mode, "default"), mode, **kw)


def test_the_columns_take_their_width_their_minimum_and_a_flexible_last_one_AC_TBL_1():
    cols = datatable.columns_of(COLUMNS, {}, "NONE", "default")
    assert [(c["key"], c["width"], c["min_width"], c["flex"], c["x"]) for c in cols] == [("name", 200, 64, False, 0), ("size", 100, 64, False, 200), ("kind", 160, 64, True, 300)]
    assert [c["align"] for c in cols] == ["START", "END", "START"] and [c["sortable"] for c in cols] == [True, True, False]
    assert datatable.total_width(cols) == 460
    narrow = datatable.columns_of([{"key": "a", "width": 10}, {"key": "b", "min_width": 30, "width": 20}], {}, "NONE", "compact")
    assert [c["width"] for c in narrow] == [56, 30]  # never under the minimum: 56 dp at compact, or what the column says
    assert [c["flex"] for c in datatable.columns_of([{"key": "a", "width": 120}], {}, "NONE", "default")] == [False]  # a last column that gives a width does not flex


def test_a_width_the_user_set_wins_and_the_checkbox_column_comes_first():
    cols = datatable.columns_of(COLUMNS, {"name": 80.0, "kind": 90.0}, "MULTIPLE", "default")
    assert [(c["kind"], c["key"], c["width"], c["flex"]) for c in cols] == [("check", "", 48, False), ("data", "name", 80, False), ("data", "size", 100, False), ("data", "kind", 90, False)]
    assert [c["index"] for c in cols] == [0, 1, 2, 3] and [c["x"] for c in cols] == [0, 48, 128, 228]


@pytest.mark.parametrize("level, check, minimum", [("default", 48, 64), ("compact", 40, 56), ("dense", 32, 48)])
def test_the_geometry_follows_the_density_AC_TBL_1(level, check, minimum):
    cols = datatable.columns_of([{"key": "a", "width": 1}], {}, "MULTIPLE", level)
    assert (cols[0]["width"], cols[1]["width"]) == (check, minimum)
    assert tokens.density_token(level, "table_check_column") == check and tokens.density_token(level, "table_min_column") == minimum


def test_a_row_is_named_by_its_key_field_else_its_place():
    assert datatable.row_key_of({"id": "a"}, 3, "id") == "a" and datatable.row_key_of({"name": "x"}, 3, "id") == 3 and datatable.row_key_of({"path": 7}, 1, "path") == 7
    assert datatable.row_key_of({"id": ("a", 1)}, 0, "id") == "('a', 1)"  # a key is text or a number
    assert datatable.cell_text({"a": None, "b": 2.5, "c": True}, "a") == "" and datatable.cell_text({"b": 2.5}, "b") == "2.5" and datatable.cell_text({}, "zz") == ""
    assert datatable.cell_icon({"icons": {"a": "check"}}, "a") == "check" and datatable.cell_icon({"icons": {}}, "a") == "" and datatable.cell_icon({}, "a") == ""
    cols = datatable.columns_of(COLUMNS, {}, "MULTIPLE", "default")
    assert datatable.row_name({"name": "Report.pdf"}, cols) == "Report.pdf"


def test_sorting_cycles_none_ascending_descending_none_and_another_column_starts_at_ascending_AC_TBL_3():
    assert datatable.sort_cycle("name", "", "NONE") == ("name", "ASCENDING")
    assert datatable.sort_cycle("name", "name", "ASCENDING") == ("name", "DESCENDING")
    assert datatable.sort_cycle("name", "name", "DESCENDING") == ("", "NONE")
    assert datatable.sort_cycle("size", "name", "DESCENDING") == ("size", "ASCENDING")
    cols = datatable.columns_of(COLUMNS, {}, "NONE", "default")
    assert datatable.sort_said(cols, "name", "ASCENDING") == "Sorted by Name, ascending" and datatable.sort_said(cols, "size", "DESCENDING") == "Sorted by Size, descending"
    assert datatable.sort_said(cols, "", "NONE") == "Not sorted"


def test_a_header_cell_sorts_only_a_sortable_column_and_the_checkbox_cell_chooses_every_row_AC_TBL_3():
    g = grid()
    assert datatable.header(g, 1).sort == ("name", "ASCENDING") and datatable.header(g, 1).row == -1
    assert datatable.header(g, 3).sort is None and datatable.header(g, 3).selected is None  # Kind is not sortable
    assert datatable.header(g, 0).selected == keys_of(5) and datatable.header(g, 0).detail == "all"
    g.sort_column, g.sort_direction = "name", "ASCENDING"
    assert datatable.header(g, 1).sort == ("name", "DESCENDING")


def test_the_header_checkbox_chooses_all_from_none_or_some_and_clears_from_all_AC_TBL_8():
    assert datatable.toggle_all(grid(selected=[])).selected == keys_of(5)
    assert datatable.toggle_all(grid(selected=["r1"])).selected == keys_of(5)  # mixed: choose every row
    out = datatable.toggle_all(grid(selected=keys_of(5)))
    assert out.selected == [] and out.detail == "clear"
    assert datatable.check_state([{"id": k} for k in keys_of(3)], "id", []) is False
    assert datatable.check_state([{"id": k} for k in keys_of(3)], "id", ["r1"]) is None
    assert datatable.check_state([{"id": k} for k in keys_of(3)], "id", keys_of(3)) is True
    assert datatable.check_state([{"id": k} for k in keys_of(3)], "id", ["gone"]) is False  # a key that no row has now is none of them


def test_click_shift_click_ctrl_click_and_shift_click_give_the_ranges_of_the_selection_pattern_AC_TBL_7():
    g = grid()
    out = datatable.click(g, 1, 1)  # B
    assert (out.selected, out.anchor) == (["r1"], "r1")
    g.selected, g.anchor = out.selected, out.anchor
    out = datatable.click(g, 3, 1, shift=True)  # Shift+D
    assert (out.selected, out.anchor) == (["r1", "r2", "r3"], "r1")
    g.selected, g.anchor = out.selected, out.anchor
    out = datatable.click(g, 4, 1, ctrl=True)  # Ctrl+E
    assert (out.selected, out.anchor) == (["r1", "r2", "r3", "r4"], "r4")
    g.selected, g.anchor = out.selected, out.anchor
    out = datatable.click(g, 2, 1, shift=True)  # Shift+C: the range from the anchor E replaces the rest
    assert (out.selected, out.anchor) == (["r2", "r3", "r4"], "r4")
    g.selected, g.anchor = out.selected, out.anchor
    out = datatable.click(g, 0, 1, ctrl=True, shift=True)
    assert out.selected == ["r0", "r1", "r2", "r3", "r4"] and out.detail == "range"
    assert datatable.click(g, 3, 1, ctrl=True).selected == ["r2", "r4"]  # a toggle off


def test_a_press_in_the_checkbox_column_toggles_the_row_and_sets_the_anchor_AC_TBL_7():
    g = grid(selected=["r0"], anchor="r0")
    out = datatable.click(g, 2, 0)
    assert (out.selected, out.anchor, out.detail) == (["r0", "r2"], "r2", "toggle")
    g2 = grid(selected=["r0", "r2"], anchor="r2")
    assert datatable.click(g2, 2, 0).selected == ["r0"]


def test_single_chooses_one_row_and_none_chooses_nothing_AC_TBL_7():
    one = grid(mode="SINGLE")
    out = datatable.click(one, 2, 1)
    assert out.selected == ["r2"] and out.row == 2
    one.selected = ["r2"]
    assert datatable.click(one, 3, 1, ctrl=True).selected == ["r3"]  # Ctrl does not add a second row in SINGLE
    one.row = 0
    assert datatable.press(one, "space").selected == ["r0"]
    none = grid(mode="NONE")
    assert datatable.click(none, 2, 1).selected is None and (datatable.click(none, 2, 1).row, datatable.click(none, 2, 1).col) == (2, 1)
    none.row = 1
    assert datatable.press(none, "space").selected is None and datatable.press(none, "a", ctrl=True).selected is None


def test_a_key_chooses_a_stale_key_after_the_rows_it_names_no_longer_exist_keeps_its_place():
    g = grid(selected=["gone", "r1"], anchor="r1")
    assert datatable.click(g, 3, 1, ctrl=True).selected == ["r1", "r3", "gone"]  # the rows in order, then what no row has


def moves(g, key, **kw):
    out = datatable.press(g, key, **kw)
    return (out.row, out.col)


def test_the_arrows_move_one_cell_without_wrapping_and_up_from_the_first_row_reaches_the_header_AC_TBL_6():
    g = grid(row=-1, col=0)
    assert moves(g, "arrow_left") == (-1, 0) and moves(g, "arrow_up") == (-1, 0)
    assert moves(g, "arrow_right") == (-1, 1) and moves(g, "arrow_down") == (0, 0)
    g.row, g.col = 0, 3
    assert moves(g, "arrow_right") == (0, 3) and moves(g, "arrow_up") == (-1, 3)
    g.row, g.col = 4, 0
    assert moves(g, "arrow_down") == (4, 0) and moves(g, "arrow_left") == (4, 0)
    assert datatable.press(g, "tab") is None and datatable.press(g, "escape") is None  # keys the table does not use


def test_home_end_and_ctrl_home_end_go_to_the_ends_of_the_row_and_of_the_grid_AC_TBL_6():
    g = grid(row=2, col=1)
    assert moves(g, "home") == (2, 0) and moves(g, "end") == (2, 3)
    assert moves(g, "home", ctrl=True) == (-1, 0) and moves(g, "end", ctrl=True) == (4, 3)
    assert moves(grid(count=0, row=-1, col=2), "end", ctrl=True) == (-1, 3)  # no rows: the header is the last row
    assert moves(grid(count=0, row=-1), "arrow_down") == (-1, 0)


def test_a_page_key_moves_the_viewport_less_10_percent_in_whole_rows_AC_TBL_6():
    assert datatable.page_rows(400, 32) == 11 and datatable.page_rows(260, 40) == 5 and datatable.page_rows(10, 40) == 1  # floor(360 / 32), floor(234 / 40), at least one
    g = grid(count=100, row=10, col=1, viewport=400, row_height=32)
    assert moves(g, "page_down") == (21, 1) and moves(g, "page_up") == (0, 1)
    g.row = 95
    assert moves(g, "page_down") == (99, 1)
    g.row = -1
    assert moves(g, "page_up") == (-1, 1) and moves(g, "page_down") == (10, 1)


def test_enter_sorts_a_header_cell_toggles_all_in_the_checkbox_header_and_activates_a_row_AC_TBL_3():
    g = grid(row=-1, col=1)
    assert datatable.press(g, "enter").sort == ("name", "ASCENDING")
    g.col = 3
    assert datatable.press(g, "enter").sort is None  # not sortable
    g.col = 0
    assert datatable.press(g, "enter").selected == keys_of(5) and datatable.press(g, "space").selected == keys_of(5)
    g.row, g.col = 2, 1
    out = datatable.press(g, "enter")
    assert out.activate == 2 and out.selected is None  # Enter activates, it does not choose


def test_space_chooses_or_toggles_the_row_and_ctrl_a_chooses_every_row_AC_TBL_7():
    g = grid(row=1, col=1)
    out = datatable.press(g, "space")
    assert (out.selected, out.anchor, out.detail) == (["r1"], "r1", "toggle")
    g.selected = ["r1"]
    assert datatable.press(g, "space").selected == []
    assert datatable.press(g, " ", ctrl=True).selected == []  # Ctrl+Space toggles the same way
    assert datatable.press(g, "a", ctrl=True).selected == keys_of(5) and datatable.press(g, "a", ctrl=True).detail == "all"
    assert datatable.press(g, "escape") is None  # Escape never clears the selection


def test_shift_with_an_arrow_home_end_or_a_page_key_chooses_the_range_from_the_anchor_AC_TBL_7():
    g = grid(count=20, row=2, col=1, selected=["r2"], anchor="r2", viewport=200, row_height=40)
    out = datatable.press(g, "arrow_down", shift=True)
    assert (out.row, out.selected, out.anchor, out.detail) == (3, ["r2", "r3"], "r2", "range")
    g.row, g.selected = 3, ["r2", "r3"]
    assert datatable.press(g, "arrow_up", shift=True).selected == ["r2"]  # back to the anchor
    g.row = 2
    out = datatable.press(g, "arrow_up", shift=True)
    assert (out.row, out.selected) == (1, ["r1", "r2"])
    out = datatable.press(g, "end", shift=True)
    assert out.row == 19 and out.selected == keys_of(20)[2:] and out.col == 1  # Shift+End: the rows down to the last
    out = datatable.press(g, "home", shift=True)
    assert out.row == 0 and out.selected == ["r0", "r1", "r2"]
    out = datatable.press(g, "page_down", shift=True)
    assert out.row == 2 + 4 and out.selected == keys_of(20)[2:7]  # floor(180 / 40) = 4 rows
    plain = datatable.press(g, "arrow_down")
    assert plain.selected is None  # focus and selection are separate
    single = grid(count=5, mode="SINGLE", row=1, selected=["r1"], anchor="r1")
    assert datatable.press(single, "arrow_down", shift=True).selected is None  # a range is for MULTIPLE


def test_ctrl_left_and_right_on_a_resizable_header_cell_ask_for_8_dp_AC_TBL_10():
    g = grid(row=-1, col=1)
    assert datatable.press(g, "arrow_right", ctrl=True).resize == ("name", 8.0) and datatable.press(g, "arrow_left", ctrl=True).resize == ("name", -8.0)
    g.col = 3
    assert datatable.press(g, "arrow_right", ctrl=True).resize is None  # Kind is not resizable
    g.row, g.col = 1, 1
    assert datatable.press(g, "arrow_right", ctrl=True).resize is None  # only on the header row


def test_scrolling_to_a_cell_is_the_least_distance_AC_TBL_15():
    assert datatable.scroll_y_for(0, 32, 400, 0) == 0 and datatable.scroll_y_for(11, 32, 400, 0) == 0
    assert datatable.scroll_y_for(12, 32, 400, 0) == 13 * 32 - 400 and datatable.scroll_y_for(3, 32, 400, 500) == 96
    assert datatable.scroll_y_for(-1, 32, 400, 500) == 500  # the header never scrolls
    cols = datatable.columns_of(COLUMNS, {}, "MULTIPLE", "default")  # 0..48, 48..248, 248..348, 348..508
    assert datatable.scroll_x_for(cols, 3, 300, 0) == 508 - 300 and datatable.scroll_x_for(cols, 1, 300, 200) == 48 and datatable.scroll_x_for(cols, 2, 300, 100) == 100
    assert datatable.col_at(cols, 10) == 0 and datatable.col_at(cols, 100) == 1 and datatable.col_at(cols, 9999) == 3 and datatable.col_at(cols, None, 2) == 2


def test_a_tooltip_is_the_text_when_it_does_not_fit_the_cell_AC_TBL_13():
    class Eight:
        def measure_text(self, text, **_):
            return (8.0 * len(text), 16.0)

    saved = datatable._window
    datatable._measured.clear()
    datatable._window = Eight()
    try:
        assert datatable.tip("Short", 100, "") == "" and datatable.tip("A longer text than the cell", 100, "") == "A longer text than the cell"
        assert datatable.tip("12345678", 88, "default") == "" and datatable.tip("123456789", 88, "default") == "123456789"  # 88 less 24 padding is 64 dp: eight characters
        assert datatable.tip("123456", 88, "default", header=True) != ""  # a header title also leaves room for the sort indicator and its gap: 88 - 24 - 26 = 38
        assert datatable.tip("1234", 88, "default", icon=True) == "" and datatable.tip("12345678", 88, "default", icon=True) != ""
        assert datatable.tip("", 10, "") == "" and datatable.tip(None, 10, "") == ""
    finally:
        datatable._window = saved
        datatable._measured.clear()


def test_the_data_table_is_shipped():
    assert {"DataTable"} <= set(shipped_views())


# -- the view ---------------------------------------------------------------------------------------------------------------------


def rows_of(count, prefix="r"):
    return [{"id": f"{prefix}{i}", "name": f"File {i}", "size": str(i * 10), "kind": "text"} for i in range(count)]


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.cols = Signal([dict(c) for c in COLUMNS])
        self.rows = Signal(rows_of(5))
        self.picked = Signal([])
        self.sort_col = Signal("")
        self.sort_dir = Signal("NONE")
        self.busy = Signal(False)
        self.log = []

    def sorted(self, event):
        self.log.append(("sort", dict(event)))

    def selection(self, event):
        self.log.append(("selection", dict(event)))

    def opened(self, event):
        self.log.append(("activate", {"key": event["key"], "index": event["index"]}))

    def resized(self, event):
        self.log.append(("resize", dict(event)))


def opened(tmp_path, props="", mode="MULTIPLE", width=600, height=300, count=5, density=None, virtual=False, vm_setup=None):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 100%, Height: 100% }}
  Children {{
    Button {{ Name: before, Label: Before }}
    DataTable {{
      Name: t
      Label: Files
      Columns: <| cols |>
      Rows: <| rows |>
      Selection_Mode: {mode}
      Selected: <| picked |>
      Sort_Column: <| sort_col |>
      Sort_Direction: <| sort_dir |>
      Virtual: {"true" if virtual else "false"}
      Loading: <| busy |>
      On_Sort: "sorted(event)"
      On_Selection_Change: "selection(event)"
      On_Activate: "opened(event)"
      On_Column_Resize: "resized(event)"
{props}      Style {{ Height: {height} }}
    }}
    Button {{ Name: after, Label: After }}
  }}
}}
""")
    options = {"density": density} if density else {}
    app = App(root=tmp_path, width=width, height=height + 120, **options)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    vm.rows.set(rows_of(count))
    if vm_setup is not None:
        vm_setup(vm)
    app.show("main")
    settle(view)
    return view, vm


def settle(view, n=8):
    for _ in range(n):
        view.window.advance(16)


#: A y inside the header row: the button above the table is 40 dp tall, and the header is 40 dp (default density) or less.
HEADER_Y = 50


def table(view):
    return next(i for i in view.handle.composition.walk() if i.id == "root.t")


def where(view):
    inst = table(view)
    return inst.state["cur_row"].get(), inst.state["cur_col"].get()


def widths(view):
    return table(view).state["widths"].get()


def node(view, path):
    return view.node(f"root.t.{path}")


def header_cell(view, index):
    return node(view, f"hscroll.sheet.header.hcell[{index}]")


def row_node(view, key):
    return node(view, f"hscroll.sheet.body_box.body.row[{key}]")


def cell_node(view, key, index):
    return node(view, f"hscroll.sheet.body_box.body.row[{key}].cell[{index}]")


def built_rows(view):
    prefix = "root.t.hscroll.sheet.body_box.body.row["
    return sorted(i for i in view._built.nodes if i.startswith(prefix) and i.endswith("]") and "." not in i[len(prefix):])


def key(view, name, **mods):
    view.window.simulate("key_down", key=name, **mods)
    view.window.simulate("key_up", key=name, **mods)
    settle(view, 4)


def click(view, node_obj, **mods):
    view.window.simulate("click", node=node_obj, **mods)
    settle(view, 4)


def focus(view):
    view.node("root.t").focus()
    settle(view, 2)


@pytest.mark.parametrize("given, level", [("", "default"), ("default", "default"), ("compact", "compact"), ("dense", "dense"), ("nonsense", "default")])
def test_a_density_name_is_a_level_and_no_density_is_the_default(given, level):
    assert datatable.level(given) == level


@pytest.mark.parametrize("level, row, pad, check, minimum", [("default", 40, 12, 48, 64), ("compact", 32, 8, 40, 56), ("dense", 24, 4, 32, 48)])
def test_header_and_rows_are_one_height_with_the_padding_and_columns_of_the_density_AC_TBL_1(tmp_path, level, row, pad, check, minimum):
    view, _ = opened(tmp_path, props=f"      Density: {level}\n", density=None)
    header = node(view, "hscroll.sheet.header")
    assert header.get("layout_height") == row and header_cell(view, 1).get("layout_height") == row
    first = row_node(view, "r0")
    assert first.get("layout_height") == row and cell_node(view, "r0", 1).get("layout_height") == row
    assert row_node(view, "r1").get("layout_y") - first.get("layout_y") == row
    assert header_cell(view, 0).get("layout_width") == check and cell_node(view, "r0", 0).get("layout_width") == check
    text = node(view, "hscroll.sheet.body_box.body.row[r0].cell[1].text")
    assert text.get("layout_x") - cell_node(view, "r0", 1).get("layout_x") == pad  # the start padding
    title = node(view, "hscroll.sheet.header.hcell[1].title")
    assert title.get("layout_x") - header_cell(view, 1).get("layout_x") == pad
    numbers, end = cell_node(view, "r0", 2), node(view, "hscroll.sheet.body_box.body.row[r0].cell[2].text")
    assert end.get("layout_x") + end.get("layout_width") == numbers.get("layout_x") + numbers.get("layout_width") - pad  # the end padding, and the text aligned to the end
    divider = node(view, "hscroll.sheet.body_box.body.row[r0].divider")
    assert (divider.get("layout_height"), divider.get("layout_y") + divider.get("layout_height")) == (1, first.get("layout_y") + row)
    assert divider.get("fill") == view.theme.role("outline_variant")
    assert node(view, "hscroll.sheet.header.hline").get("layout_height") == 1
    assert tokens.density_token(level, "row_height") == row and tokens.density_token(level, "table_check_column") == check and tokens.density_token(level, "table_min_column") == minimum


def test_a_column_is_never_narrower_than_its_minimum_when_resized_AC_TBL_1(tmp_path):
    view, _ = opened(tmp_path, props="      Density: compact\n")
    handle = node(view, "hscroll.sheet.header.hcell[1].handle")
    x = handle.get("layout_x") + 2
    view.window.simulate("pointer_down", x=x, y=HEADER_Y)
    view.window.simulate("pointer_move", x=x - 500, y=HEADER_Y)
    view.window.simulate("pointer_up", x=x - 500, y=HEADER_Y)
    settle(view)
    assert widths(view) == {"name": 56.0} and header_cell(view, 1).get("layout_width") == 56  # 56 dp at compact


# -- accessibility -------------------------------------------------------------------------------------------------------------------


def test_the_grid_has_a_name_a_header_row_of_columnheaders_and_rows_of_gridcells_AC_TBL_2(tmp_path):
    view, _ = opened(tmp_path, count=4)
    grid_node = view.node("root.t")
    assert (grid_node.get("role"), grid_node.get("label"), grid_node.get("set_size")) == ("grid", "Files", 4)
    header = node(view, "hscroll.sheet.header")
    assert header.get("role") == "row"
    heads = [header_cell(view, i) for i in range(4)]
    assert all(h.get("role") == "columnheader" for h in heads) and [h.get("label") for h in heads] == ["Select", "Name", "Size", "Kind"]
    ids = built_rows(view)
    assert len(ids) == 4
    for place, key_ in enumerate(["r0", "r1", "r2", "r3"], 1):
        row = row_node(view, key_)
        assert (row.get("role"), row.get("pos_in_set"), row.get("set_size"), row.get("label")) == ("row", place, 4, f"File {place - 1}")
        cells = [cell_node(view, key_, i) for i in range(4)]
        assert all(c.get("role") == "gridcell" for c in cells)
        assert [c.get("label") for c in cells[1:]] == [f"File {place - 1}", str((place - 1) * 10), "text"]
    assert [i for i, n in view._built.nodes.items() if i.startswith("root.t.") and n.get("role") in ("grid",)] == []  # one grid


def test_the_table_is_named_by_label_and_the_names_of_the_cells_are_their_text_AC_TBL_2(tmp_path):
    view, _ = opened(tmp_path, mode="NONE")
    assert view.node("root.t").get("label") == "Files"
    assert [header_cell(view, i).get("label") for i in range(3)] == ["Name", "Size", "Kind"]  # no checkbox column
    assert row_node(view, "r0").get("selected") is None  # nothing can be chosen: the row says nothing of it


def test_only_the_sorted_header_says_so_and_the_others_say_nothing_AC_TBL_4(tmp_path):
    view, vm = opened(tmp_path, vm_setup=lambda vm: (vm.sort_col.set("size"), vm.sort_dir.set("DESCENDING")))
    assert [header_cell(view, i).get("description") for i in range(4)] == [None, None, "sorted descending", None]
    vm.sort_col.set("name")
    vm.sort_dir.set("ASCENDING")
    settle(view)
    assert [header_cell(view, i).get("description") for i in range(4)] == [None, "sorted ascending", None, None]
    vm.sort_dir.set("NONE")
    settle(view)
    assert [header_cell(view, i).get("description") for i in range(4)] == [None] * 4


def test_chosen_rows_say_selected_and_each_checkbox_is_named_for_its_row_AC_TBL_9(tmp_path):
    view, vm = opened(tmp_path, vm_setup=lambda vm: vm.picked.set(["r1", "r3"]))
    assert [row_node(view, f"r{i}").get("selected") for i in range(5)] == [False, True, False, True, False]
    assert [node(view, f"hscroll.sheet.body_box.body.row[r{i}].cell[0].check").get("label") for i in range(3)] == ["Select File 0", "Select File 1", "Select File 2"]
    assert [node(view, f"hscroll.sheet.body_box.body.row[r{i}].cell[0].check").get("role") for i in range(2)] == ["checkbox", "checkbox"]
    assert [node(view, f"hscroll.sheet.body_box.body.row[r{i}].cell[0].check").get("checked") for i in range(4)] == [False, True, False, True]
    assert node(view, "hscroll.sheet.header.hcell[0].check_all").get("label") == "Select all rows"
    assert node(view, "hscroll.sheet.header.hcell[0].check_all").get("checked") == "mixed"  # some, not all: mixed


def test_the_cell_with_the_focus_is_the_grids_active_descendant_AC_TBL_6(tmp_path):
    view, _ = opened(tmp_path)
    focus(view)
    assert view.node("root.t").get("active_descendant") == header_cell(view, 0)
    key(view, "arrow_down")
    key(view, "arrow_right")
    assert view.node("root.t").get("active_descendant") == cell_node(view, "r0", 1)
    key(view, "arrow_up")
    assert view.node("root.t").get("active_descendant") == header_cell(view, 1)


# -- sorting ------------------------------------------------------------------------------------------------------------------------


def test_a_press_on_a_sortable_header_cycles_none_ascending_descending_none_AC_TBL_3(tmp_path):
    view, vm = opened(tmp_path)
    states = []
    for _ in range(4):
        click(view, header_cell(view, 1))
        states.append((vm.sort_col.get(), vm.sort_dir.get()))
    assert states == [("name", "ASCENDING"), ("name", "DESCENDING"), ("", "NONE"), ("name", "ASCENDING")]
    assert [e for kind, e in vm.log if kind == "sort"] == [{"column": "name", "direction": "ASCENDING"}, {"column": "name", "direction": "DESCENDING"}, {"column": "", "direction": "NONE"},
                                                          {"column": "name", "direction": "ASCENDING"}]


def test_a_second_column_starts_ascending_and_clears_the_first_and_a_plain_header_does_nothing_AC_TBL_3(tmp_path):
    view, vm = opened(tmp_path)
    click(view, header_cell(view, 1))
    click(view, header_cell(view, 2))
    assert (vm.sort_col.get(), vm.sort_dir.get()) == ("size", "ASCENDING")
    assert [e["column"] for kind, e in vm.log if kind == "sort"] == ["name", "size"]  # one call for the change of column
    count = len(vm.log)
    click(view, header_cell(view, 3))  # Kind is not sortable
    assert len(vm.log) == count and (vm.sort_col.get(), vm.sort_dir.get()) == ("size", "ASCENDING")
    assert [header_cell(view, i).get("description") for i in range(4)] == [None, None, "sorted ascending", None]


def test_a_header_press_never_chooses_a_row_AC_TBL_7(tmp_path):
    view, vm = opened(tmp_path)
    click(view, header_cell(view, 1))
    click(view, header_cell(view, 3))
    assert vm.picked.get() == [] and not [e for kind, e in vm.log if kind == "selection"]


def test_enter_on_a_header_cell_sorts_it_AC_TBL_3(tmp_path):
    view, vm = opened(tmp_path)
    focus(view)
    key(view, "arrow_right")
    key(view, "enter")
    key(view, "enter")
    assert (vm.sort_col.get(), vm.sort_dir.get()) == ("name", "DESCENDING") and where(view) == (-1, 1)
    assert [e["direction"] for kind, e in vm.log if kind == "sort"] == ["ASCENDING", "DESCENDING"]


def indicator(view, name, col=1):
    node_obj = node(view, f"hscroll.sheet.header.hcell[{col}].{name}")
    return round(node_obj.get("opacity"), 3), node_obj.get("rotation_deg")


def test_the_indicator_shows_on_the_sorted_column_only_and_turns_over_for_descending_AC_TBL_3(tmp_path):
    view, vm = opened(tmp_path)
    assert indicator(view, "sort_trail")[0] == 0 and indicator(view, "sort_lead", 2)[0] == 0  # unsorted: none shown at rest
    vm.sort_col.set("name")
    vm.sort_dir.set("ASCENDING")
    settle(view, 30)
    assert indicator(view, "sort_trail") == (1, 0) and indicator(view, "sort_lead", 2)[0] == 0
    vm.sort_dir.set("DESCENDING")
    settle(view, 30)
    assert indicator(view, "sort_trail") == (1, 180)
    title, size_title = node(view, "hscroll.sheet.header.hcell[1].title"), node(view, "hscroll.sheet.header.hcell[2].title")
    assert title.get("fill") == view.theme.role("on_surface") and size_title.get("fill") == view.theme.role("on_surface_variant")


def test_a_numeric_column_puts_the_indicator_before_the_title_AC_TBL_12(tmp_path):
    view, _ = opened(tmp_path)
    lead, title = node(view, "hscroll.sheet.header.hcell[2].sort_lead"), node(view, "hscroll.sheet.header.hcell[2].title")
    assert lead.get("layout_x") < title.get("layout_x")
    cell = header_cell(view, 2)
    assert abs((title.get("layout_x") + title.get("layout_width")) - (cell.get("layout_x") + cell.get("layout_width") - 12)) <= 0.5  # end aligned with the cell
    left_title = node(view, "hscroll.sheet.header.hcell[1].title")
    assert left_title.get("layout_x") - header_cell(view, 1).get("layout_x") == 12 and node(view, "hscroll.sheet.header.hcell[1].sort_trail").get("layout_x") > left_title.get("layout_x")


def said(view):
    return view.node("root.t.announce.said"), view.node("root.t.announce.told")


def test_a_sort_the_user_made_is_announced_once_and_one_from_code_says_nothing_AC_TBL_5(tmp_path):
    view, vm = opened(tmp_path)
    sort_note, _ = said(view)
    assert (sort_note.get("text"), sort_note.get("live")) == ("", "polite")
    click(view, header_cell(view, 1))
    assert sort_note.get("text") == "Sorted by Name, ascending"
    click(view, header_cell(view, 1))
    assert sort_note.get("text") == "Sorted by Name, descending"
    click(view, header_cell(view, 1))
    assert sort_note.get("text") == "Not sorted"
    click(view, header_cell(view, 2))
    assert sort_note.get("text") == "Sorted by Size, ascending"
    vm.sort_col.set("name")  # from code
    vm.sort_dir.set("DESCENDING")
    settle(view)
    assert sort_note.get("text") == "Sorted by Size, ascending"  # unchanged: nothing was said for it


# -- keyboard -----------------------------------------------------------------------------------------------------------------------


def test_the_table_is_one_tab_stop_that_enters_on_the_first_header_cell_and_leaves_again_AC_TBL_6(tmp_path):
    view, _ = opened(tmp_path)
    inside = [i for i, n in view._built.nodes.items() if i.startswith("root.t") and n.get("focusable")]
    assert inside == ["root.t"]  # the grid and nothing in it
    view.node("root.before").focus()
    settle(view, 2)
    key(view, "tab")
    assert view.node("root.t").get("focused") is True and where(view) == (-1, 0)
    key(view, "tab")
    assert view.node("root.t").get("focused") is False and view.node("root.after").get("focused") is True


def test_tab_comes_back_on_the_cell_that_had_the_focus_AC_TBL_6(tmp_path):
    view, _ = opened(tmp_path)
    focus(view)
    key(view, "arrow_down")
    key(view, "arrow_right")
    key(view, "tab")
    view.node("root.before").focus()
    settle(view, 2)
    key(view, "tab")
    assert view.node("root.t").get("focused") is True and where(view) == (0, 1)


def test_the_arrows_move_one_cell_and_do_not_wrap_in_the_grid_AC_TBL_6(tmp_path):
    view, _ = opened(tmp_path, count=3)
    focus(view)
    seen = [where(view)]
    for name in ("arrow_left", "arrow_up", "arrow_right", "arrow_right", "arrow_right", "arrow_right", "arrow_down", "arrow_down", "arrow_down", "arrow_down", "arrow_left", "arrow_up"):
        key(view, name)
        seen.append(where(view))
    assert seen == [(-1, 0), (-1, 0), (-1, 0), (-1, 1), (-1, 2), (-1, 3), (-1, 3), (0, 3), (1, 3), (2, 3), (2, 3), (2, 2), (1, 2)]


def test_home_end_and_the_ctrl_keys_go_to_the_ends_of_the_row_and_the_grid_AC_TBL_6(tmp_path):
    view, _ = opened(tmp_path, count=4)
    focus(view)
    key(view, "arrow_down")
    key(view, "arrow_down")
    key(view, "arrow_right")
    key(view, "home")
    assert where(view) == (1, 0)
    key(view, "end")
    assert where(view) == (1, 3)
    key(view, "home", ctrl=True)
    assert where(view) == (-1, 0)
    key(view, "end", ctrl=True)
    assert where(view) == (3, 3)


def test_the_cell_in_view_is_scrolled_to_by_the_least_distance_AC_TBL_6(tmp_path):
    view, _ = opened(tmp_path, count=30, height=200)  # a 160 dp body: 4 rows
    inst = table(view)
    focus(view)
    for _ in range(6):
        key(view, "arrow_down")
    assert where(view) == (5, 0) and inst.state["scroll_y"].get() == 6 * 40 - 160  # the row's bottom at the viewport's bottom
    key(view, "arrow_up")
    assert inst.state["scroll_y"].get() == 80  # row 4 is still inside it
    for _ in range(4):
        key(view, "arrow_up")
    assert where(view) == (0, 0) and inst.state["scroll_y"].get() == 0
    body = view._built.outer["root.t.hscroll.sheet.body_box.body"]
    assert body.get("scroll_offset") == 0


def test_page_keys_move_by_the_viewport_less_10_percent_in_rows_AC_TBL_6(tmp_path):
    view, _ = opened(tmp_path, count=60, height=340)  # a 300 dp body: floor(270 / 40) = 6 rows
    focus(view)
    key(view, "arrow_down")
    key(view, "page_down")
    assert where(view) == (6, 0)
    key(view, "page_down")
    assert where(view) == (12, 0)
    key(view, "page_up")
    assert where(view) == (6, 0)
    key(view, "page_up")
    key(view, "page_up")
    assert where(view) == (0, 0)


def test_the_cell_follows_a_wide_table_sideways_AC_TBL_6(tmp_path):
    view, _ = opened(tmp_path, width=300)  # the columns are 508 dp wide
    inst = table(view)
    focus(view)
    for _ in range(3):
        key(view, "arrow_right")
    assert where(view) == (-1, 3) and inst.state["scroll_x"].get() == 508 - 300
    key(view, "home")
    assert inst.state["scroll_x"].get() == 0


def test_a_key_in_a_table_with_no_rows_stays_on_the_header_AC_TBL_6(tmp_path):
    view, _ = opened(tmp_path, count=0)
    focus(view)
    for name in ("arrow_down", "page_down", "end", "arrow_down"):
        key(view, name)
    assert where(view) == (-1, 3)


# -- selection -------------------------------------------------------------------------------------------------------------------


def test_click_shift_click_ctrl_click_and_shift_click_choose_b_bcd_bcde_cde_AC_TBL_7(tmp_path):
    view, vm = opened(tmp_path)
    steps = []
    for key_, mods in (("r1", {}), ("r3", {"shift": True}), ("r4", {"ctrl": True}), ("r2", {"shift": True})):
        click(view, row_node(view, key_), **mods)
        steps.append(vm.picked.get())
    assert steps == [["r1"], ["r1", "r2", "r3"], ["r1", "r2", "r3", "r4"], ["r2", "r3", "r4"]]
    assert [row_node(view, f"r{i}").get("selected") for i in range(5)] == [False, False, True, True, True]
    assert [e["detail"] for kind, e in vm.log if kind == "selection"] == ["select", "range", "toggle", "range"]
    assert {e["reason"] for kind, e in vm.log if kind == "selection"} == {"pointer"}


def test_space_toggles_the_row_ctrl_a_chooses_all_and_escape_changes_nothing_AC_TBL_7(tmp_path):
    view, vm = opened(tmp_path)
    focus(view)
    key(view, "arrow_down")
    key(view, "arrow_down")
    key(view, "space")
    assert vm.picked.get() == ["r1"]
    key(view, "space")
    assert vm.picked.get() == []
    key(view, "space", ctrl=True)
    assert vm.picked.get() == ["r1"]
    key(view, "a", ctrl=True)
    assert vm.picked.get() == keys_of(5)
    key(view, "escape")
    assert vm.picked.get() == keys_of(5)
    assert {e["reason"] for kind, e in vm.log if kind == "selection"} == {"keyboard"}


def test_shift_arrow_extends_the_choice_with_the_focus_and_a_plain_arrow_leaves_it_AC_TBL_7(tmp_path):
    view, vm = opened(tmp_path, count=8)
    click(view, row_node(view, "r2"))
    focus(view)
    key(view, "arrow_down", shift=True)
    key(view, "arrow_down", shift=True)
    assert vm.picked.get() == ["r2", "r3", "r4"] and where(view)[0] == 4
    key(view, "arrow_up", shift=True)
    assert vm.picked.get() == ["r2", "r3"]
    key(view, "arrow_down")
    key(view, "arrow_down")
    assert vm.picked.get() == ["r2", "r3"] and where(view)[0] == 5  # focus and selection are separate
    key(view, "end", shift=True)
    assert vm.picked.get() == keys_of(8)[2:] and where(view)[0] == 7


def test_single_chooses_one_row_by_a_click_or_space_and_none_chooses_none_AC_TBL_7(tmp_path):
    view, vm = opened(tmp_path, mode="SINGLE")
    assert [header_cell(view, i).get("label") for i in range(3)] == ["Name", "Size", "Kind"]  # no checkbox column
    click(view, row_node(view, "r1"))
    click(view, row_node(view, "r3"), ctrl=True)
    assert vm.picked.get() == ["r3"]
    focus(view)
    key(view, "arrow_up")  # from row 3 (the click put the cell there)
    key(view, "space")
    assert vm.picked.get() == ["r2"]
    none_dir = tmp_path / "none"
    none_dir.mkdir()
    view2, vm2 = opened(none_dir, mode="NONE")
    click(view2, row_node(view2, "r1"))
    focus(view2)
    key(view2, "space")
    key(view2, "a", ctrl=True)
    assert vm2.picked.get() == [] and where(view2)[0] == 1  # a click moves the cell and chooses nothing


def test_a_press_in_the_checkbox_column_toggles_one_row_AC_TBL_7(tmp_path):
    view, vm = opened(tmp_path)
    click(view, cell_node(view, "r1", 0))
    click(view, cell_node(view, "r3", 0))
    assert vm.picked.get() == ["r1", "r3"]
    click(view, cell_node(view, "r1", 0))
    assert vm.picked.get() == ["r3"] and where(view) == (1, 0)
    click(view, row_node(view, "r4"), shift=True)  # the anchor is the last row toggled
    assert vm.picked.get() == ["r1", "r2", "r3", "r4"]  # the range from the row toggled last (r1) to r4


def test_the_header_checkbox_chooses_all_is_mixed_while_some_and_clears_from_all_AC_TBL_8(tmp_path):
    view, vm = opened(tmp_path)
    check = node(view, "hscroll.sheet.header.hcell[0].check_all")
    assert check.get("checked") is False
    click(view, row_node(view, "r1"))
    settle(view)
    assert check.get("checked") == "mixed"
    click(view, header_cell(view, 0))
    assert vm.picked.get() == keys_of(5) and check.get("checked") is True
    click(view, header_cell(view, 0))
    assert vm.picked.get() == [] and check.get("checked") is False
    focus(view)
    key(view, "space")  # Space on the checkbox header cell
    assert vm.picked.get() == keys_of(5)
    key(view, "enter")
    assert vm.picked.get() == []
    assert [e["detail"] for kind, e in vm.log if kind == "selection"] == ["select", "all", "clear", "all", "clear"]


def test_a_chosen_row_stays_chosen_when_the_rows_are_replaced_in_a_new_order_AC_TBL_7(tmp_path):
    view, vm = opened(tmp_path)
    click(view, row_node(view, "r1"))
    vm.rows.set(list(reversed(rows_of(5))))
    settle(view)
    view.node("root.before").focus()
    settle(view, 2)
    assert vm.picked.get() == ["r1"] and row_node(view, "r1").get("selected") is True and row_node(view, "r1").get("pos_in_set") == 4
    assert row_node(view, "r1").get("fill") == view.theme.role("surface_container_highest")  # the table has not the focus


def test_the_choice_is_announced_once_as_a_count_after_300_ms_AC_TBL_9(tmp_path):
    view, vm = opened(tmp_path, count=8)
    _, told = said(view)
    for key_ in ("r0", "r1", "r2", "r3"):
        click(view, row_node(view, key_), ctrl=True)
    assert told.get("text") == "" and told.get("live") == "polite"  # nothing yet
    settle(view, 25)  # 400 ms
    assert told.get("text") == "4 selected"
    vm.picked.set(["r1"])  # from code
    settle(view, 30)
    assert told.get("text") == "4 selected"
    click(view, row_node(view, "r5"), ctrl=True)
    assert told.get("text") == ""  # said again: cleared, then the new count after the rest
    settle(view, 25)
    assert told.get("text") == "2 selected"


def test_a_double_press_and_enter_activate_the_row_AC_TBL_7(tmp_path):
    view, vm = opened(tmp_path)
    from tess_ui import tel

    tel._last_press[0], tel._last_press[1] = None, 0.0
    click(view, row_node(view, "r2"))
    assert [e for kind, e in vm.log if kind == "activate"] == []
    click(view, row_node(view, "r2"))
    assert [e for kind, e in vm.log if kind == "activate"] == [{"key": "r2", "index": 2}]
    focus(view)
    key(view, "enter")
    assert [e for kind, e in vm.log if kind == "activate"][-1] == {"key": "r2", "index": 2} and len([1 for kind, _ in vm.log if kind == "activate"]) == 2


def test_the_selection_state_colors_are_roles_and_the_start_bar_follows_the_density_AC_TBL_17(tmp_path):
    for level, bar in (("default", 3), ("compact", 3), ("dense", 2)):
        sub = tmp_path / level
        sub.mkdir()
        view, _ = opened(sub, props=f"      Density: {level}\n", vm_setup=lambda vm: vm.picked.set(["r1"]))
        theme = view.theme
        selected, plain = row_node(view, "r1"), row_node(view, "r0")
        assert selected.get("fill") == theme.role("surface_container_highest") and plain.get("fill") == theme.role("surface")  # the table has not the focus
        focus(view)
        assert selected.get("fill") == theme.role("secondary_container") and plain.get("fill") == theme.role("surface")
        assert node(view, "hscroll.sheet.body_box.body.row[r1].cell[1].text").get("fill") == theme.role("on_secondary_container")
        assert node(view, "hscroll.sheet.body_box.body.row[r0].cell[1].text").get("fill") == theme.role("on_surface")
        start = node(view, "hscroll.sheet.body_box.body.row[r1].bar")
        assert (start.get("layout_width"), start.get("layout_x"), start.get("fill")) == (bar, selected.get("layout_x"), theme.role("primary"))
        assert node(view, "hscroll.sheet.header").get("fill") == theme.role("surface_container")
        assert node(view, "hscroll.sheet.header.hcell[3].title").get("fill") == theme.role("on_surface_variant")


# -- resizing ----------------------------------------------------------------------------------------------------------------------


def drag(view, index, dx, press_at=2):
    handle = node(view, f"hscroll.sheet.header.hcell[{index}].handle")
    x = handle.get("layout_x") + press_at
    view.window.simulate("pointer_down", x=x, y=HEADER_Y)
    view.window.simulate("pointer_move", x=x + dx / 2, y=HEADER_Y)
    view.window.simulate("pointer_move", x=x + dx, y=HEADER_Y)
    settle(view)
    mid = widths(view)
    view.window.simulate("pointer_up", x=x + dx, y=HEADER_Y)
    settle(view)
    return mid


def test_dragging_a_header_edge_widens_the_column_clamps_at_the_minimum_and_never_sorts_AC_TBL_10(tmp_path):
    view, vm = opened(tmp_path)
    before = header_cell(view, 1).get("layout_width")
    mid = drag(view, 1, 40)
    assert mid == {"name": before + 40} and header_cell(view, 1).get("layout_width") == before + 40  # it follows the pointer while it is down
    assert [e for kind, e in vm.log if kind == "resize"] == [{"column": "name", "width": before + 40}]  # once, on release
    assert cell_node(view, "r0", 1).get("layout_width") == before + 40 and cell_node(view, "r0", 2).get("layout_x") == cell_node(view, "r0", 1).get("layout_x") + before + 40
    drag(view, 1, -500)
    assert widths(view) == {"name": 64.0} and header_cell(view, 1).get("layout_width") == 64
    assert len([1 for kind, _ in vm.log if kind == "resize"]) == 2
    assert not [1 for kind, _ in vm.log if kind == "sort"] and vm.sort_col.get() == ""  # a press that starts on the region never sorts


def test_a_press_on_a_plain_column_edge_or_beside_the_region_does_not_resize_AC_TBL_10(tmp_path):
    view, vm = opened(tmp_path)
    handle = node(view, "hscroll.sheet.header.hcell[1].handle")
    assert node(view, "hscroll.sheet.header.hcell[3]").get("layout_width") == 600 - 348  # the last column takes what is left
    assert [n for n in view._built.nodes if n.startswith("root.t.hscroll.sheet.header.hcell[3].handle")] == []  # Kind is not resizable: no region
    view.window.simulate("pointer_down", x=handle.get("layout_x") - 10, y=HEADER_Y)
    view.window.simulate("pointer_move", x=handle.get("layout_x") + 30, y=HEADER_Y)
    view.window.simulate("pointer_up", x=handle.get("layout_x") + 30, y=HEADER_Y)
    settle(view)
    assert widths(view) == {} and not [1 for kind, _ in vm.log if kind == "resize"]


def test_ctrl_right_and_ctrl_left_on_a_header_cell_change_the_width_by_8_dp_down_to_the_minimum_AC_TBL_10(tmp_path):
    view, vm = opened(tmp_path)
    focus(view)
    key(view, "arrow_right")  # Name
    key(view, "arrow_right", ctrl=True)
    key(view, "arrow_right", ctrl=True)
    assert widths(view) == {"name": 216.0} and header_cell(view, 1).get("layout_width") == 216
    for _ in range(25):
        key(view, "arrow_left", ctrl=True)
    assert widths(view) == {"name": 64.0}
    assert [e["width"] for kind, e in vm.log if kind == "resize"][:3] == [208.0, 216.0, 208.0]
    key(view, "arrow_down")
    key(view, "arrow_right", ctrl=True)
    assert widths(view) == {"name": 64.0}  # only on the header row


def test_the_region_is_4_dp_wide_at_the_end_edge_of_the_header_with_a_2_dp_line_AC_TBL_11(tmp_path):
    view, _ = opened(tmp_path)
    theme = view.theme
    for index in (1, 2):
        cell, handle = header_cell(view, index), node(view, f"hscroll.sheet.header.hcell[{index}].handle")
        line = node(view, f"hscroll.sheet.header.hcell[{index}].handle.handle_line")
        assert (handle.get("layout_width"), handle.get("layout_height")) == (4, 40) and handle.get("cursor") == "col_resize"
        assert handle.get("layout_x") + handle.get("layout_width") == cell.get("layout_x") + cell.get("layout_width") and handle.get("layout_y") == cell.get("layout_y")
        assert line.get("layout_width") == 2 and line.get("layout_height") == 40
        assert handle.get("layout_x") <= line.get("layout_x") and line.get("layout_x") + 2 <= handle.get("layout_x") + 4
    first, second = node(view, "hscroll.sheet.header.hcell[1].handle"), node(view, "hscroll.sheet.header.hcell[2].handle")
    assert first.get("layout_x") + 4 <= header_cell(view, 2).get("layout_x") <= second.get("layout_x")  # no region overlaps its neighbor's
    resting = node(view, "hscroll.sheet.header.hcell[1].handle.handle_line").get("fill")
    outline = theme.role("outline")
    assert resting[:3] == outline[:3] and abs(resting[3] / 255 - 0.4) < 0.01 and outline[3] == 255  # `outline` at 40 percent at rest


def test_the_line_is_full_strength_while_the_pointer_is_over_the_region_and_while_dragging_AC_TBL_11(tmp_path):
    view, _ = opened(tmp_path)
    handle = node(view, "hscroll.sheet.header.hcell[1].handle")
    line = node(view, "hscroll.sheet.header.hcell[1].handle.handle_line")
    other = node(view, "hscroll.sheet.header.hcell[2].handle.handle_line")
    view.window.simulate("pointer_move", x=handle.get("layout_x") + 2, y=HEADER_Y)
    settle(view, 20)
    assert line.get("fill") == view.theme.role("outline") and other.get("fill")[3] < 255
    view.window.simulate("pointer_move", x=300, y=200)
    settle(view, 20)
    assert line.get("fill")[3] < 255


# -- layout ------------------------------------------------------------------------------------------------------------------------


def test_the_header_stays_at_the_top_while_the_body_scrolls_AC_TBL_14(tmp_path):
    view, _ = opened(tmp_path, count=40, height=300)
    body = view._built.outer["root.t.hscroll.sheet.body_box.body"]
    top = header_cell(view, 1).get("layout_y")
    first_y = row_node(view, "r0").get("layout_y")
    view.window.simulate("wheel", node=body, delta_x=0.0, delta_y=300.0)
    settle(view, 20)
    assert body.get("scroll_offset") > 0
    assert header_cell(view, 1).get("layout_y") == top and node(view, "hscroll.sheet.header").get("layout_y") == top
    assert row_node(view, "r0").get("layout_y") == first_y - body.get("scroll_offset")  # the rows moved under the header
    assert body.get("layout_y") == top + 40 and body.get("layout_height") == 300 - 40


def test_header_and_body_cells_keep_the_same_x_when_scrolled_sideways_AC_TBL_14(tmp_path):
    view, _ = opened(tmp_path, width=300)
    hscroll = view._built.outer["root.t.hscroll"]
    xs = [(header_cell(view, i).get("layout_x"), cell_node(view, "r0", i).get("layout_x")) for i in range(4)]
    assert all(a == b for a, b in xs) and xs[3][0] == 348
    view.window.simulate("wheel", node=hscroll, delta_x=200.0, delta_y=0.0)
    settle(view, 20)
    assert hscroll.get("scroll_offset") > 0
    assert all(header_cell(view, i).get("layout_x") == cell_node(view, "r0", i).get("layout_x") for i in range(4))  # one sheet moves them both
    assert header_cell(view, 3).get("layout_width") == cell_node(view, "r0", 3).get("layout_width")


def test_a_last_column_that_gives_no_width_takes_the_room_that_is_left_AC_TBL_1(tmp_path):
    view, _ = opened(tmp_path, width=800)
    assert header_cell(view, 3).get("layout_width") == 800 - 348 and cell_node(view, "r0", 3).get("layout_width") == 800 - 348
    assert node(view, "hscroll.sheet").get("layout_width") == 800 and node(view, "hscroll.sheet.header").get("layout_width") == 800


def test_the_table_is_as_wide_as_its_parent_and_scrolls_only_when_the_columns_are_wider_AC_TBL_14(tmp_path):
    wide, _ = opened(tmp_path, width=800)
    hscroll = wide._built.outer["root.t.hscroll"]
    assert hscroll.get("layout_width") == 800 and node(wide, "hscroll.sheet").get("layout_width") == 800
    narrow_dir = tmp_path / "narrow"
    narrow_dir.mkdir()
    narrow, _ = opened(narrow_dir, width=300)
    assert narrow._built.outer["root.t.hscroll"].get("layout_width") == 300 and node(narrow, "hscroll.sheet").get("layout_width") == 508


def test_a_text_wider_than_its_cell_ends_in_an_ellipsis_inside_the_cell_and_moves_no_column_AC_TBL_12(tmp_path):
    def rows(vm):
        vm.rows.set([{"id": "a", "name": "A very long file name that cannot fit in two hundred dp of column", "size": "1", "kind": "text"}, {"id": "b", "name": "Short", "size": "2", "kind": "text"}])

    view, _ = opened(tmp_path, vm_setup=rows)
    text = node(view, "hscroll.sheet.body_box.body.row[a].cell[1].text")
    cell = cell_node(view, "a", 1)
    assert (text.get("overflow"), text.get("max_lines"), text.get("wrap")) == ("ellipsis", 1, "none")
    assert text.get("layout_x") + text.get("layout_width") <= cell.get("layout_x") + cell.get("layout_width") - 12 + 0.5
    assert [cell_node(view, "a", i).get("layout_x") for i in range(4)] == [cell_node(view, "b", i).get("layout_x") for i in range(4)]  # the neighbors stay
    assert cell_node(view, "a", 1).get("layout_width") == 200 and cell_node(view, "a", 2).get("layout_x") == 248
    assert text.get("layout_height") <= 40  # one line, never wrapped
    size = node(view, "hscroll.sheet.body_box.body.row[b].cell[2].text")
    assert size.get("text_align") == "end" and node(view, "hscroll.sheet.body_box.body.row[b].cell[1].text").get("text_align") == "start"


def tip_texts(view):
    return [t.get("text") for layer in view._tips.values() for t in layer[0].children()]


def hover(view, target):
    view.window.simulate("pointer_move", x=target.get("layout_x") + target.get("layout_width") / 2, y=target.get("layout_y") + target.get("layout_height") / 2)


def rest(view, ms=700):
    for _ in range(ms // 16):
        view.window.advance(16)


def test_a_cut_cell_has_a_tooltip_with_its_whole_text_and_a_cell_that_fits_none_AC_TBL_13(tmp_path):
    long_name = "A very long file name that cannot fit in two hundred dp of column"

    def rows(vm):
        vm.rows.set([{"id": "a", "name": long_name, "size": "1", "kind": "text"}, {"id": "b", "name": "Short", "size": "2", "kind": "text"}])

    view, _ = opened(tmp_path, vm_setup=rows)
    away = view.node("root.before")  # the tooltip is drawn below its cell, over the next row: leave by way of a node outside the table
    hover(view, cell_node(view, "a", 1))
    assert tip_texts(view) == []  # not at once with the pointer
    rest(view)
    assert tip_texts(view) == [long_name]
    hover(view, away)
    rest(view)
    assert tip_texts(view) == []  # dismissed by the pointer leaving
    hover(view, cell_node(view, "b", 1))  # it fits: none
    rest(view)
    assert tip_texts(view) == []
    hover(view, away)
    hover(view, cell_node(view, "a", 3))  # another cell of the same row: none
    rest(view)
    assert tip_texts(view) == []
    hover(view, away)
    hover(view, node(view, "hscroll.sheet.header.hcell[1].sort_trail"))
    rest(view)
    assert tip_texts(view) == []  # the sort indicator and the header row carry none


def test_a_header_title_that_does_not_fit_has_a_tooltip_AC_TBL_13(tmp_path):
    def columns(vm):
        vm.cols.set([{"key": "name", "title": "A header title that is far too long for its column", "width": 120, "sortable": True}, {"key": "size", "title": "Size"}])

    view, _ = opened(tmp_path, vm_setup=columns)
    hover(view, header_cell(view, 1))
    rest(view)
    assert tip_texts(view) == ["A header title that is far too long for its column"]
    hover(view, header_cell(view, 2))
    rest(view)
    assert tip_texts(view) == []


# -- virtual rows ----------------------------------------------------------------------------------------------------------------


def test_a_virtual_table_builds_the_rows_in_view_and_ten_past_each_edge_AC_TBL_15(tmp_path):
    view, vm = opened(tmp_path, virtual=True, count=100000, height=432, props="      Density: compact\n")  # a 400 dp body (32 dp header) at 32 dp a row: 12.5 rows
    ids = built_rows(view)
    assert 13 <= len(ids) <= 13 + 20  # the viewport rows and at most 10 more past each edge
    assert view._built.nodes["root.t.hscroll.sheet.body_box.body"].get("layout_height") == 100000 * 32.0
    row = row_node(view, "r0")
    assert row.get("pos_in_set") == 1 and row.get("set_size") == 100000 and view.node("root.t").get("set_size") == 100000


def test_end_then_ctrl_end_reach_the_last_row_and_page_keys_keep_the_cell_inside_the_viewport_AC_TBL_15(tmp_path):
    view, _ = opened(tmp_path, virtual=True, count=100000, height=432, props="      Density: compact\n")
    inst = table(view)
    focus(view)
    key(view, "arrow_down")
    key(view, "end")
    assert where(view) == (0, 3)
    key(view, "end", ctrl=True)
    assert where(view) == (99999, 3)
    top = inst.state["scroll_y"].get()
    assert top == 100000 * 32 - 400 and "root.t.hscroll.sheet.body_box.body.row[r99999]" in view._built.nodes  # the last row is built and in view
    assert len(built_rows(view)) <= 13 + 20
    for name in ("page_up", "page_down", "page_up", "page_up"):
        key(view, name)
        row, offset = where(view)[0], inst.state["scroll_y"].get()
        assert offset <= row * 32 and (row + 1) * 32 <= offset + 400  # the whole cell is inside the viewport
        assert len(built_rows(view)) <= 13 + 20
    key(view, "home", ctrl=True)
    assert where(view) == (-1, 0)


def test_scrolling_to_a_far_row_shows_it_and_builds_few_AC_TBL_15(tmp_path):
    view, _ = opened(tmp_path, virtual=True, count=100000, height=432, props="      Density: compact\n")
    inst = table(view)
    inst.state["scroll_y"].set(50000 * 32.0)
    settle(view)
    assert "root.t.hscroll.sheet.body_box.body.row[r50000]" in view._built.nodes and len(built_rows(view)) <= 13 + 20
    assert row_node(view, "r50000").get("layout_y") == node(view, "hscroll.sheet.body_box").get("layout_y")  # at the top of the body


def test_select_all_in_a_virtual_table_counts_every_row_and_builds_no_more_AC_TBL_8(tmp_path):
    view, vm = opened(tmp_path, virtual=True, count=100000, height=432, props="      Density: compact\n")
    built = len(built_rows(view))
    click(view, header_cell(view, 0))
    assert len(vm.picked.get()) == 100000 and vm.picked.get()[0] == "r0" and vm.picked.get()[-1] == "r99999"
    assert len(built_rows(view)) <= built + 20 and len(built_rows(view)) <= 13 + 20
    assert node(view, "hscroll.sheet.header.hcell[0].check_all").get("checked") is True
    assert [e["count"] for kind, e in vm.log if kind == "selection"] == [100000]
    click(view, header_cell(view, 0))
    assert vm.picked.get() == [] and node(view, "hscroll.sheet.header.hcell[0].check_all").get("checked") is False
    focus(view)
    key(view, "arrow_down")
    key(view, "a", ctrl=True)
    assert len(vm.picked.get()) == 100000


# -- empty and loading states -------------------------------------------------------------------------------------------------


def test_with_no_rows_the_header_stays_and_the_empty_text_is_centered_in_the_body_AC_TBL_16(tmp_path):
    view, vm = opened(tmp_path, count=0, props="      Empty_Text: Nothing here\n")
    assert header_cell(view, 1).get("layout_height") == 40 and built_rows(view) == []
    grid_node = view.node("root.t")
    assert (grid_node.get("role"), grid_node.get("label")) == ("grid", "Files")
    text = node(view, "hscroll.sheet.body_box.empty.empty_text")
    body = node(view, "hscroll.sheet.body_box")
    assert text.get("text") == "Nothing here" and text.get("live") == "polite"
    assert abs((text.get("layout_x") + text.get("layout_width") / 2) - (body.get("layout_x") + body.get("layout_width") / 2)) <= 1
    assert abs((text.get("layout_y") + text.get("layout_height") / 2) - (body.get("layout_y") + body.get("layout_height") / 2)) <= 1
    assert text.get("fill") == view.theme.role("on_surface_variant")
    vm.rows.set(rows_of(2))
    settle(view)
    assert [n for n in view._built.nodes if "body_box.empty" in n] == [] and len(built_rows(view)) == 2


def test_the_empty_text_says_no_items_unless_the_host_names_a_query_AC_TBL_16(tmp_path):
    view, vm = opened(tmp_path, count=0)
    assert node(view, "hscroll.sheet.body_box.empty.empty_text").get("text") == "No items"


def test_loading_sets_busy_at_once_and_draws_the_bar_only_after_200_ms_AC_TBL_16(tmp_path):
    view, vm = opened(tmp_path)
    assert view.node("root.t").get("busy") is False
    vm.busy.set(True)
    view.window.advance(16)
    assert view.node("root.t").get("busy") is True  # at 0 ms
    assert [n for n in view._built.nodes if n.endswith("progress")] == []
    settle(view, 8)  # 128 ms
    assert [n for n in view._built.nodes if n.endswith("progress")] == []
    settle(view, 10)  # 290 ms
    assert [n for n in view._built.nodes if n.endswith("progress")] != []
    vm.busy.set(False)
    settle(view)
    assert view.node("root.t").get("busy") is False and [n for n in view._built.nodes if n.endswith("progress")] == []


def test_a_load_that_ends_before_200_ms_never_shows_the_bar_AC_TBL_16(tmp_path):
    view, vm = opened(tmp_path)
    vm.busy.set(True)
    settle(view, 4)
    vm.busy.set(False)
    settle(view, 30)
    assert [n for n in view._built.nodes if n.endswith("progress")] == []


# -- the rest ------------------------------------------------------------------------------------------------------------------------


def test_the_cell_with_the_focus_has_an_inset_ring_and_a_layer_only_while_the_table_has_the_focus_AC_TBL_17(tmp_path):
    view, _ = opened(tmp_path)
    assert [n for n in view._built.nodes if n.endswith(".ring") or n.endswith(".hring")] == []
    focus(view)
    key(view, "arrow_down")
    key(view, "arrow_right")
    rings = [n for n in view._built.nodes if n.endswith(".ring") or n.endswith(".hring")]
    assert rings == ["root.t.hscroll.sheet.body_box.body.row[r0].cell[1].ring"]
    ring, cell = view.node(rings[0]), cell_node(view, "r0", 1)
    assert (ring.get("layout_x"), ring.get("layout_y"), ring.get("layout_width"), ring.get("layout_height")) == (cell.get("layout_x"), cell.get("layout_y"), cell.get("layout_width"), cell.get("layout_height"))
    assert ring.get("stroke_width") == 2 and ring.get("stroke_color") == view.theme.role("secondary")
    view.node("root.before").focus()
    settle(view, 2)
    assert [n for n in view._built.nodes if n.endswith(".ring")] == []


def test_a_disabled_table_is_dimmed_and_takes_no_focus_AC_TBL_17(tmp_path):
    view, _ = opened(tmp_path, props="      Disabled: true\n")
    assert view.node("root.t").get("disabled") is True
    view.node("root.before").focus()
    settle(view, 2)
    key(view, "tab")
    assert view.node("root.t").get("focused") is not True


def test_plain_rows_with_icons_and_a_key_field_of_their_own(tmp_path):
    def rows(vm):
        vm.rows.set([{"path": "/a", "name": "Alpha", "size": "1", "kind": "folder", "icons": {"name": "check"}}, {"path": "/b", "name": "Beta", "size": "2", "kind": "text"}])

    view, vm = opened(tmp_path, props="      Row_Key: path\n", vm_setup=rows)
    icon = node(view, "hscroll.sheet.body_box.body.row[/a].cell[1].cell_icon")
    text = node(view, "hscroll.sheet.body_box.body.row[/a].cell[1].text")
    assert icon.get("layout_width") == 24 and text.get("layout_x") - (icon.get("layout_x") + icon.get("layout_width")) == 8
    assert [n for n in view._built.nodes if n.endswith("row[/b].cell[1].cell_icon")] == []
    click(view, row_node(view, "/b"))
    assert vm.picked.get() == ["/b"]


def test_the_table_changes_neither_the_rows_nor_the_columns_it_was_given(tmp_path):
    view, vm = opened(tmp_path)
    before_rows, before_columns = [dict(r) for r in vm.rows.get()], [dict(c) for c in vm.cols.get()]
    click(view, header_cell(view, 1))
    click(view, row_node(view, "r1"))
    drag(view, 1, 20)
    assert vm.rows.get() == before_rows and vm.cols.get() == before_columns  # sorting is the host's work, and a resized width is the table's own state
    assert widths(view) == {"name": 220.0}


# -- state layers and contrast ---------------------------------------------------------------------------------------------------


def alpha(node_obj):
    return node_obj.get("fill")[3]


def test_a_sortable_header_cell_and_a_row_show_an_8_percent_layer_on_hover_and_a_plain_header_does_not_AC_TBL_17(tmp_path):
    view, _ = opened(tmp_path)
    layer = lambda index: node(view, f"hscroll.sheet.header.hcell[{index}].hlayer")  # noqa: E731
    assert [alpha(layer(i)) for i in range(4)] == [0, 0, 0, 0]
    hover(view, header_cell(view, 1))
    settle(view, 4)
    assert round(alpha(layer(1)) / 255, 2) == 0.08 and layer(1).get("fill")[:3] == view.theme.role("on_surface")[:3]
    hover(view, header_cell(view, 3))  # Kind is not sortable: no layer
    settle(view, 4)
    assert alpha(layer(1)) == 0 and alpha(layer(3)) == 0
    hover(view, header_cell(view, 0))  # the checkbox cell is pressable
    settle(view, 4)
    assert round(alpha(layer(0)) / 255, 2) == 0.08
    hover(view, row_node(view, "r2"))
    settle(view, 4)
    assert round(alpha(node(view, "hscroll.sheet.body_box.body.row[r2].rlayer")) / 255, 2) == 0.08
    assert alpha(node(view, "hscroll.sheet.body_box.body.row[r1].rlayer")) == 0


def test_a_row_of_a_table_that_chooses_nothing_has_no_hover_layer_AC_TBL_17(tmp_path):
    view, _ = opened(tmp_path, mode="NONE")
    hover(view, row_node(view, "r2"))
    settle(view, 4)
    assert alpha(node(view, "hscroll.sheet.body_box.body.row[r2].rlayer")) == 0


def luminance(color):
    channels = [(c / 255) / 12.92 if c / 255 <= 0.04045 else (((c / 255) + 0.055) / 1.055) ** 2.4 for c in color[:3]]
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def ratio(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("dark, contrast", [(False, 0.0), (True, 0.0), (False, 1.0), (True, 1.0)])
def test_the_text_and_the_marks_have_the_contrast_the_spec_asks_for_in_light_dark_and_high_contrast_AC_TBL_18(dark, contrast):
    scheme = tokens.color_scheme((103, 80, 164, 255), dark, contrast)
    for text, fill in (("on_surface_variant", "surface_container"), ("on_surface", "surface_container"), ("on_surface", "surface"), ("on_secondary_container", "secondary_container"),
                       ("on_surface", "surface_container_highest")):
        assert ratio(scheme[text], scheme[fill]) >= 4.5, (text, fill)
    for mark in ("on_surface_variant", "on_surface", "outline"):  # the sort indicator and the full-strength handle line, against the header fill
        assert ratio(scheme[mark], scheme["surface_container"]) >= 3.0, mark
