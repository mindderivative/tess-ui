"""Grid View, step 1 of the extras (UI-16): a tile of your own (`Slot: tile`), and tiles in groups under headings (`Group_By`). The rules (`rows_of` with a field, `Layout`) are tested without a window, against a
plain cut written here; the view with the engine, driven with `simulate` and the window's own clock; a `Slot` that gives the loop's names to what a caller put in it is tested on a small view of its own."""

import random
import re
import time

import pytest

from tess_ui import App, Signal, ViewModel, direction, gridview
from tess_ui.spec.nodes import LoadError

from test_gridview import built_tiles, current, focus, press, settle, tile

# -- the rules, without a window ------------------------------------------------------------------------------------------------


def groups_of_items():
    days = ["A"] * 4 + ["B"] + ["C"] * 5
    return [{"id": f"i{i}", "label": f"Photo {i}", "day": day} for i, day in enumerate(days)]


def plain_groups(items, count, field):
    """The rows the rules give, written the long way: a heading row, then the group's tiles `count` to a row."""
    rows, runs = [], []
    for place, item in enumerate(items):
        text = str(item.get(field) or "")
        if runs and runs[-1][0] == text:
            runs[-1][1].append((place, item))
        else:
            runs.append((text, [(place, item)]))
    for text, tiles in runs:
        if text:
            rows.append([(gridview.HEADER, text)])
        rows.extend(tiles[at:at + count] for at in range(0, len(tiles), count))
    return rows


def test_the_items_are_cut_into_rows_by_group_with_a_heading_row_before_each():
    items = groups_of_items()
    rows = gridview.rows_of(items, 3, "day")
    assert [[p for p, _ in r] for r in rows] == [[-1], [0, 1, 2], [3], [-1], [4], [-1], [5, 6, 7], [8, 9]]
    assert [r[0][1] for r in rows if r[0][0] == gridview.HEADER] == ["A", "B", "C"]
    assert gridview.rows_of(items, 3, "day") is rows and gridview.rows_of(items, 3, "day") is not gridview.rows_of(items, 2, "day")
    assert gridview.rows_of(items, 3) == [items_row for items_row in gridview.rows_of(items, 3)] and gridview.rows_of(items, 3)[0][0][0] == 0  # without a field: no heading rows


def test_an_item_with_no_text_in_the_field_has_no_heading_and_a_group_comes_back_as_a_new_one():
    items = [{"id": 0}, {"id": 1}, {"id": 2, "day": "A"}, {"id": 3, "day": "B"}, {"id": 4, "day": "A"}]
    rows = gridview.rows_of(items, 3, "day")
    assert [[p for p, _ in r] for r in rows] == [[0, 1], [-1], [2], [-1], [3], [-1], [4]]
    assert gridview.rows_of([], 3, "day") == [] and gridview.rows_of(None, 3, "day") == [] and gridview.rows_of("text", 3, "day") == []


@pytest.mark.parametrize("seed", range(8))
def test_the_remembered_groups_are_the_groups_the_plain_cut_gives(seed):
    rng = random.Random(seed)
    items = [{"id": i, "day": rng.choice("ab")} for i in range(rng.randint(0, 30))]
    for step in range(120):
        what = rng.choice(["width", "width", "replace", "field", "insert", "remove", "same"])
        if what == "replace" and items:
            items = list(items)
            items[rng.randrange(len(items))] = {"id": f"u{step}", "day": rng.choice("abc")}
        elif what == "field" and items:
            items[rng.randrange(len(items))]["day"] = rng.choice("abc")  # a field changed in place: the same dict, the same list
        elif what == "insert":
            items = [*items, {"id": f"i{step}", "day": rng.choice("ab")}]
        elif what == "remove" and items:
            items = items[:-1]
        count = rng.randint(1, 6)
        assert gridview.rows_of(items, count, "day") == plain_groups(items, count, "day"), (seed, step, what)
        assert gridview.Layout.of(items, count, "day").starts == [r[0][0] for r in plain_groups(items, count, "day") if r[0][0] != gridview.HEADER], (seed, step)


def test_a_field_changed_in_place_moves_the_tile_to_its_group_and_a_replaced_item_is_seen():
    items = groups_of_items()
    assert [r[0][1] for r in gridview.rows_of(items, 3, "day") if r[0][0] < 0] == ["A", "B", "C"]
    items[4]["day"] = "A"  # the one tile of B joins A: B is gone
    assert [r[0][1] for r in gridview.rows_of(items, 3, "day") if r[0][0] < 0] == ["A", "C"]
    items[0] = {"id": "new", "label": "New", "day": "Z"}
    rows = gridview.rows_of(items, 3, "day")
    assert rows == plain_groups(items, 3, "day") and rows[0] == [(-1, "Z")] and rows[3][0][1] is items[1]
    del items[0]["day"]
    assert gridview.rows_of(items, 3, "day") == plain_groups(items, 3, "day")


