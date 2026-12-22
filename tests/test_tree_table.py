"""Tree Table (UI-16): a tree whose rows have columns, drawn by the Data Table. The rules (`tess_ui.treetable`, and the tree keys of `tess_ui.datatable`) are tested without a window; the view with the
engine: the indent and chevron of each level, Right and Left (swapped in right to left), a press on the chevron, lazy branches, selection, sort, the accessibility tree and the rows a big tree builds.
Driven headless with `simulate`; the window's own clock (`advance`)."""

import re
import time

import pytest

from tess_ui import App, Signal, ViewModel, datatable, direction, tokens, treetable

COLUMNS = [
    {"key": "name", "title": "Name", "width": 240, "sortable": True},
    {"key": "size", "title": "Size", "width": 100, "align": "END"},
]


def nodes():
    return [
        {"value": "docs", "name": "Docs", "size": "", "icon": "folder", "children": [
            {"value": "a", "name": "A.txt", "size": "1"},
            {"value": "sub", "name": "Sub", "size": "", "children": [{"value": "b", "name": "B.txt", "size": "2"}]},
        ]},
        {"value": "pics", "label": "Pictures", "size": "", "lazy": True},
        {"value": "z", "name": "Z.txt", "size": "9"},
    ]


# -- the rules, without a window ------------------------------------------------------------------------------------------------


def test_closed_branches_hide_their_children_and_each_row_knows_its_place():
    rows = treetable.rows_of(nodes(), [], "name")
    assert [r["value"] for r in rows] == ["docs", "pics", "z"]
    assert [(r["tree"]["level"], r["tree"]["branch"], r["tree"]["open"]) for r in rows] == [(0, True, False), (0, True, False), (0, False, False)]  # a lazy node is a branch
    assert [(r["tree"]["pos_in_set"], r["tree"]["set_size"]) for r in rows] == [(1, 3), (2, 3), (3, 3)]
    opened = treetable.rows_of(nodes(), ["docs", "sub"], "name")
    assert [r["value"] for r in opened] == ["docs", "a", "sub", "b", "pics", "z"]
    assert [r["tree"]["level"] for r in opened] == [0, 1, 1, 2, 0, 0]
    assert [r["tree"]["parent"] for r in opened] == [None, "docs", "docs", "sub", None, None]
    assert [(r["tree"]["pos_in_set"], r["tree"]["set_size"]) for r in opened[1:4]] == [(1, 2), (2, 2), (1, 1)]  # siblings, not rows
    assert "children" not in opened[0]


def test_the_tree_column_takes_the_label_and_the_icon_of_the_node():
    rows = treetable.rows_of(nodes(), [], "name")
    assert rows[0]["icons"] == {"name": "folder"} and rows[1]["name"] == "Pictures" and rows[0]["name"] == "Docs"
    assert "icons" not in rows[2]


def test_the_tree_column_is_the_one_given_else_the_first():
    assert treetable.column_of(COLUMNS, "") == "name" and treetable.column_of(COLUMNS, "size") == "size" and treetable.column_of([], "") == ""


def test_toggled_and_to_load():
    assert treetable.toggled(["a"], "b", True) == ["a", "b"] and treetable.toggled(["a", "b"], "a", False) == ["b"] and treetable.toggled(["a"], "a", True) == ["a"]
    assert treetable.to_load(nodes(), "pics", True) == ["pics"]
    assert treetable.to_load(nodes(), "pics", False) == [] and treetable.to_load(nodes(), "docs", True) == []  # a closed or an ordinary branch asks for nothing


def grid_of(expanded, row, col=0, mode="NONE"):
    rows = treetable.rows_of(nodes(), expanded, "name")
    cols = datatable.columns_of(COLUMNS, {}, mode, "default")
    tree_col = next(c["index"] for c in cols if c["key"] == "name")
    return datatable.Grid([r["value"] for r in rows], cols, mode, row=row, col=col, rows=rows, tree_col=tree_col)


def test_right_opens_a_closed_branch_then_goes_to_its_first_child():
    out = datatable.press(grid_of([], 0), "arrow_right")
    assert out.toggle == (0, True) and out.row == 0
    out = datatable.press(grid_of(["docs"], 0), "arrow_right")
    assert out.toggle is None and out.row == 1  # the first child
    out = datatable.press(grid_of(["docs"], 1), "arrow_right")
    assert out.toggle is None and (out.row, out.col) == (1, 1)  # a leaf: the next cell, as in any grid


