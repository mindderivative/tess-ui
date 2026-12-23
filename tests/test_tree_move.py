"""Tree, moving a row to another parent: `Movable` and `On_Move`. The rules are `tess_ui.treemove`'s and the drag `treedrag`'s, as for a Tree Table (`test_tree_table_move.py` tests the rules one by one); here is the
`Tree`'s own part, driven headless with `simulate` and the window's own clock: where its rows are, Alt with an arrow, the focus, the pointer drag, a scrolling view around it, the records after a move and the cost
with ten thousand nodes. A real pointer, touch and a screen reader are not tested here (UNVERIFIED)."""

import copy

import pytest

from tess_ui import App, Signal, ViewModel, direction, treedrag, treemove, treetable, treeviewdrag
from tests.helpers import timed_against_workload


def tree():
    """docs (a, sub (b)), pics (lazy), empty (accepts, no children), z"""
    return [
        {"value": "docs", "label": "Docs", "children": [{"value": "a", "label": "A"}, {"value": "sub", "label": "Sub", "children": [{"value": "b", "label": "B"}]}]},
        {"value": "pics", "label": "Pics", "lazy": True},
        {"value": "empty", "label": "Empty", "accepts_children": True, "children": []},
        {"value": "z", "label": "Z"},
    ]


OPEN = ["docs", "sub"]  # rows: 0 docs, 1 a, 2 sub, 3 b, 4 pics, 5 empty, 6 z
ROW = 56.0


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


def take(nodes, event):
    nodes = _copy(nodes)
    held = _list(nodes, event.from_parent)
    node = held.pop(next(i for i, n in enumerate(held) if n["value"] == event.source))
    into = _list(nodes, event.parent)
    into.insert(len(into) if event.index is None else event.index, node)
    return nodes


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.tree = Signal(tree())
        self.open = Signal(list(OPEN))
        self.opening = Signal("")
        self.chosen = Signal("")
        self.loads, self.events = [], []
        self.answer = "take"  # take or refuse

    @property
    def moves(self):
        return [(e.source, e.parent, e.index, e.position, e.reason) for e in self.events]

    def load(self):
        self.loads.append(self.opening.get())

    def moved(self, event):
        self.events.append(event)
        if self.answer == "refuse":
            event.refuse("A file of that name is there.")
        else:
            self.tree.set(take(self.tree.get(), event))


