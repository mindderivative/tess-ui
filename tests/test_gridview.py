"""Grid View (UI-16, part 2): a wrapping grid of tiles, built only where it shows. The rules (`tess_ui.gridview`) are tested without a window; the view with the engine: the tiles in a row from the width,
the keys in two directions (swapped in right to left), selection, the accessibility tree and the tiles a big collection builds. Driven headless with `simulate`; the window's own clock (`advance`)."""

import re
import time

import pytest

from tess_ui import App, Signal, ViewModel, direction, gridview


# -- the rules, without a window ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("width, min_tile, gap, fixed, expected", [
    (400, 120, 8, 0, 3), (375, 120, 8, 0, 2), (376, 120, 8, 0, 3), (100, 120, 8, 0, 1), (0, 120, 8, 0, 1), (400, 120, 8, 5, 5), (1000, 100, 0, 0, 10),
])
def test_the_tiles_in_a_row_are_as_many_as_fit_or_the_columns_given(width, min_tile, gap, fixed, expected):
    assert gridview.columns_of(width, min_tile, gap, fixed) == expected


def test_the_tiles_share_the_width_less_the_gaps():
    assert gridview.tile_width(400, 3, 8) == 128 and gridview.tile_width(100, 1, 8) == 100 and gridview.tile_width(0, 3, 8, 120) == 120


def test_the_items_are_cut_into_rows_and_the_cut_is_remembered():
    items = [{"id": i} for i in range(7)]
    rows = gridview.rows_of(items, 3)
    assert [[i for i, _ in r] for r in rows] == [[0, 1, 2], [3, 4, 5], [6]] and gridview.rows_of(items, 3) is rows
    assert gridview.rows_of(items, 3) is not gridview.rows_of(items, 2) and gridview.rows_of([], 3) == [] and gridview.rows_of(None, 0) == []


@pytest.mark.parametrize("index, key, expected", [
    (4, "arrow_left", 3), (0, "arrow_left", 0), (4, "arrow_right", 5), (9, "arrow_right", 9), (4, "arrow_up", 1), (1, "arrow_up", 1), (4, "arrow_down", 7),
    (7, "arrow_down", 9),  # a row above a short last row: the last tile
    (9, "arrow_down", 9), (4, "home", 3), (4, "end", 5), (9, "end", 9), (7, "end", 8), (4, "page_down", 7), (9, "page_up", 6),
])
def test_the_arrows_move_in_two_directions_and_stop_at_the_ends(index, key, expected):
    assert gridview.move(index, key, 3, 10) == expected  # ten tiles in rows of three; a page is one row


def test_home_and_end_with_ctrl_go_to_the_ends_of_the_grid_and_a_page_is_the_rows_given():
    assert gridview.move(4, "home", 3, 10, ctrl=True) == 0 and gridview.move(4, "end", 3, 10, ctrl=True) == 9
    assert gridview.move(0, "page_down", 3, 30, page=2) == 6 and gridview.move(20, "page_up", 3, 30, page=2) == 14
    assert gridview.move(-1, "arrow_down", 3, 10) == 0 and gridview.move(-1, "arrow_up", 3, 10) == -1 and gridview.move(0, "arrow_down", 3, 0) == -1


# -- the view -----------------------------------------------------------------------------------------------------------------------


def items_of(count):
    return [{"id": f"i{i}", "label": f"Photo {i}", "icon": "image", "caption": f"{i} KB"} for i in range(count)]


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.items = Signal(items_of(10))
        self.picked = Signal([])
        self.log = []

    def selection(self, event):
        self.log.append(("selection", list(event["selection"])))

    def activated(self, event):
        self.log.append(("activate", event["key"]))