def test_left_closes_an_open_branch_then_goes_to_the_parent():
    assert datatable.press(grid_of(["docs"], 0), "arrow_left").toggle == (0, False)
    out = datatable.press(grid_of(["docs"], 1), "arrow_left")
    assert out.toggle is None and out.row == 0  # a leaf below the top: its parent
    out = datatable.press(grid_of(["docs", "sub"], 3), "arrow_left")
    assert out.row == 2  # B.txt to Sub
    out = datatable.press(grid_of([], 2), "arrow_left")
    assert (out.row, out.col, out.toggle) == (2, 0, None)  # a root leaf at the first column: nowhere to go


def test_the_tree_keys_belong_to_the_tree_column_and_to_plain_arrows():
    other = grid_of([], 0, col=1)
    assert datatable.press(other, "arrow_right").toggle is None  # another column: a cell move
    assert datatable.press(grid_of([], 0), "arrow_right", ctrl=True).toggle is None
    plain = datatable.Grid(["a", "b"], datatable.columns_of(COLUMNS, {}, "NONE", "default"), "NONE", row=0, col=0)
    assert datatable.press(plain, "arrow_right").toggle is None  # a table that is not a tree never toggles


def test_the_lead_of_a_row_is_its_indent_and_the_chevron_box_and_a_press_on_the_chevron_is_found():
    rows = treetable.rows_of(nodes(), ["docs", "sub"], "name")
    cols = datatable.columns_of(COLUMNS, {}, "NONE", "default")
    assert [datatable.lead_width(r, "name", "name", "default") for r in rows] == [24, 44, 44, 64, 24, 24]
    assert datatable.lead_width(rows[0], "size", "name", "default") == 0 and datatable.lead_width(rows[0], "name", "", "default") == 0
    assert datatable.lead_width({"id": 1}, "name", "name", "default") == 0
    box = tokens.density_token("default", "chevron_box")
    left = 12 + 20 * 1  # the cell's padding and one level
    assert datatable.chevron_hit(left, rows[2], cols[0], "name", "default") and datatable.chevron_hit(left + box - 1, rows[2], cols[0], "name", "default")
    assert not datatable.chevron_hit(left - 1, rows[2], cols[0], "name", "default") and not datatable.chevron_hit(left + box, rows[2], cols[0], "name", "default")
    assert not datatable.chevron_hit(12, rows[3], cols[0], "name", "default")  # a leaf has no chevron
    assert not datatable.chevron_hit(None, rows[2], cols[0], "name", "default")
    assert (datatable.level_of(rows[3], "name"), datatable.open_of(rows[2], "name"), datatable.open_of(rows[3], "name"), datatable.open_of(rows[0], "")) == (3, True, None, None)
    assert (datatable.size_of(rows[2], "name", 6), datatable.pos_of(rows[2], "name", 2), datatable.size_of({"id": 1}, "name", 6), datatable.pos_of({"id": 1}, "name", 2)) == (2, 2, 6, 3)


# -- the view -----------------------------------------------------------------------------------------------------------------------


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.cols = Signal([dict(c) for c in COLUMNS])
        self.tree = Signal(nodes())
        self.open = Signal([])
        self.opening = Signal("")
        self.picked = Signal([])
        self.log = []

    def load(self):
        self.log.append(("load", self.opening.get()))

    def sorted(self, event):
        self.log.append(("sort", dict(event)))

    def selection(self, event):
        self.log.append(("selection", list(event["selection"])))

    def activated(self, event):
        self.log.append(("activate", event["key"]))