@pytest.mark.parametrize("index, key, expected", [
    (0, "arrow_down", 3), (2, "arrow_down", 3),  # the row below is the last of a group and short: its last tile
    (3, "arrow_down", 4), (4, "arrow_down", 5), (4, "arrow_up", 3), (5, "arrow_up", 4), (5, "arrow_down", 8), (7, "arrow_down", 9), (9, "arrow_down", 9), (1, "arrow_up", 1),
    (3, "arrow_right", 4), (4, "arrow_left", 3), (9, "arrow_right", 9), (0, "arrow_left", 0),  # left and right go through the groups, one tile at a time
    (6, "home", 5), (6, "end", 7), (9, "end", 9), (3, "home", 3), (4, "end", 4),  # the ends of the row of tiles, which a group ends
    (6, "page_up", 3), (0, "page_down", 4), (6, "page_down", 9),
])
def test_the_arrows_skip_the_headings_and_keep_the_column_across_groups(index, key, expected):
    layout = gridview.Layout.of(groups_of_items(), 3, "day")
    assert layout.move(index, key, page=2) == expected


def test_ctrl_home_and_end_go_to_the_ends_of_the_whole_grid_and_a_tile_knows_its_row_of_the_list():
    layout = gridview.Layout.of(groups_of_items(), 3, "day")
    assert layout.move(6, "home", ctrl=True) == 0 and layout.move(6, "end", ctrl=True) == 9
    assert [layout.row_of(i) for i in range(10)] == [1, 1, 1, 2, 4, 6, 6, 6, 7, 7] and layout.row_of(-1) == -1 and layout.row_of(10) == -1
    assert layout.move(-1, "arrow_down") == 0 and layout.move(-1, "arrow_up") == -1 and layout.move(-1, "end", ctrl=True) == 9
    plain = gridview.Layout.of(groups_of_items(), 3)
    assert not plain.grouped and plain.row_of(4) == 1 and plain.move(4, "arrow_down") == gridview.move(4, "arrow_down", 3, 10)


# -- the view -----------------------------------------------------------------------------------------------------------------------


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.items = Signal([])
        self.picked = Signal([])
        self.log = []

    def selection(self, event):
        self.log.append(("selection", list(event["selection"])))

    def activated(self, event):
        self.log.append(("activate", event["key"]))


