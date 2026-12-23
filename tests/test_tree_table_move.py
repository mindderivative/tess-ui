"""Tree Table, moving a row to another parent (UI-16): `Movable` and `On_Move`. The rules (`tess_ui.treemove`: the target under a pointer, the level picked by its x, the keys, cycles, what is refused, the event)
are tested without a window; the view with the engine, driven headless with `simulate` and the window's own clock: Alt with an arrow, a pointer drag, Escape, the cursor, the announcements, a refusal, opening on
hover, a virtual tree and right to left. A real pointer, touch and a screen reader are not tested here (UNVERIFIED)."""

import pytest

from tess_ui import App, Signal, ViewModel, direction, treedrag, treemove, treetable
from tess_ui.treemove import APPEND, NOOP, REFUSED, Place
from tests.helpers import timed_against_workload


def tree():
    """docs (a.txt, sub (b.txt)), pics (lazy), empty (accepts, no children), z.txt"""
    return [
        {"value": "docs", "name": "Docs", "children": [{"value": "a", "name": "A.txt"}, {"value": "sub", "name": "Sub", "children": [{"value": "b", "name": "B.txt"}]}]},
        {"value": "pics", "name": "Pics", "lazy": True},
        {"value": "empty", "name": "Empty", "accepts_children": True, "children": []},
        {"value": "z", "name": "Z.txt"},
    ]


OPEN = ["docs", "sub"]  # rows: 0 docs, 1 a, 2 sub, 3 b, 4 pics, 5 empty, 6 z


def records(nodes=None, expanded=OPEN):
    rows = treetable.rows_of(tree() if nodes is None else nodes, expanded, "name")
    return rows, {r["value"]: i for i, r in enumerate(rows)}


def at(source, y, pick=None, nodes=None, sorted_=False):
    rows, places = records(nodes)
    return treemove.pointer_target(rows, places, source, y, 40.0, pick, sorted_)


def where(found):
    assert isinstance(found, Place), found
    return found.parent, found.index, found.position


# -- the rules, without a window --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("y, expected", [
    (0 * 40 + 5, (None, 0, "before")),  # the top quarter of docs, which accepts
    (0 * 40 + 20, ("docs", APPEND, "into")),  # its middle
    (1 * 40 + 5, ("docs", 0, "before")),  # the top half of a leaf
    (4 * 40 + 35, (None, 2, "after")),  # the bottom quarter of pics: 2 once z is out
    (5 * 40 + 20, ("empty", APPEND, "into")),  # a leaf that accepts
])
def test_the_part_of_the_row_says_before_into_or_after(y, expected):
    assert where(at("z", y)) == expected


def test_the_bottom_of_an_open_branch_is_before_its_first_child():
    found = at("z", 0 * 40 + 35)
    assert where(found) == ("docs", 0, "into") and found.level == 1 and found.gap == 1


@pytest.mark.parametrize("pick, expected", [(None, ("sub", 1)), (2, ("sub", 1)), (1, ("docs", 2)), (0, (None, 1)), (-5, (None, 1)), (9, ("sub", 1))])
def test_the_gap_after_a_subtree_is_several_places_and_the_level_picks(pick, expected):
    found = at("z", 3 * 40 + 35, pick)  # the bottom of b, the last row of docs' subtree
    assert (found.parent, found.index) == expected


def test_the_level_is_never_above_the_row_below_the_gap():
    found = at("z", 2 * 40 + 5, pick=0)  # above sub, which is at level 1
    assert where(found) == ("docs", 1, "before") and found.level == 1


def test_below_the_last_row_is_the_end_of_the_level_picked():
    assert where(at("a", 999.0, pick=0)) == (None, 4, "after")


def test_a_place_that_would_not_move_the_row_is_nothing():
    for y in (1 * 40 + 5, 1 * 40 + 35, 2 * 40 + 1):  # a.txt: its own halves and the top of the next
        assert at("a", y) is NOOP, y
    assert at("sub", 0 * 40 + 20) is NOOP  # into docs puts sub at its end, where it is
    assert where(at("a", 0 * 40 + 20)) == ("docs", APPEND, "into")  # a.txt into docs moves it to the end


def test_the_index_is_the_one_once_the_row_is_taken_out():
    rows, places = records()
    assert where(treemove.gap_target(rows, places, "docs", 7)) == (None, 3, "after")
    assert where(treemove.gap_target(rows, places, "z", 4, pick=0, top=True)) == (None, 1, "before")


