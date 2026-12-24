"""A large `Tree` builds only the rows in view (`treewindow`): what it costs, and that keys, type-ahead, choosing several and the drag still reach every row. Headless (`simulate` and the window's clock);
a real window, a touch screen and a screen reader are not tested here (UNVERIFIED)."""

import gc

from tess_ui import App, Signal, tel
from tess_ui.spec.compose import Instance
from tess_ui.typeahead import TypeAhead
from tests.helpers import timed_against_workload
from tests.test_tree_move import ROW, VM, drag, on_row, opened, press, row, settle

FOLDERS = 100
EACH = 99  # with the folders, 10000 rows


def big(folders=FOLDERS):
    return [{"value": f"d{d}", "label": f"Folder {d}", "children": [{"value": f"d{d}f{i}", "label": f"File {d}-{i}"} for i in range(EACH)]} for d in range(folders)]


def large(tmp_path, monkeypatch, folders=FOLDERS, more=()):
    return opened(tmp_path, monkeypatch, nodes=[*big(folders), *more], setup=lambda vm: vm.open.set([f"d{d}" for d in range(folders)]), scroller=440)


def built(view):
    return [i.split(".row[")[1][:-1] for i in view._built.nodes if i.endswith("]") and ".row[" in i]


def scroller(view):
    return view._built.outer["root.sv"]


def where(view):
    return [v for v in built(view) if row(view, v).get("focused")]


def test_ten_thousand_rows_build_and_move_within_a_workload_budget(tmp_path, monkeypatch):
    (view, vm), units = timed_against_workload(lambda: large(tmp_path, monkeypatch))
    assert units < 30, units  # when it built every row, this was over a hundred units
    assert 0 < len(built(view)) < 60
    on_row(view, "d0f1")
    _, units = timed_against_workload(lambda: press(view, "arrow_up", alt=True))
    assert units < 10, units  # it was some thirty units
    assert vm.moves == [("d0f1", "d0", 0, "before", "keyboard")] and where(view) == ["d0f1"]


def test_building_does_not_grow_with_the_rows_that_show(tmp_path, monkeypatch):
    """The rows made, not the time taken: it counts every row instance made while the view opens (also one that is dropped again), so a loaded runner cannot change it."""
    made = []
    init = Instance.__init__

    def counting(self, *args, **kwargs):
        init(self, *args, **kwargs)
        if ".row[" in self.id and self.id.endswith("]"):
            made.append(self.id)

    monkeypatch.setattr(Instance, "__init__", counting)

    def rows_made(folders):
        (tmp_path / str(folders)).mkdir()

        def open_all(vm):
            made.clear()  # from here: the closed folders shown before this are rows that show
            vm.open.set([f"d{d}" for d in range(folders)])

        view, _ = opened(tmp_path / str(folders), monkeypatch, nodes=big(folders), setup=open_all, scroller=440)
        assert any(i.endswith(".row[d0f0]") for i in made)  # the count sees rows as they are made
        return len(made)

    small, huge = rows_made(10), rows_made(80)
    assert 0 < small < 100 and huge == small, (small, huge)  # eight times the rows, the same rows made


def units_of(run):
    """The units of work `run()` takes, with no collection inside the sample."""
    gc.collect()
    gc.disable()
    try:
        return timed_against_workload(run)[1]
    finally:
        gc.enable()


def jump(view, key):
    """The units of work one key press takes, with the type-ahead started afresh (it reads the real clock)."""
    view._ahead = TypeAhead()
    return units_of(lambda: press(view, key))


def test_every_jump_across_ten_thousand_rows_stays_within_a_workload_budget(tmp_path, monkeypatch):
    """A jump builds only the rows where it lands. Going up built every row on the way (Home from the end: some forty seconds, hundreds of units)."""
    view, vm = large(tmp_path, monkeypatch, more=[{"value": "zz", "label": "Zebra"}])
    on_row(view, "d0")
    for key, lands in [("end", "zz"), ("home", "d0"), ("arrow_up", "zz"), ("arrow_down", "d0"), ("end", "zz"), ("page_up", None), ("home", "d0"),
                       ("page_down", None), ("z", "zz"), ("f", "d0")]:
        before = where(view)
        units = jump(view, key)
        assert units < 4, (key, units)
        assert where(view) == [lands] if lands else where(view) not in ([], before), (key, where(view))
        assert len(built(view)) < 60, (key, len(built(view)))
    press(view, "home")

    def close():
        vm.open.set([v for v in vm.open.get() if v != "d0"])
        settle(view)

    units = units_of(close)
    assert units < 4, units
    assert "d0f0" not in built(view) and "d1" in built(view) and len(built(view)) < 60


def test_a_jump_from_the_end_to_the_start_does_not_grow_with_the_rows(tmp_path, monkeypatch):
    def units(name, folders):
        (tmp_path / name).mkdir()
        view, _ = large(tmp_path / name, monkeypatch, folders=folders)
        on_row(view, "d0")
        samples = [jump(view, "end") + jump(view, "home") for _ in range(3)]
        assert where(view) == ["d0"]
        return min(samples)

    small, huge = units("small", 20), units("huge", 80)
    assert huge < 4 * small, (small, huge)  # four times the rows: when the rows between were built, it was some sixteen times the time