def opened(tmp_path, items=None, mode="NONE", props="", children="", width=400, height=1200):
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
{children}    }}
  }}
}}
""")
    app = App(root=tmp_path, width=width + 40, height=height + 40)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    vm.items.set(groups_of_items() if items is None else items)
    app.show("main")
    settle(view)
    return view, vm


GROUPED = "      Group_By: day\n"


def test_each_group_has_a_heading_row_and_its_own_rows_of_tiles(tmp_path):
    view, vm = opened(tmp_path, props=GROUPED)
    nodes = view._built.nodes
    assert [r for r in (0, 3, 5) if f"root.g.body.row[{r}].heading[{'ABC'[(0, 3, 5).index(r)]}]" in nodes] == [0, 3, 5]
    assert built_tiles(view) == sorted(f"root.g.body.row[{r}].tile[i{i}]" for r, i in [(1, 0), (1, 1), (1, 2), (2, 3), (4, 4), (6, 5), (6, 6), (6, 7), (7, 8), (7, 9)])
    assert not [i for i in nodes if re.match(r"^root\.g\.body\.row\[(0|3|5)\]\.tile", i)]  # a heading row has no tile in it
    first, fourth, fifth = tile(view, (1, "i0")), tile(view, (2, "i3")), tile(view, (4, "i4"))
    assert fourth.get("layout_x") == first.get("layout_x") and fourth.get("layout_y") > first.get("layout_y")
    assert fifth.get("layout_y") > fourth.get("layout_y") + 128  # a heading row (as tall as a row of tiles) lies between the groups
    assert view.node("root.g.body.row[0].heading[A].heading_text").get("text") == "A"


def test_the_grid_says_heading_rows_are_rows_with_a_rowheader_and_the_tiles_keep_their_place_in_the_whole(tmp_path):
    view, vm = opened(tmp_path, mode="SINGLE", props=GROUPED)
    heading = view.node("root.g.body.row[3].heading[B]")
    assert (view.node("root.g.body.row[3]").get("role"), heading.get("role"), heading.get("label")) == ("row", "rowheader", "B")
    cell = tile(view, (4, "i4"))
    assert (cell.get("role"), cell.get("pos_in_set"), cell.get("set_size")) == ("gridcell", 5, 10)  # the headings are not counted
    assert view.node("root.g").get("set_size") == 10 and tile(view, (7, "i9")).get("pos_in_set") == 10
    focus(view)
    press(view, "arrow_down")
    press(view, "arrow_down")
    press(view, "arrow_down")
    assert view.node("root.g").get("active_descendant") is not None and current(view) == 4  # the tile in row 4 of the list, below a heading


def test_the_arrows_go_through_the_groups_and_never_stop_on_a_heading(tmp_path):
    view, vm = opened(tmp_path, props=GROUPED)
    focus(view)
    seen = []
    for key in ["arrow_right", "arrow_down", "arrow_down", "arrow_down", "arrow_down", "arrow_up", "arrow_right", "arrow_left", "home", "end", "arrow_left"]:
        press(view, key)
        seen.append(current(view))
    assert seen == [0, 3, 4, 5, 8, 5, 6, 5, 5, 7, 6]
    press(view, "end", ctrl=True)
    assert current(view) == 9
    press(view, "home", ctrl=True)
    assert current(view) == 0


def test_the_keys_scroll_the_row_of_the_list_a_tile_is_in(tmp_path):
    view, vm = opened(tmp_path, props=GROUPED, height=300)
    focus(view)
    press(view, "end", ctrl=True)
    inst = next(i for i in view.handle.composition.walk() if i.id == "root.g")
    assert current(view) == 9 and inst.state["scroll_y"].get() == 8 * 128 - 300  # row 7 of the list (8 rows of 128 dp, counting the headings) ends at the foot


def test_a_choice_spans_the_groups_in_the_order_of_the_items(tmp_path):
    view, vm = opened(tmp_path, mode="MULTIPLE", props=GROUPED)
    view.window.simulate("click", node=tile(view, (1, "i2")))
    view.window.simulate("click", node=tile(view, (6, "i5")), shift=True)
    settle(view, 4)
    assert vm.picked.get() == ["i2", "i3", "i4", "i5"]
    focus(view)
    press(view, "a", ctrl=True)
    assert len(vm.picked.get()) == 10
    assert vm.log[-1] == ("selection", [f"i{i}" for i in range(10)])


@pytest.mark.skipif(not direction.supported(), reason="the engine has no right-to-left support")
def test_right_to_left_swaps_left_and_right_in_groups_and_keeps_the_up_and_down_columns(tmp_path):
    view, vm = opened(tmp_path, props=GROUPED)
    view.window.root.set(direction="rtl")
    settle(view)
    focus(view)
    press(view, "arrow_left")
    press(view, "arrow_left")
    assert current(view) == 1
    press(view, "arrow_down")
    assert current(view) == 3 and tile(view, (1, "i1")).get("layout_x") < tile(view, (1, "i0")).get("layout_x")


def test_a_heading_follows_the_items_when_they_change(tmp_path):
    view, vm = opened(tmp_path, props=GROUPED)
    items = groups_of_items()
    items[4] = dict(items[4], day="A")  # the lone tile of B joins A: the heading row of B goes, the rows after it come up
    vm.items.set(items)
    settle(view)
    nodes = view._built.nodes
    assert "root.g.body.row[3].heading[B]" not in nodes and "root.g.body.row[3].heading[C]" in nodes
    assert tile(view, (2, "i3")) is not None and tile(view, (2, "i4")) is not None


def test_a_tile_of_your_own_replaces_what_is_inside_the_tile_and_reads_the_item_and_its_place(tmp_path):
    kids = "      Children { Text { Slot: tile, Text: <| item.label + ' #' + str(index) |>, Typography_Role: body_medium, Style { Foreground: on_surface } } }\n"
    view, vm = opened(tmp_path, mode="SINGLE", props=GROUPED, children=kids)
    assert view.node("root.g.body.row[4].tile[i4].tile[0]").get("text") == "Photo 4 #4"
    assert view.node("root.g.body.row[7].tile[i9].tile[0]").get("text") == "Photo 9 #9"
    assert not [i for i in view._built.nodes if i.endswith(".label") or i.endswith(".tile_icon")]  # the default label and icon are not built
    view.window.simulate("click", node=tile(view, (4, "i4")))  # the grid keeps the cell: the choice, the focus ring and the press
    settle(view, 4)
    assert vm.picked.get() == ["i4"] and tile(view, (4, "i4")).get("selected") is True
    changed = groups_of_items()
    changed[4] = dict(changed[4], label="Renamed")
    vm.items.set(changed)  # the same key: the tile is kept and its content follows the item
    settle(view)
    assert view.node("root.g.body.row[4].tile[i4].tile[0]").get("text") == "Renamed #4"


def test_a_heading_of_your_own_reads_the_heading_text(tmp_path):
    kids = "      Children { Text { Slot: header, Text: <| '== ' + heading |>, Typography_Role: title_small, Style { Foreground: on_surface } } }\n"
    view, vm = opened(tmp_path, props=GROUPED, children=kids)
    assert view.node("root.g.body.row[3].heading[B].header[0]").get("text") == "== B"
    assert view.node("root.g.body.row[3].heading[B]").get("label") == "B"  # a screen reader still hears the heading


def test_a_grid_without_group_by_or_a_template_builds_what_it_did(tmp_path):
    view, vm = opened(tmp_path)
    assert not [i for i in view._built.nodes if ".heading" in i] and view.node("root.g.body.row[0].tile[i0].label").get("text") == "Photo 0"
    assert view.node("root.g.body.row[3].tile[i9]").get("pos_in_set") == 10


def test_ten_thousand_tiles_in_groups_build_only_the_rows_in_view(tmp_path):
    items = [{"id": f"i{i}", "label": f"Photo {i}", "day": f"Day {i // 50}"} for i in range(10000)]
    start = time.perf_counter()
    view, vm = opened(tmp_path, items=items, props=GROUPED, height=300)
    elapsed = time.perf_counter() - start
    built = len(built_tiles(view))
    assert 0 < built < 60, built
    focus(view)
    press(view, "end", ctrl=True)
    assert current(view) == 9999 and len(built_tiles(view)) < 60 and elapsed < 20
    last = gridview.Layout.of(items, 3, "day").row_of(9999)
    assert f"root.g.body.row[{last}].tile[i9999]" in view._built.nodes
    print(f"10000 tiles in 200 groups: {built} built, {elapsed * 1000:.0f} ms to build the view")


# -- a Slot that gives the loop's names ----------------------------------------------------------------------------------------------


def strip_project(tmp_path, strip_body, caller_children, caller_params=""):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Strip_View.tdl").write_text(f"""---
TDL: 0.2
Name: Strip
Tesserae: "0.6"
---
Container {{
  Params {{ Items {{ Type: list, Default: [] }} }}
  Style {{ Flex_Direction: vertical }}
  Children {{
{strip_body}
  }}
}}
""")
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Width: 300, Height: 300 }}
  Children {{
    Strip {{
      Name: s
      Items: <| items |>
{caller_params}      Children {{
{caller_children}
      }}
    }}
  }}
}}
""")
    app = App(root=tmp_path, width=340, height=340)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    vm.items.set([{"id": 1, "label": "one"}, {"id": 2, "label": "two"}])
    app.show("main")
    settle(view)
    return view, vm