def test_a_row_never_goes_into_itself_or_under_itself():
    for y in (1 * 40 + 5, 2 * 40 + 20, 3 * 40 + 5, 3 * 40 + 35):
        assert at("docs", y, pick=2) is REFUSED, y
    assert at("sub", 3 * 40 + 35, pick=2) is REFUSED


def test_movable_accepts_children_and_disabled():
    nodes = tree()
    nodes[0]["disabled"] = True
    nodes[2]["accepts_children"] = False
    rows, places = records(nodes)
    assert not treemove.can_pick(rows[0]) and not treemove.accepts(rows[0]) and not treemove.accepts(rows[places["empty"]])
    assert treemove.can_pick(rows[1]) and not treemove.can_pick({**rows[1], "movable": False})
    assert treemove.into_target(rows, places, "z", 0) is REFUSED  # disabled
    assert where(treemove.gap_target(rows, places, "z", 0)) == (None, 0, "before")  # rows still go before it
    assert treemove.gap_target(rows, places, "z", 2) is REFUSED  # and not between its children, which is into it
    assert where(treemove.gap_target(rows, places, "a", 4, pick=1)) == ("docs", 1, "after")  # its own rows reorder among themselves


def test_a_loading_branch_takes_nothing():
    nodes = tree()
    nodes[1]["loading"] = True
    rows, places = records(nodes)
    assert treemove.into_target(rows, places, "z", places["pics"]) is REFUSED


def test_sorted_offers_into_and_the_top_level_only_and_no_index():
    assert where(at("z", 0 * 40 + 20, sorted_=True)) == ("docs", None, "into")
    assert at("z", 2 * 40 + 5, sorted_=True) is REFUSED  # between two children
    assert where(at("a", 999.0, pick=0, sorted_=True)) == (None, None, "after")
    assert at("z", 999.0, pick=0, sorted_=True) is NOOP  # already at the top
    rows, places = records()
    assert treemove.key_target(rows, places, "a", "arrow_down", True) is NOOP


def test_an_empty_table_takes_index_0_at_the_top():
    assert where(treemove.gap_target([], {}, "x", 0)) == (None, 0, "before")


@pytest.mark.parametrize("source, key, expected", [
    ("sub", "arrow_up", ("docs", 0, "before")),
    ("a", "arrow_down", ("docs", 1, "after")),
    ("z", "arrow_up", (None, 2, "before")),
    ("pics", "arrow_right", ("docs", APPEND, "into")),
    ("sub", "arrow_left", (None, 1, "after")),
    ("a", "arrow_up", "first"), ("sub", "arrow_down", "last"), ("docs", "arrow_right", "no_way_in"), ("a", "arrow_right", "no_way_in"), ("sub", "arrow_right", "no_way_in"), ("docs", "arrow_left", "top"),
])
def test_each_keyboard_move_and_its_ends(source, key, expected):
    rows, places = records()
    found = treemove.key_target(rows, places, source, key)
    assert (found if isinstance(found, str) else where(found)) == expected


def test_a_key_on_a_row_that_may_not_move_or_not_go_there_says_so():
    nodes = tree()
    nodes[0]["children"][0]["movable"] = False
    rows, places = records(nodes)
    assert treemove.key_target(rows, places, "a", "arrow_down") == "fixed"
    nodes = tree()
    nodes[0]["accepts_children"] = False  # b cannot go out into docs, which takes nothing new
    rows, places = records(nodes)
    assert treemove.key_target(rows, places, "b", "arrow_left") == "refused"


def test_the_event_has_the_paths_and_the_counted_end():
    rows, places = records()
    event = treemove.event_of(tree(), rows, places, "b", Place(None, APPEND, "into"), "pointer")
    assert (event.source, event.source_path, event.parent, event.parent_path, event.index, event.from_parent, event.from_index) == ("b", ["docs", "sub", "b"], None, [], 4, "sub", 0)
    assert (event.position, event.reason, event.refusal) == ("into", "pointer", None)
    lazy = treemove.event_of(tree(), rows, places, "z", Place("pics", APPEND, "into"), "pointer")
    assert lazy.index is None and lazy.parent_path == ["pics"]
    assert treemove.event_of(tree(), rows, places, "a", Place("docs", APPEND, "into"), "pointer").index == 1  # two children, one of them the row
    event.refuse("no")
    assert event.refusal == "no"