def opened(tmp_path, mode="NONE", height=300, width=400, count=10, props=""):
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
    GridView {{
      Name: g
      Label: Photos
      Items: <| items |>
      Selection_Mode: {mode}
      Selected: <| picked |>
      On_Selection_Change: "selection(event)"
      On_Activate: "activated(event)"
{props}      Style {{ Height: {height}, Width: {width} }}
    }}
  }}
}}
""")
    app = App(root=tmp_path, width=width + 40, height=height + 40)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    vm.items.set(items_of(count))
    app.show("main")
    settle(view)
    return view, vm


def settle(view, n=8):
    for _ in range(n):
        view.window.advance(16)


def inner(view):
    return next(i for i in view.handle.composition.walk() if i.id == "root.g")


def current(view):
    return inner(view).state["cur"].get()


def tile(view, key):
    return view.node(f"root.g.body.row[{key[0]}].tile[{key[1]}]")


def built_tiles(view):
    return sorted(i for i in view._built.nodes if re.match(r"^root\.g\.body\.row\[\d+\]\.tile\[[^.\]]+\]$", i))


def press(view, name, **mods):
    view.window.simulate("key_down", key=name, **mods)
    view.window.simulate("key_up", key=name, **mods)
    settle(view, 4)


def focus(view):
    view.node("root.g").focus()
    settle(view, 2)


def test_the_tiles_wrap_to_the_width_and_share_it(tmp_path):
    view, vm = opened(tmp_path)  # 400 dp: three tiles of 128 in a row
    first, second, fourth = tile(view, (0, "i0")), tile(view, (0, "i1")), tile(view, (1, "i3"))
    assert [first.get("layout_width"), second.get("layout_x") - first.get("layout_x")] == [128, 136]
    assert fourth.get("layout_x") == first.get("layout_x") and fourth.get("layout_y") - first.get("layout_y") == 128  # a tile is 120 tall and the gap 8
    assert len(built_tiles(view)) == 10 and view.node("root.g.body.row[0].tile[i0].label").get("text") == "Photo 0"


def test_a_narrower_grid_has_fewer_tiles_in_a_row(tmp_path):
    view, vm = opened(tmp_path, width=270)  # two tiles of 131
    assert tile(view, (0, "i1")).get("layout_x") > tile(view, (0, "i0")).get("layout_x") and tile(view, (1, "i2")).get("layout_x") == tile(view, (0, "i0")).get("layout_x")


def test_the_arrows_move_the_current_tile_in_two_directions(tmp_path):
    view, vm = opened(tmp_path)
    focus(view)
    press(view, "arrow_right")
    assert current(view) == 0
    press(view, "arrow_right")
    press(view, "arrow_down")
    assert current(view) == 4
    press(view, "arrow_down")
    assert current(view) == 7
    press(view, "arrow_down")
    assert current(view) == 9  # a row above a short last row
    press(view, "arrow_up")
    press(view, "home")
    assert current(view) == 6
    press(view, "end", ctrl=True)
    assert current(view) == 9
    press(view, "home", ctrl=True)
    assert current(view) == 0


def test_the_grid_names_the_current_tile_and_says_each_tiles_place(tmp_path):
    view, vm = opened(tmp_path, mode="SINGLE")
    focus(view)
    press(view, "arrow_down")
    press(view, "arrow_right")
    grid = view.node("root.g")
    assert (grid.get("role"), grid.get("label"), grid.get("set_size")) == ("grid", "Photos", 10)
    assert grid.get("active_descendant") is not None
    cell = tile(view, (0, "i1"))
    assert (cell.get("role"), cell.get("label"), cell.get("pos_in_set"), cell.get("set_size"), cell.get("selected")) == ("gridcell", "Photo 1", 2, 10, False)
    assert view.node("root.g.body.row[0]").get("role") == "row"


def test_selection_single_and_multiple(tmp_path):
    view, vm = opened(tmp_path, mode="MULTIPLE")
    view.window.simulate("click", node=tile(view, (0, "i1")))
    settle(view, 4)
    assert vm.picked.get() == ["i1"]
    view.window.simulate("click", node=tile(view, (1, "i4")), ctrl=True)
    settle(view, 4)
    assert vm.picked.get() == ["i1", "i4"]
    view.window.simulate("click", node=tile(view, (1, "i5")), shift=True)
    settle(view, 4)
    assert vm.picked.get() == ["i4", "i5"]  # a range from the anchor (the last tile pressed with Ctrl) replaces the choice, as in a table
    assert tile(view, (1, "i4")).get("selected") is True and tile(view, (0, "i2")).get("selected") is False
    focus(view)
    press(view, "a", ctrl=True)
    assert len(vm.picked.get()) == 10 and vm.log[-1] == ("selection", [f"i{i}" for i in range(10)])


def test_space_chooses_enter_activates_and_shift_extends(tmp_path):
    view, vm = opened(tmp_path, mode="MULTIPLE")
    focus(view)
    press(view, "arrow_right")
    press(view, "space")
    press(view, "arrow_down", shift=True)
    assert vm.picked.get() == ["i0", "i1", "i2", "i3"]
    press(view, "enter")
    assert vm.log[-1] == ("activate", "i3")


def test_single_mode_chooses_one_and_none_mode_none(tmp_path):
    view, vm = opened(tmp_path, mode="SINGLE")
    view.window.simulate("click", node=tile(view, (0, "i0")))
    view.window.simulate("click", node=tile(view, (0, "i2")))
    settle(view, 4)
    assert vm.picked.get() == ["i2"]
    other, vm2 = opened(tmp_path / "n", mode="NONE") if (tmp_path / "n").mkdir() is None else (None, None)
    other.window.simulate("click", node=tile(other, (0, "i0")))
    settle(other, 4)
    assert vm2.picked.get() == []


@pytest.mark.skipif(not direction.supported(), reason="the engine has no right-to-left support")
def test_right_to_left_swaps_left_and_right(tmp_path):
    view, vm = opened(tmp_path)
    view.window.root.set(direction="rtl")
    settle(view)
    focus(view)
    press(view, "arrow_left")  # forward in right to left
    assert current(view) == 0
    press(view, "arrow_left")
    assert current(view) == 1
    press(view, "arrow_right")
    assert current(view) == 0
    assert tile(view, (0, "i1")).get("layout_x") < tile(view, (0, "i0")).get("layout_x")  # the first tile is at the right


def test_ten_thousand_items_build_only_the_rows_in_view_and_a_page_key_scrolls(tmp_path):
    start = time.perf_counter()
    view, vm = opened(tmp_path, count=10000)
    elapsed = time.perf_counter() - start
    built = len(built_tiles(view))
    assert 0 < built < 60, built  # a few rows of three, not 10000 tiles
    focus(view)
    press(view, "end", ctrl=True)
    settle(view, 4)
    assert current(view) == 9999 and "root.g.body.row[3333].tile[i9999]" in view._built.nodes
    assert len(built_tiles(view)) < 60 and elapsed < 20
    print(f"10000 tiles: {built} built, {elapsed * 1000:.0f} ms to build the view")