TEXT = "Typography_Role: body_medium, Style { Foreground: on_surface }"
LOOP = "    For index, item In <| enumerate(items) |> Key <| item.id |> {\n      Container {\n        Name: cell\n        Children {\n"


def test_a_slot_gives_the_names_of_the_loop_it_is_in_to_what_the_caller_put_there(tmp_path):
    body = LOOP + "          Slot { Name: row, Give: [index, item] }\n        }\n      }\n    }"
    view, vm = strip_project(tmp_path, body, f"        Text {{ Slot: row, Text: <| str(index) + item.label |>, {TEXT} }}")
    assert [view.node(f"root.s.cell[{k}].row[0]").get("text") for k in (1, 2)] == ["0one", "1two"]
    vm.items.set([{"id": 1, "label": "uno"}, {"id": 2, "label": "two"}])  # the same key: the node is kept and follows its item
    settle(view)
    assert view.node("root.s.cell[1].row[0]").get("text") == "0uno"


def test_what_the_slot_holds_shows_when_the_caller_gave_nothing(tmp_path):
    body = LOOP + f"          Slot {{ Name: row, Give: [item], Children {{ Text {{ Name: plain, Text: <| item.label |>, {TEXT} }} }} }}\n        }}\n      }}\n    }}"
    view, vm = strip_project(tmp_path, body, "")
    assert [view.node(f"root.s.cell[{k}].plain").get("text") for k in (1, 2)] == ["one", "two"]


def test_a_slot_that_gives_a_name_the_view_has_not_is_an_error(tmp_path):
    body = LOOP + "          Slot { Name: row, Give: [nothing] }\n        }\n      }\n    }"
    with pytest.raises(LoadError, match="gives 'nothing'"):
        strip_project(tmp_path, body, f"        Text {{ Slot: row, Text: x, {TEXT} }}")