def opened(tmp_path, mode="NONE", height=300, setup=None, props=""):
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
    TreeTable {{
      Name: t
      Label: Files
      Columns: <| cols |>
      Nodes: <| tree |>
      Expanded: <| open |>
      Opened: <| opening |>
      Selection_Mode: {mode}
      Selected: <| picked |>
      On_Load: "load()"
      On_Sort: "sorted(event)"
      On_Selection_Change: "selection(event)"
      On_Activate: "activated(event)"
{props}      Style {{ Height: {height} }}
    }}
  }}
}}
""")
    app = App(root=tmp_path, width=600, height=height + 40)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    if setup is not None:
        setup(vm)
    app.show("main")
    settle(view)
    return view, vm


def settle(view, n=8):
    for _ in range(n):
        view.window.advance(16)


def inner(view):
    return next(i for i in view.handle.composition.walk() if i.id == "root.t.table")


def where(view):
    inst = inner(view)
    return inst.state["cur_row"].get(), inst.state["cur_col"].get()


def row_node(view, key):
    return view.node(f"root.t.table.hscroll.sheet.body_box.body.row[{key}]")


def built_rows(view):
    pattern = re.compile(r"^root\.t\.table\.hscroll\.sheet\.body_box\.body\.row\[[^.\]]+\]$")
    return sorted(i for i in view._built.nodes if pattern.match(i))


def keys(view):
    ordered = sorted(built_rows(view), key=lambda i: view.node(i).get("layout_y"))
    return [re.search(r"row\[([^\]]+)\]", i).group(1) for i in ordered]


def press(view, name, **mods):
    view.window.simulate("key_down", key=name, **mods)
    view.window.simulate("key_up", key=name, **mods)
    settle(view, 4)


def focus(view):
    view.node("root.t.table").focus()
    settle(view, 2)


def test_only_the_rows_that_show_are_built_and_the_first_column_is_indented_by_level(tmp_path):
    view, vm = opened(tmp_path, setup=lambda vm: vm.open.set(["docs", "sub"]))
    assert keys(view) == ["docs", "a", "sub", "b", "pics", "z"]
    lead = {k: view.node(f"root.t.table.hscroll.sheet.body_box.body.row[{k}].cell[0].tree_lead") for k in ("docs", "a", "b")}
    assert [lead[k].get("layout_width") for k in ("docs", "a", "b")] == [24, 44, 64]  # the indent of the level and the chevron's box
    text = {k: view.node(f"root.t.table.hscroll.sheet.body_box.body.row[{k}].cell[0].text").get("layout_x") for k in ("a", "b", "z")}
    assert text["b"] - text["a"] == 20 and text["a"] - text["z"] == 20  # a level is the tree indent of the density
    docs_chevron = view.node("root.t.table.hscroll.sheet.body_box.body.row[docs].cell[0].tree_lead.tree_chevron")
    settle(view, 30)  # the chevron turns over 200 ms
    assert docs_chevron.get("rotation_deg") == 90  # an open branch turns its chevron
    assert view.node("root.t.table.hscroll.sheet.body_box.body.row[docs].cell[0].cell_icon") is not None  # the node's icon


def test_right_and_left_open_close_and_move_between_parent_and_child(tmp_path):
    view, vm = opened(tmp_path)
    focus(view)
    press(view, "arrow_down")
    assert where(view) == (0, 0) and keys(view) == ["docs", "pics", "z"]
    press(view, "arrow_right")
    assert vm.open.get() == ["docs"] and keys(view) == ["docs", "a", "sub", "pics", "z"] and where(view) == (0, 0)
    press(view, "arrow_right")
    assert where(view) == (1, 0)  # an open branch: the first child
    press(view, "arrow_left")
    assert where(view) == (0, 0) and vm.open.get() == ["docs"]  # a leaf: the parent
    press(view, "arrow_left")
    assert vm.open.get() == [] and keys(view) == ["docs", "pics", "z"]


def test_a_press_on_the_chevron_opens_and_closes_and_chooses_nothing(tmp_path):
    view, vm = opened(tmp_path, mode="SINGLE")
    cell = view.node("root.t.table.hscroll.sheet.body_box.body.row[docs].cell[0]")
    x = cell.get("layout_x") + 12 + 4  # inside the chevron box of a top row
    row = row_node(view, "docs")
    view.window.simulate("click", node=row, x=x - row.get("layout_x"), y=4)
    settle(view, 4)
    assert vm.open.get() == ["docs"] and vm.picked.get() == []
    view.window.simulate("click", node=row_node(view, "docs"), x=100, y=4)  # a press on the text chooses the row and leaves the branch alone
    settle(view, 4)
    assert vm.open.get() == ["docs"] and vm.picked.get() == ["docs"]


def test_a_lazy_branch_asks_the_app_to_load_when_it_opens(tmp_path):
    view, vm = opened(tmp_path)
    focus(view)
    press(view, "arrow_down")
    press(view, "arrow_down")
    press(view, "arrow_right")
    assert vm.open.get() == ["pics"]
    assert [e for e in vm.log if e[0] == "load"] == [("load", "pics")]  # the branch that opened is in `Opened` when `On_Load` is called
    press(view, "arrow_left")
    press(view, "arrow_right")
    assert len([e for e in vm.log if e[0] == "load"]) == 2  # every opening of a branch that still has no children asks again


def test_a_loading_branch_shows_a_ring_and_is_busy_and_children_arrive(tmp_path):
    view, vm = opened(tmp_path, setup=lambda vm: vm.open.set(["pics"]))
    vm.tree.set([*nodes()[:1], {"value": "pics", "label": "Pictures", "size": "", "lazy": True, "loading": True}, nodes()[2]])
    settle(view)
    assert view.node("root.t.table.hscroll.sheet.body_box.body.row[pics].cell[0].tree_lead.tree_spinner") is not None and row_node(view, "pics").get("busy")
    vm.tree.set([*nodes()[:1], {"value": "pics", "label": "Pictures", "size": "", "children": [{"value": "p1", "name": "One.png", "size": "5"}]}, nodes()[2]])
    settle(view)
    assert keys(view) == ["docs", "pics", "p1", "z"] and not row_node(view, "pics").get("busy")


def test_selection_keeps_a_row_inside_a_branch_that_closes(tmp_path):
    view, vm = opened(tmp_path, mode="MULTIPLE", setup=lambda vm: (vm.open.set(["docs"]), vm.picked.set(["a"])))
    assert keys(view) == ["docs", "a", "sub", "pics", "z"]
    vm.open.set([])
    settle(view)
    assert keys(view) == ["docs", "pics", "z"] and vm.picked.get() == ["a"]  # not chosen any more by the user's closing: it stays in the list


def test_the_grid_says_each_rows_level_expansion_and_place_among_its_siblings(tmp_path):
    view, vm = opened(tmp_path, setup=lambda vm: vm.open.set(["docs"]))
    assert view.node("root.t.table").get("role") == "grid"  # the engine has no treegrid role yet
    docs, a, sub, pics, z = (row_node(view, k) for k in ("docs", "a", "sub", "pics", "z"))
    assert [n.get("role") for n in (docs, a, z)] == ["row", "row", "row"]
    assert [(n.get("level"), n.get("pos_in_set"), n.get("set_size")) for n in (docs, a, sub, pics, z)] == [(1, 1, 3), (2, 1, 2), (2, 2, 2), (1, 2, 3), (1, 3, 3)]
    assert [n.get("expanded") for n in (docs, a, sub, pics, z)] == [True, None, False, False, None]


def test_the_order_is_the_hosts_so_children_stay_with_their_parent_when_it_sorts_siblings(tmp_path):
    view, vm = opened(tmp_path, setup=lambda vm: vm.open.set(["docs"]))
    focus(view)
    view.window.simulate("click", node=view.node("root.t.table.hscroll.sheet.header.hcell[0]"))
    settle(view, 4)
    assert [e for e in vm.log if e[0] == "sort"] == [("sort", {"column": "name", "direction": "ASCENDING"})]
    reordered = nodes()
    reordered[0]["children"].reverse()
    vm.tree.set(reordered[::-1])
    settle(view)
    assert keys(view) == ["z", "pics", "docs", "sub", "a"]


@pytest.mark.skipif(not direction.supported(), reason="the engine has no right-to-left support")
def test_right_to_left_swaps_the_keys(tmp_path):
    view, vm = opened(tmp_path)
    view.window.root.set(direction="rtl")
    settle(view)
    focus(view)
    press(view, "arrow_down")
    press(view, "arrow_right")
    assert vm.open.get() == []  # Right is "back" now: nothing to close or go to
    press(view, "arrow_left")
    assert vm.open.get() == ["docs"]  # Left opens
    press(view, "arrow_left")
    assert where(view) == (1, 0)  # and goes to the first child
    press(view, "arrow_right")
    assert where(view) == (0, 0)  # Right goes back to the parent


def test_ten_thousand_nodes_build_only_the_rows_in_view(tmp_path):
    big = [{"value": f"d{i}", "name": f"Dir {i}", "size": "", "children": [{"value": f"d{i}f{j}", "name": f"File {j}", "size": str(j)} for j in range(99)]} for i in range(100)]  # 10000 nodes
    start = time.perf_counter()
    view, vm = opened(tmp_path, setup=lambda vm: (vm.tree.set(big), vm.open.set([f"d{i}" for i in range(100)])))
    elapsed = time.perf_counter() - start
    assert len(treetable.rows_of(big, [f"d{i}" for i in range(100)], "name")) == 10000
    built = len(built_rows(view))
    assert 0 < built < 60, built  # the rows in view and 10 past each edge, not 10000
    assert elapsed < 20  # a loose bound on the whole build; the measurement is in the PR
    print(f"10000 rows open: {built} built, {elapsed * 1000:.0f} ms to build the view")