def opened(tmp_path, monkeypatch, movable=True, nodes=None, setup=None, rtl=False, scroller=None):
    body = f"""Tree {{
      Name: t
      Label: Files
      Nodes: <| tree |>
      Expanded: <| open |>
      Selected: <| chosen |>
      Opened: <| opening |>
      On_Load: "load()"
      On_Move: "moved(event)"
      Movable: {"true" if movable else "false"}
    }}"""
    if scroller:
        body = f"""ScrollView {{
      Name: sv
      Style {{ Height: {scroller}, Width: 100% }}
      Children {{
        {body}
      }}
    }}"""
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
    {body}
  }}
}}
""")
    said = []
    monkeypatch.setattr(treedrag, "announce", lambda view, text: said.append(text))
    app = App(root=tmp_path, width=400, height=480)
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


def row(view, value):
    path = next(i for i in view._built.nodes if i.endswith(f".row[{value}]"))
    return view.node(path)


def focused(view, vm):
    return [v for v in shown(vm) if row(view, v).get("focused")]


def press(view, name, **mods):
    view.window.simulate("key_down", key=name, **mods)
    view.window.simulate("key_up", key=name, **mods)
    settle(view, 5)


def on_row(view, value):
    row(view, value).focus()
    settle(view, 3)


def point(view, value, part=0.5, x=200.0):
    node = row(view, value)
    return x, node.get("layout_y") + part * node.get("layout_height")


def drag(view, source, to, part=0.5, x=200.0, drop=True, from_x=200.0):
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
    return [r["value"] for r in treetable.rows_of(vm.tree.get(), vm.open.get(), "label")]


def test_without_movable_nothing_changes(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch, movable=False)
    went = []
    monkeypatch.setattr(App, "back", lambda self: went.append(True))
    on_row(view, "docs")
    press(view, "arrow_left", alt=True)  # as before: Left closes the open branch, and the key goes on to the app
    assert vm.open.get() == ["sub"] and went
    drag(view, "z", "pics")
    assert vm.events == [] and vm.said == [] and not view.node("root.t").get("description")


@pytest.mark.parametrize("value, key, event, after", [
    ("sub", "arrow_up", ("sub", "docs", 0, "before", "keyboard"), ["docs", "sub", "b", "a", "pics", "empty", "z"]),
    ("a", "arrow_down", ("a", "docs", 1, "after", "keyboard"), ["docs", "sub", "b", "a", "pics", "empty", "z"]),
    ("sub", "arrow_left", ("sub", None, 1, "after", "keyboard"), ["docs", "a", "sub", "b", "pics", "empty", "z"]),
])
def test_alt_and_an_arrow_moves_the_row_and_the_focus_follows(tmp_path, monkeypatch, value, key, event, after):
    view, vm = opened(tmp_path, monkeypatch)
    on_row(view, value)
    press(view, key, alt=True)
    assert vm.moves == [event] and shown(vm) == after and vm.open.get() == OPEN
    assert focused(view, vm) == [value]
    assert view.node("root.t").get("description") == "Alt and arrow keys move a row"


def test_into_a_closed_branch_from_the_keyboard_opens_it(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch, setup=lambda vm: vm.open.set([]))
    on_row(view, "pics")
    press(view, "arrow_right", alt=True)
    assert vm.moves == [("pics", "docs", 2, "into", "keyboard")] and vm.open.get() == ["docs"]
    assert focused(view, vm) == ["pics"] and vm.said == ["Moved Pics into Docs, position 3 of 3"]


def test_nowhere_to_go_and_a_refusal_are_said(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch)
    for value, key in (("docs", "arrow_up"), ("z", "arrow_down"), ("docs", "arrow_right"), ("docs", "arrow_left")):
        on_row(view, value)
        press(view, key, alt=True)
        assert focused(view, vm) == [value]
    assert vm.events == [] and vm.said == ["Already first", "Already last", "Cannot move in", "Already at the top level"] and vm.open.get() == OPEN
    vm.answer = "refuse"
    on_row(view, "sub")
    press(view, "arrow_up", alt=True)
    assert vm.said[-1] == "A file of that name is there." and focused(view, vm) == ["sub"]


def test_alt_and_left_on_a_row_does_not_also_go_back(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch)
    went = []
    monkeypatch.setattr(App, "back", lambda self: went.append(True))
    on_row(view, "sub")
    press(view, "arrow_left", alt=True)
    assert vm.events and not went


def test_a_drag_into_a_row_moves_it_and_chooses_nothing(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch)
    drag(view, "z", "docs")
    assert vm.moves == [("z", "docs", 2, "into", "pointer")] and shown(vm) == ["docs", "a", "sub", "b", "z", "pics", "empty"]
    assert vm.said == ["Picked up Z", "Moved Z into Docs, position 3 of 3"] and vm.chosen.get() == "" and focused(view, vm) == ["z"]
    event = vm.events[0]
    assert (event.source_path, event.parent_path, event.from_parent, event.from_index) == (["z"], ["docs"], None, 3)


@pytest.mark.parametrize("x, expected", [(5.0, ("z", None, 1, "after", "pointer")), (50.0, ("z", "docs", 2, "after", "pointer")), (75.0, ("z", "sub", 1, "after", "pointer"))])
def test_the_pointer_x_picks_the_level_under_a_subtree(tmp_path, monkeypatch, x, expected):
    view, vm = opened(tmp_path, monkeypatch)
    drag(view, "z", "b", 0.9, x=x)  # a row is indented 16 and 24 for each level
    assert vm.moves == [expected]


def test_dropped_into_a_closed_branch_the_focus_goes_to_it(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch, setup=lambda vm: vm.open.set([]))
    drag(view, "z", "docs")
    assert vm.moves == [("z", "docs", 2, "into", "pointer")] and vm.open.get() == [] and focused(view, vm) == ["docs"]


def test_escape_cancels_and_the_release_chooses_nothing(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch)
    drag(view, "z", "docs", drop=False)
    view.window.simulate("key_down", key="escape")
    settle(view, 3)
    x, y = point(view, "z")
    view.window.simulate("pointer_up", x=x, y=y)
    settle(view, 3)
    assert vm.events == [] and vm.said == ["Picked up Z", "Move canceled"] and vm.chosen.get() == ""
    view.window.simulate("pointer_down", x=x, y=y)  # and a plain press after it is one
    view.window.simulate("pointer_up", x=x, y=y)
    settle(view, 3)
    assert vm.chosen.get() == "z"


def test_a_row_that_may_not_move_and_a_chevron_are_not_picked_up(tmp_path, monkeypatch):
    nodes = tree()
    nodes[3]["movable"] = False
    view, vm = opened(tmp_path, monkeypatch, nodes=nodes)
    drag(view, "z", "docs")
    drag(view, "docs", "empty", from_x=28.0)  # the chevron of a row at level 0 is 16 to 40 from its start
    assert vm.events == [] and vm.said == []


def test_a_row_never_goes_under_itself_and_one_leaving_ends_the_drag(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch)
    drag(view, "docs", "b")
    assert vm.events == [] and vm.said == ["Picked up Docs", "Move canceled"]
    del vm.said[:]
    drag(view, "z", "docs", drop=False)
    vm.tree.set(tree()[:-1])
    settle(view, 3)
    assert vm.said == ["Picked up Z", "Move canceled"] and vm.events == []


def test_resting_on_a_closed_branch_opens_it_and_it_stays_open(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch, setup=lambda vm: vm.open.set([]))
    drag(view, "z", "docs", drop=False)
    settle(view, 25)  # about 450 ms: well short of 700
    assert vm.open.get() == []
    settle(view, 40)  # well past it
    assert vm.open.get() == ["docs"]
    x, y = point(view, "docs")
    view.window.simulate("pointer_up", x=x, y=y)
    settle(view, 4)
    assert vm.moves == [("z", "docs", 2, "into", "pointer")] and vm.open.get() == ["docs"]


def test_resting_on_a_lazy_branch_loads_it(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch, setup=lambda vm: vm.open.set([]))
    drag(view, "z", "pics", drop=False)
    settle(view, 70)
    assert vm.loads == ["pics"] and vm.open.get() == ["pics"]
    view.window.simulate("key_down", key="escape")


def test_the_scrolling_view_around_the_tree_scrolls_near_its_edge(tmp_path, monkeypatch):
    nodes = [{"value": f"n{i}", "label": f"N{i}"} for i in range(30)]
    view, vm = opened(tmp_path, monkeypatch, nodes=nodes, scroller=300)
    sv = view._built.outer["root.sv"]
    drag(view, "n0", "n1", drop=False)
    edge = sv.get("layout_y") + 298
    view.window.simulate("pointer_move", x=200.0, y=edge)
    settle(view, 60)
    assert float(sv.get("scroll_offset") or 0.0) > 100.0
    view.window.simulate("pointer_up", x=200.0, y=edge)
    settle(view, 4)
    (source, parent, index, _position, reason), = vm.moves
    assert source == "n0" and parent is None and index > 6 and reason == "pointer" and vm.tree.get()[index]["value"] == "n0"


@pytest.mark.skipif(not direction.supported(), reason="the engine has no right-to-left support")
def test_right_to_left_swaps_the_keys_and_counts_the_level_from_the_right(tmp_path, monkeypatch):
    view, vm = opened(tmp_path, monkeypatch, rtl=True)
    on_row(view, "sub")
    press(view, "arrow_right", alt=True)  # out, the way the row runs
    assert vm.moves == [("sub", None, 1, "after", "keyboard")]
    vm.tree.set(tree())
    settle(view)
    width = view.node("root.t").get("layout_width")
    drag(view, "z", "b", 0.9, x=width - 5.0)
    assert vm.moves[-1] == ("z", None, 1, "after", "pointer")


# -- the records after a move: what `treetable.rows_of` remembers is keyed on the lists' identity ---------------------------------


def check_cold(nodes, where=""):
    """The records from what is remembered are those of a cold build of a deep copy (no list in it was ever seen)."""
    got = treetable.rows_of(nodes, OPEN, "label")
    assert got == treetable.rows_of(copy.deepcopy(nodes), OPEN, "label"), where
    return got


def test_the_records_follow_a_move_in_place_and_by_copies_and_back():
    nodes = tree()
    first = check_cold(nodes)
    docs, empty = nodes[0]["children"], nodes[2]["children"]
    empty.append(docs.pop(1))  # `sub` and what is under it: the same lists, at a new parent and level
    moved = check_cold(nodes, "in place")
    assert [r["value"] for r in moved] == ["docs", "a", "pics", "empty", "z"]
    docs.append(empty.pop())
    assert check_cold(nodes, "back") == first
    rows = treetable.rows_of(nodes, OPEN, "label")
    event = treemove.event_of(nodes, rows, {r["value"]: i for i, r in enumerate(rows)}, "sub", treemove.Place(None, 0, "before"), "pointer")
    copied = take(nodes, event)
    assert [(r["value"], r["tree"]["level"]) for r in check_cold(copied, "copies")][:2] == [("sub", 0), ("b", 1)]
    assert check_cold(nodes, "undone") == first


# -- the cost -----------------------------------------------------------------------------------------------------------------


class _Node:
    def __init__(self, top, asked):
        self.top, self.asked = top, asked

    def get(self, name):
        self.asked.append(name)
        return {"layout_x": 0.0, "layout_y": self.top, "layout_width": 300.0, "layout_height": ROW}[name]


def test_ten_thousand_rows_are_not_walked_by_a_pointer_move():
    nodes = [{"value": f"n{i}", "label": f"N{i}"} for i in range(10000)]
    rows = treetable.rows_of(nodes, [], "label")
    places = {r["value"]: i for i, r in enumerate(rows)}
    asked = []
    sizes = treeviewdrag._RowNodes((0.0, 0.0, 300.0, 10000 * ROW), [_Node(i * ROW, asked) for i in range(10000)], 24.0, 16.0, False)
    assert sizes.measure(9000 * ROW + 28) == (9000.5, 1.0) and len(asked) < 100  # by halves: 14 rows of the 10000 are looked at

    def looks():
        for _ in range(2000):
            y, height = sizes.measure(9000 * ROW + 30)
            treemove.pointer_target(rows, places, "n0", y, height)

    _, units = timed_against_workload(looks)
    assert units < 10, units

    def one_move():
        event = treemove.event_of(nodes, rows, places, "n1", treemove.key_target(rows, places, "n1", "arrow_up"), "keyboard")
        after = take(nodes, event)
        assert treemove.landed(after, event) == (1, 10000)
        treetable.rows_of(after, [], "label")

    _, units = timed_against_workload(one_move)
    assert units < 20, units