# -- the view -------------------------------------------------------------------------------------------------------------------


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.cols = Signal([{"key": "name", "title": "Name", "width": 240, "sortable": True}, {"key": "size", "title": "Size", "width": 100}])
        self.tree = Signal(tree())
        self.open = Signal(list(OPEN))
        self.opening = Signal("")
        self.column = Signal("")
        self.loads, self.events = [], []
        self.answer = "take"  # take, refuse or later

    @property
    def moves(self):
        return [(e.source, e.parent, e.index, e.position, e.reason) for e in self.events]

    def load(self):
        self.loads.append(self.opening.get())

    def moved(self, event):
        self.events.append(event)
        if self.answer == "refuse":
            event.refuse("A file of that name is there.")
        elif self.answer == "take":
            nodes = _copy(self.tree.get())
            held = _list(nodes, event.from_parent)
            node = held.pop(next(i for i, n in enumerate(held) if n["value"] == event.source))
            into = _list(nodes, event.parent)
            into.insert(len(into) if event.index is None else event.index, node)
            self.tree.set(nodes)


def _copy(nodes):
    return [{**n, "children": _copy(n["children"])} if "children" in n else dict(n) for n in nodes]


def _list(nodes, parent):
    if parent is None:
        return nodes
    stack = list(nodes)
    while stack:
        node = stack.pop()
        if node["value"] == parent:
            return node.setdefault("children", [])
        stack.extend(node.get("children") or [])
    raise KeyError(parent)