def test_the_rows_cache_keeps_the_lists_a_move_did_not_touch():
    """The records of a list of siblings are kept by the list itself, not by where its rows are: a replaced list is made again, the others are the same records even though their rows moved."""
    nodes = big(3)
    all_open = ["d0", "d1", "d2"]
    before = {r["value"]: r for r in tel._tree_rows(nodes, all_open)}
    files = list(nodes[0]["children"])
    after_nodes = [{**nodes[0], "children": files[1:]}, {**nodes[1], "children": [*nodes[1]["children"], files[0]]}, nodes[2]]
    after = {r["value"]: r for r in tel._tree_rows(after_nodes, all_open)}
    assert all(after[f"d2f{i}"] is before[f"d2f{i}"] for i in range(EACH))  # untouched: not made again
    assert after["d0f1"] is not before["d0f1"] and after["d0f1"]["pos_in_set"] == 1
    assert after["d0f0"]["parent"] == "d1" and after["d0f0"]["pos_in_set"] == EACH + 1
    after_nodes[2]["children"][0]["label"] = "Changed in place"
    assert next(r for r in tel._tree_rows(after_nodes, all_open) if r["value"] == "d2f0")["label"] == "Changed in place"


def test_scrolling_builds_the_rows_that_come_into_view(tmp_path, monkeypatch):
    view, _ = large(tmp_path, monkeypatch, folders=3)
    assert "d0f0" in built(view) and "d1f50" not in built(view)
    scroller(view).set(scroll_offset=151 * ROW)
    settle(view)
    assert "d1f50" in built(view) and "d0f0" not in built(view) and len(built(view)) < 60
    assert -ROW < row(view, "d1f50").get("layout_y") - scroller(view).get("layout_y") < 440


def test_the_keys_and_typing_reach_rows_that_are_not_built(tmp_path, monkeypatch):
    view, vm = large(tmp_path, monkeypatch, folders=3, more=[{"value": "zz", "label": "Zebra"}, {"value": "last", "label": "Last"}])
    on_row(view, "d0")
    press(view, "end")
    assert where(view) == ["last"] and len(built(view)) < 60
    press(view, "home")
    assert where(view) == ["d0"]
    press(view, "arrow_up")  # the focus group wraps
    assert where(view) == ["last"]
    press(view, "arrow_up")
    press(view, "arrow_up")
    assert where(view) == ["d2f98"]
    press(view, "arrow_left")
    assert where(view) == ["d2"]
    press(view, "arrow_right")
    assert where(view) == ["d2f0"]
    press(view, "home")
    press(view, "z")
    assert where(view) == ["zz"]  # type-ahead: the next row that starts with what was typed, though it is not built
    press(view, "arrow_up")
    press(view, "arrow_left")
    press(view, "arrow_right")
    for _ in range(30):
        press(view, "arrow_down")
    assert where(view) == ["d2f30"] and vm.events == []


def test_scrolling_away_keeps_the_focused_row(tmp_path, monkeypatch):
    view, _ = large(tmp_path, monkeypatch, folders=3)
    on_row(view, "d0f1")
    scroller(view).set(scroll_offset=200 * ROW)
    settle(view)
    assert where(view) == ["d0f1"]
    press(view, "arrow_down")
    assert where(view) == ["d0f2"]


class Several(VM):
    views = "main"

    def __init__(self):
        super().__init__()
        self.picked = Signal([])


def test_ranges_and_select_all_reach_rows_that_are_not_built(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text("""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
ScrollView {
  Name: main
  Style { Height: 440, Width: 100% }
  Children {
    Tree { Name: t, Nodes: <| tree |>, Expanded: <| open |>, Multiple: true, Selection: <| picked |> }
  }
}
""")
    app = App(root=tmp_path, width=400, height=480)
    app.bind(Several)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    vm.tree.set(big(3))
    vm.open.set(["d0", "d1", "d2"])
    app.show("main")
    settle(view)
    on_row(view, "d0f1")
    press(view, "space")
    press(view, "end", shift=True)
    picked = vm.picked.get()
    assert len(picked) == 300 - 2 and picked[0] == "d0f1" and picked[-1] == "d2f98", (len(picked), picked[:3])
    press(view, "home")
    press(view, "a", ctrl=True)
    assert len(vm.picked.get()) == 300


def test_a_row_can_be_dragged_in_a_windowed_tree(tmp_path, monkeypatch):
    view, vm = large(tmp_path, monkeypatch, folders=3)
    scroller(view).set(scroll_offset=148 * ROW)
    settle(view)
    drag(view, "d1f48", "d1f52", part=0.9)
    assert vm.moves == [("d1f48", "d1", 52, "after", "pointer")], vm.moves