def opened(tmp_path, monkeypatch, movable=True, extra="", height=400, nodes=None, setup=None, rtl=False):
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
      Sort_Column: <| column |>
      On_Load: "load()"
      On_Move: "moved(event)"
      Movable: {"true" if movable else "false"}
      {extra}
      Style {{ Height: {height} }}
    }}
  }}
}}
""")
    said = []
    monkeypatch.setattr(treedrag, "announce", lambda view, text: said.append(text))
    app = App(root=tmp_path, width=600, height=height + 40)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    if nodes is not None:
        vm.tree.set(nodes)
    if setup is not None:
        setup(vm)
    app.show("main")
    if rtl:
        view.window.root.set(direction="rtl")
    settle(view)
    vm.app, vm.said = app, said
    return view, vm


def settle(view, n=8):
    for _ in range(n):
        view.window.advance(16)


def inst(view):
    return next(i for i in view.handle.composition.walk() if i.id == "root.t.table")


def cursor(view):
    return inst(view).state["cur_row"].get()


def body(view):
    return view._built.outer["root.t.table.hscroll.sheet.body_box.body"]


def press(view, name, **mods):
    view.window.simulate("key_down", key=name, **mods)
    view.window.simulate("key_up", key=name, **mods)
    settle(view, 4)


def on_row(view, row):
    view.node("root.t.table").focus()
    inst(view).state["cur_row"].set(row)
    settle(view, 3)


def point(view, row, part=0.5, x=30.0):
    node = body(view)
    return x, node.get("layout_y") + (row + part) * 40.0 - float(node.get("scroll_offset") or 0.0)


def drag(view, source, to, part=0.5, x=30.0, drop=True, from_x=100.0):
    sx, sy = point(view, source, x=from_x)
    tx, ty = point(view, to, part, x)
    view.window.simulate("pointer_down", x=sx, y=sy)
    view.window.simulate("pointer_move", x=sx + 10, y=sy)
    view.window.simulate("pointer_move", x=tx, y=ty)
    settle(view, 3)
    if drop:
        view.window.simulate("pointer_up", x=tx, y=ty)
        settle(view, 4)


def shown(vm):
    return [r["value"] for r in treetable.rows_of(vm.tree.get(), vm.open.get(), "name")]


def test_without_movable_alt_moves_the_cursor_and_nothing_else(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch, movable=False)
    on_row(view, 1)
    press(view, "arrow_down", alt=True)
    drag(view, 6, 0)
    assert vm.events == [] and vm.said == [] and not view.node("root.t.table").get("description")


@pytest.mark.parametrize("row, key, event, after", [
    (2, "arrow_up", ("sub", "docs", 0, "before", "keyboard"), ["docs", "sub", "b", "a", "pics", "empty", "z"]),
    (1, "arrow_down", ("a", "docs", 1, "after", "keyboard"), ["docs", "sub", "b", "a", "pics", "empty", "z"]),
    (2, "arrow_left", ("sub", None, 1, "after", "keyboard"), ["docs", "a", "sub", "b", "pics", "empty", "z"]),
])
def test_alt_and_an_arrow_moves_the_row_and_the_cursor_follows(tmp_path, monkeypatch, row, key, event, after):
    view, vm = opened(tmp_path, monkeypatch)
    on_row(view, row)
    press(view, key, alt=True)
    assert vm.moves == [event] and shown(vm) == after
    assert cursor(view) == after.index(event[0])
    assert view.node("root.t.table").get("description") == "Alt and arrow keys move a row"


def test_the_announcement_says_the_place(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch)
    on_row(view, 2)
    press(view, "arrow_up", alt=True)
    press(view, "arrow_left", alt=True)
    assert vm.said == ["Moved Sub into Docs, position 1 of 2", "Moved Sub to the top level, position 2 of 5"]


def test_into_a_closed_branch_from_the_keyboard_opens_it(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch, setup=lambda vm: vm.open.set([]))  # rows: docs, pics, empty, z
    on_row(view, 1)
    press(view, "arrow_right", alt=True)
    assert vm.moves == [("pics", "docs", 2, "into", "keyboard")] and vm.open.get() == ["docs"]
    assert shown(vm) == ["docs", "a", "sub", "pics", "empty", "z"] and cursor(view) == 3


def test_where_there_is_nowhere_to_go_the_table_says_so_and_calls_nothing(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch)
    for row, key in ((0, "arrow_up"), (6, "arrow_down"), (0, "arrow_right"), (0, "arrow_left")):
        on_row(view, row)
        press(view, key, alt=True)
        assert cursor(view) == row
    assert vm.events == [] and vm.said == ["Already first", "Already last", "Cannot move in", "Already at the top level"]


def test_a_refusal_is_said_and_an_app_that_moves_later_hears_nothing(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch)
    vm.answer = "refuse"
    on_row(view, 2)
    press(view, "arrow_up", alt=True)
    assert vm.said == ["A file of that name is there."] and cursor(view) == 2
    vm.answer = "later"
    press(view, "arrow_up", alt=True)  # among the same siblings, and not moved yet
    press(view, "arrow_left", alt=True)
    assert vm.said == ["A file of that name is there."] and len(vm.events) == 3 and cursor(view) == 2


def test_alt_and_left_on_a_row_does_not_also_go_back(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch)
    went = []
    monkeypatch.setattr(App, "back", lambda self: went.append(True))
    on_row(view, 2)
    press(view, "arrow_left", alt=True)
    assert vm.events and not went


def test_a_drag_into_a_row(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch)
    drag(view, 6, 0, 0.5)
    assert vm.moves == [("z", "docs", 2, "into", "pointer")] and shown(vm) == ["docs", "a", "sub", "b", "z", "pics", "empty"]
    assert vm.said == ["Picked up Z.txt", "Moved Z.txt into Docs, position 3 of 3"] and cursor(view) == 4
    event = vm.events[0]
    assert (event.source_path, event.parent_path, event.from_parent, event.from_index) == (["z"], ["docs"], None, 3)


def test_the_pointer_x_picks_the_level_under_a_subtree(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch)
    drag(view, 6, 3, 0.9, x=5.0)  # under the last row of docs' subtree, at the start side: the top level
    assert vm.moves == [("z", None, 1, "after", "pointer")]


def test_dropped_into_a_closed_branch_the_cursor_goes_to_it(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch, setup=lambda vm: vm.open.set([]))
    drag(view, 3, 0, 0.5)
    assert vm.moves == [("z", "docs", 2, "into", "pointer")] and cursor(view) == 0 and vm.open.get() == []
    assert vm.said[-1] == "Moved Z.txt into Docs, position 3 of 3"


def test_escape_cancels_and_the_release_chooses_nothing(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch, extra="Selection_Mode: SINGLE")
    drag(view, 6, 0, 0.5, drop=False)
    view.window.simulate("key_down", key="escape")
    settle(view, 3)
    x, y = point(view, 6)
    view.window.simulate("pointer_up", x=x, y=y)
    settle(view, 3)
    assert vm.events == [] and vm.said == ["Picked up Z.txt", "Move canceled"] and cursor(view) == -1
    assert inst(view).state["drag_row"].get() is None


def test_a_row_that_may_not_move_is_not_picked_up(tmp_path, monkeypatch):
    nodes = tree()
    nodes[3]["movable"] = False
    view, vm = opened(tmp_path, monkeypatch, nodes=nodes)
    drag(view, 6, 0, 0.5)
    assert vm.events == [] and vm.said == []


def test_the_row_leaving_the_nodes_ends_the_drag(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch)
    drag(view, 6, 0, 0.5, drop=False)
    vm.tree.set(tree()[:-1])
    settle(view, 3)
    assert vm.said[-1] == "Move canceled" and vm.events == []


def test_resting_on_a_closed_branch_opens_it_and_it_stays_open(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch, setup=lambda vm: vm.open.set([]))
    drag(view, 3, 0, 0.5, drop=False)
    settle(view, 25)  # about 450 ms: well short of 700
    assert vm.open.get() == []
    settle(view, 40)  # about 1100 ms: well past it
    assert vm.open.get() == ["docs"]
    x, y = point(view, 0)
    view.window.simulate("pointer_up", x=x, y=y)
    settle(view, 4)
    assert vm.moves == [("z", "docs", 2, "into", "pointer")] and vm.open.get() == ["docs"]


def test_resting_on_a_lazy_branch_loads_it_and_leaving_stops_the_wait(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch, setup=lambda vm: vm.open.set([]))
    drag(view, 3, 1, 0.5, drop=False)  # pics
    settle(view, 10)
    x, y = point(view, 2, 0.05)
    view.window.simulate("pointer_move", x=x, y=y)
    settle(view, 70)
    assert vm.loads == []
    x, y = point(view, 1)
    view.window.simulate("pointer_move", x=x, y=y)
    settle(view, 70)
    assert vm.loads == ["pics"] and vm.open.get() == ["pics"]


def test_a_virtual_tree_is_dragged_past_what_is_built(tmp_path, monkeypatch):
    nodes = [{"value": f"n{i}", "name": f"N{i}"} for i in range(300)]
    view, vm = opened(tmp_path, monkeypatch, height=300, nodes=nodes)
    drag(view, 0, 1, 0.5, drop=False)
    node = body(view)
    edge = node.get("layout_y") + node.get("layout_height") - 2
    view.window.simulate("pointer_move", x=30.0, y=edge)
    settle(view, 60)
    assert float(node.get("scroll_offset") or 0.0) > 100.0
    view.window.simulate("pointer_up", x=30.0, y=edge)
    settle(view, 4)
    (source, parent, index, _position, reason), = vm.moves
    assert source == "n0" and parent is None and index > 8 and reason == "pointer" and vm.tree.get()[index]["value"] == "n0"


def test_a_sorted_table_offers_into_without_a_place(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch, setup=lambda vm: vm.column.set("name"))
    drag(view, 6, 0, 0.5)
    assert vm.moves == [("z", "docs", None, "into", "pointer")] and vm.said[-1] == "Moved Z.txt into Docs"


def test_a_pointer_move_over_the_table_does_not_call_on_move(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch)
    for row in range(4):
        x, y = point(view, row)
        view.window.simulate("pointer_move", x=x, y=y)
    settle(view, 3)
    assert vm.events == []


@pytest.mark.skipif(not direction.supported(), reason="the engine has no right-to-left support")
def test_right_to_left_swaps_the_keys_and_counts_the_level_from_the_right(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch, rtl=True)
    on_row(view, 2)
    press(view, "arrow_right", alt=True)  # out, the way the row runs
    assert vm.moves == [("sub", None, 1, "after", "keyboard")]
    vm.tree.set(tree())
    settle(view)
    width = body(view).get("layout_width")
    drag(view, 6, 3, 0.9, x=width - 5.0, from_x=width - 100.0)
    assert vm.moves[-1] == ("z", None, 1, "after", "pointer")


def test_ten_thousand_rows_find_a_target_without_walking_them_and_move(tmp_path, monkeypatch):
    nodes = [{"value": f"n{i}", "name": f"N{i}"} for i in range(10000)]
    rows = treetable.rows_of(nodes, [], "name")
    places = {r["value"]: i for i, r in enumerate(rows)}
    _, looks = timed_against_workload(lambda: [treemove.pointer_target(rows, places, "n0", 40.0 * 9000 + 30, 40.0) for _ in range(2000)])
    assert looks < 10, looks  # 2000 looks, each a few rows: under half a hundredth of a unit each
    view, vm = opened(tmp_path, monkeypatch, height=300, nodes=nodes)
    on_row(view, 1)
    _, units = timed_against_workload(lambda: press(view, "arrow_up", alt=True))
    assert vm.moves == [("n1", None, 0, "before", "keyboard")] and units < 300, units
