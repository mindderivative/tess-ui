"""The rows of a Tree Table and a Grid View are remembered between edits (`treetable.rows_of`, `gridview.rows_of`): only the lists an edit touched are made again. The remembering must change nothing a person or a host
can see, so each is compared with the plain version it replaces (written out here) over seeded random runs of edits; and the work of one edit is counted (no clock): how many lists of nodes are flattened, and
whether the tiles are cut into pairs again. Nodes and lists changed in place are compared too: they must show as they are, a replaced one only makes the work cheaper."""

import copy
import random

import pytest

from tess_ui import App, Signal, ViewModel, datatable, gridview, tel, treetable


# -- the plain versions -------------------------------------------------------------------------------------------------------------


def old_tree_rows(nodes, expanded, tree_column):
    column = str(tree_column or "")
    out = []
    for r in tel._tree_rows(nodes, expanded):
        record = {k: v for k, v in r["node"].items() if k != "children"}
        if column and column not in record:
            record[column] = r["label"]
        if r["icon"] and column:
            record["icons"] = {**(record.get("icons") or {}), column: r["icon"]}
        record["tree"] = {"level": r["level"], "branch": r["branch"], "open": r["open"], "parent": r["parent"], "set_size": r["set_size"], "pos_in_set": r["pos_in_set"], "loading": r["loading"]}
        out.append(record)
    return out


def old_grid_rows(items, count, group_by="", span_field=""):  # the view passes the span field too; the plain cut has none
    count = max(1, int(count or 1))
    listed = list(items) if hasattr(items, "__iter__") and not isinstance(items, (str, bytes)) else []
    if group_by:  # a heading row, then the tiles of the run `count` to a row, cut from scratch every time
        rows, start = [], 0
        while start < len(listed):
            stop = start + 1
            while stop < len(listed) and str(listed[stop].get(group_by) or "") == str(listed[start].get(group_by) or ""):
                stop += 1
            if listed[start].get(group_by):
                rows.append([(-1, str(listed[start][group_by]))])
            rows.extend([(i, listed[i]) for i in range(at, min(at + count, stop))] for at in range(start, stop, count))
            start = stop
        return rows
    return [[(i, listed[i]) for i in range(start, min(start + count, len(listed)))] for start in range(0, len(listed), count)]


# -- a random tree and the edits a host makes -----------------------------------------------------------------------------------


class Forest:
    """A tree of nodes `{value, name, children?, lazy?, loading?, icon?, label?}` that is edited the way a host does: each edit gives back a new top list and copies the lists and nodes down to the change."""

    def __init__(self, rng):
        self.rng = rng
        self.next = 0
        self.nodes = [self.make(0) for _ in range(rng.randint(2, 6))]

    def make(self, depth):
        self.next += 1
        node = {"value": f"n{self.next}", "name": f"Node {self.next}", "size": str(self.next)}
        if self.rng.random() < 0.3:
            node["icon"] = "folder"
        if self.rng.random() < 0.2:
            node["label"] = f"Label {self.next}"
        if depth < 3 and self.rng.random() < 0.5:
            node["children"] = [self.make(depth + 1) for _ in range(self.rng.randint(0, 4))]
        elif self.rng.random() < 0.15:
            node["lazy"] = True
        return node

    def paths(self):
        found = []

        def walk(level, prefix):
            for i, node in enumerate(level):
                found.append((*prefix, i))
                walk(node.get("children") or [], (*prefix, i))

        walk(self.nodes, ())
        return found

    def edit_at(self, path, change):
        """Copies the lists and nodes along `path` and applies `change(list, index)` to the copy of the list that holds the node."""

        def go(level, rest):
            level = list(level)
            if len(rest) == 1:
                change(level, rest[0])
            else:
                node = dict(level[rest[0]])
                node["children"] = go(node["children"], rest[1:])
                level[rest[0]] = node
            return level

        self.nodes = go(self.nodes, path)

    def all_values(self):
        values = []

        def walk(level):
            for node in level:
                values.append(node["value"])
                walk(node.get("children") or [])

        walk(self.nodes)
        return values


def random_edit(forest, rng, opened):
    kind = rng.choice(["open", "close", "update", "update", "insert", "remove", "sort", "load", "append_in_place", "mutate_in_place", "children_in_place", "swap_in_place"])
    paths = forest.paths()
    values = forest.all_values()
    if kind == "open" and values:
        opened.append(rng.choice(values))
    elif kind == "close" and opened:
        opened.remove(rng.choice(opened))
    elif kind == "update" and paths:
        forest.edit_at(rng.choice(paths), lambda level, i: level.__setitem__(i, {**level[i], "name": f"Changed {rng.random()}", "icon": "star"}))
    elif kind == "insert" and paths:
        new = forest.make(2)
        forest.edit_at(rng.choice(paths), lambda level, i: level.insert(i, new))
    elif kind == "remove" and len(paths) > 1:
        forest.edit_at(rng.choice(paths), lambda level, i: level.pop(i))
    elif kind == "sort":
        def sort(level):
            return [{**n, "children": sort(n["children"])} if n.get("children") else n for n in sorted(level, key=lambda n: n["name"], reverse=rng.random() < 0.5)]

        forest.nodes = sort(forest.nodes)
    elif kind == "load":
        lazy = [p for p in paths if (lambda n: n.get("lazy") and not n.get("children"))(_node_at(forest.nodes, p))]
        if lazy:
            forest.edit_at(rng.choice(lazy), lambda level, i: level.__setitem__(i, {**level[i], "loading": False, "children": [forest.make(2), forest.make(2)]}))
    elif kind == "append_in_place":  # the list the host holds changed in place and given back as it is: the nodes of the list asked for are looked at again (a list deeper down is not: see `rows_of`)
        forest.nodes.append(forest.make(2))
    elif kind == "mutate_in_place" and paths:  # a node of any depth changed in place
        node = _node_at(forest.nodes, rng.choice(paths))
        node["name"] = f"Mutated {rng.random()}"
        if rng.random() < 0.3:
            node["icon"] = "star"
            node["icons"] = {"name": "x"}
    elif kind == "children_in_place" and paths:  # the children of a node of any depth changed in place (so the node becomes, or stops being, a branch)
        node = _node_at(forest.nodes, rng.choice(paths))
        node.setdefault("children", [])
        if node["children"] and rng.random() < 0.5:
            node["children"].pop()
        else:
            node["children"].append(forest.make(2))
    elif kind == "swap_in_place" and paths:  # a node of any depth put in place of another in its own list
        path = rng.choice(paths)
        level = forest.nodes if len(path) == 1 else (_node_at(forest.nodes, path[:-1]).get("children") or [])
        if path[-1] < len(level):
            level[path[-1]] = forest.make(2)


def _node_at(nodes, path):
    node = None
    level = nodes
    for i in path:
        node = level[i]
        level = node.get("children") or []
    return node


@pytest.mark.parametrize("seed", range(12))
def test_the_remembered_rows_are_the_rows_the_plain_flatten_gives(seed):
    rng = random.Random(seed)
    forest = Forest(rng)
    opened = []
    column = rng.choice(["name", "", "label_col"])
    for step in range(120):
        random_edit(forest, rng, opened)
        got = treetable.rows_of(forest.nodes, list(opened), column)
        assert got == old_tree_rows(forest.nodes, list(opened), column), (seed, step)


@pytest.mark.parametrize("seed", range(12))
def test_a_copy_of_the_top_list_shows_what_was_changed_in_place_deeper_down(seed):
    rng = random.Random(100 + seed)
    forest = Forest(rng)
    opened = forest.all_values()[: rng.randint(2, 12)]
    column = rng.choice(["name", ""])
    for step in range(120):
        random_edit(forest, rng, opened)
        top = list(forest.nodes)
        assert treetable.rows_of(top, list(opened), column) == old_tree_rows(top, list(opened), column), (seed, step)


def test_a_node_changed_in_place_below_the_top_list_shows_as_it_is():
    deep = {"value": "d", "name": "Before", "children": []}
    tree = [{"value": "a", "name": "A", "children": [{"value": "b", "name": "B", "children": [deep]}]}, {"value": "z", "name": "Z"}]
    opened = ["a", "b"]
    assert [r["name"] for r in treetable.rows_of(tree, opened, "name")] == ["A", "B", "Before", "Z"]
    deep["name"] = "After"
    assert [r["name"] for r in treetable.rows_of(list(tree), opened, "name")] == ["A", "B", "After", "Z"]
    deep["children"].append({"value": "e", "name": "E"})  # it became a branch
    rows = treetable.rows_of(list(tree), opened, "name")
    assert rows[2]["tree"]["branch"] and rows == old_tree_rows(list(tree), opened, "name")
    tree[0]["children"][0]["children"][0] = {"value": "d", "name": "Put"}  # a node put in place of another, deeper down
    assert [r["name"] for r in treetable.rows_of(list(tree), opened, "name")] == ["A", "B", "Put", "Z"]


def test_the_random_forests_do_have_open_branches_to_reuse():
    deepest = 0
    for seed in range(12):
        forest = Forest(random.Random(seed))
        rows = treetable.rows_of(forest.nodes, forest.all_values(), "name")
        deepest = max(deepest, *(r["tree"]["level"] for r in rows))
    assert deepest >= 2


@pytest.mark.parametrize("seed", range(8))
def test_the_remembered_tiles_in_rows_are_the_rows_the_plain_cut_gives(seed):
    rng = random.Random(seed)
    items = [{"id": i} for i in range(rng.randint(0, 40))]
    for step in range(120):
        what = rng.choice(["width", "width", "update", "insert", "remove", "same"])
        if what == "update" and items:
            items = list(items)
            items[rng.randrange(len(items))] = {"id": f"u{step}"}
        elif what == "insert":
            items = [*items, {"id": f"i{step}"}]
        elif what == "remove" and items:
            items = items[:-1]
        count = rng.randint(0, 7)
        assert gridview.rows_of(items, count) == old_grid_rows(items, count), (seed, step)
    assert gridview.rows_of(None, 3) == [] and gridview.rows_of("text", 3) == []


def test_a_tile_replaced_in_place_shows_as_it_is_at_the_same_and_at_another_width():
    items = [{"id": i} for i in range(10)]
    assert gridview.rows_of(items, 3)[1][0] == (3, {"id": 3})
    items[3] = {"id": "new"}
    assert gridview.rows_of(items, 3) == old_grid_rows(items, 3)
    assert gridview.rows_of(items, 3)[1][0] == (3, {"id": "new"})
    items[4] = {"id": "newer"}
    assert gridview.rows_of(items, 4) == old_grid_rows(items, 4)
    assert gridview.rows_of(items, 3) == old_grid_rows(items, 3)


@pytest.mark.parametrize("seed", range(8))
def test_the_remembered_groups_are_the_groups_cut_from_scratch(seed):
    rng = random.Random(seed)
    items = [{"id": i, "day": rng.choice("ab")} for i in range(rng.randint(0, 40))]
    for step in range(120):
        what = rng.choice(["width", "replace", "field", "insert", "remove", "same"])
        if what == "replace" and items:
            items = list(items)
            items[rng.randrange(len(items))] = {"id": f"u{step}", "day": rng.choice("abc")}
        elif what == "field" and items:
            items[rng.randrange(len(items))]["day"] = rng.choice("abc")  # the same dict in the same list: only its field says it moved
        elif what == "insert":
            items = [*items, {"id": f"i{step}", "day": rng.choice("ab")}]
        elif what == "remove" and items:
            items = items[:-1]
        count = rng.randint(1, 7)
        assert gridview.rows_of(items, count, "day") == old_grid_rows(items, count, "day"), (seed, step, what)


def test_a_group_changed_in_place_is_not_the_stale_group_the_cache_held():
    items = [{"id": i, "day": "a" if i < 5 else "b"} for i in range(10)]
    assert gridview.rows_of(items, 3, "day") == old_grid_rows(items, 3, "day")
    items[2]["day"] = "b"  # the item and the list are the ones remembered; only the field differs
    assert gridview.rows_of(items, 3, "day") == old_grid_rows(items, 3, "day") != gridview.rows_of(items, 3)
    assert [r[0][1] for r in gridview.rows_of(items, 3, "day") if r[0][0] < 0] == ["a", "b", "a", "b"]


# -- the work of one edit ---------------------------------------------------------------------------------------------------------


def wide_tree(top=30, below=20):
    return [{"value": f"d{i}", "name": f"Dir {i}", "size": "", "children": [{"value": f"d{i}f{j}", "name": f"File {j}", "size": str(j)} for j in range(below)]} for i in range(top)]


def counting(monkeypatch):
    built = [0]
    real = treetable._Entry.__init__

    def init(self, *args):
        built[0] += 1
        real(self, *args)

    monkeypatch.setattr(treetable._Entry, "__init__", init)
    return built


def test_opening_a_branch_makes_the_rows_of_the_lists_above_it_and_below_it_only(monkeypatch):
    nodes = wide_tree()
    opened = [f"d{i}" for i in range(30)]
    treetable.rows_of(nodes, opened, "name")
    built = counting(monkeypatch)
    again = treetable.rows_of(nodes, list(opened), "name")  # nothing changed: nothing made again
    assert built[0] == 0 and len(again) == 30 + 30 * 20
    built[0] = 0
    closed = treetable.rows_of(nodes, [v for v in opened if v != "d7"], "name")  # one branch closes: the top list is made again, the 29 lists below it are not
    assert built[0] == 1 and len(closed) == len(again) - 20
    built[0] = 0
    reopened = treetable.rows_of(nodes, opened, "name")  # and opens: the top list is made again; the list under it was kept (made again if it had been forgotten)
    assert built[0] in (1, 2) and reopened == again


def test_replacing_one_node_makes_the_lists_down_to_it_again_only(monkeypatch):
    nodes = wide_tree()
    opened = [f"d{i}" for i in range(30)]
    treetable.rows_of(nodes, opened, "name")
    built = counting(monkeypatch)
    top = list(nodes)
    branch = dict(top[5])
    children = list(branch["children"])
    children[3] = {**children[3], "name": "Renamed"}
    branch["children"], top[5] = children, branch
    rows = treetable.rows_of(top, opened, "name")
    assert built[0] == 2 and rows == old_tree_rows(top, opened, "name")  # the top list and the list of that branch, not the other 29


def test_a_new_open_state_or_column_is_not_taken_from_a_stale_entry():
    nodes = wide_tree(3, 2)
    a = treetable.rows_of(nodes, ["d0"], "name")
    b = treetable.rows_of(nodes, ["d0", "d1"], "name")
    c = treetable.rows_of(nodes, ["d0"], "size")
    assert (len(a), len(b)) == (5, 7) and c == old_tree_rows(nodes, ["d0"], "size") and a == old_tree_rows(nodes, ["d0"], "name")


def test_the_tiles_are_cut_into_pairs_again_only_when_the_list_changes(monkeypatch):
    items = [{"id": i} for i in range(50)]
    gridview.rows_of(items, 3)
    pairs = [0]
    real = enumerate

    def counted(x, *args):
        pairs[0] += 1
        return real(x, *args)

    monkeypatch.setattr(gridview, "enumerate", counted, raising=False)
    gridview.rows_of(items, 3)
    gridview.rows_of(items, 4)  # the width changed: the rows are cut again, the pairs are not
    gridview.rows_of(items, 2)
    assert pairs[0] == 0
    gridview.rows_of([*items[:4], {"id": "new"}, *items[5:]], 2)  # another list
    assert pairs[0] == 1


# -- the views, with the plain version put back ------------------------------------------------------------------------------------


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.cols = Signal([{"key": "name", "title": "Name", "width": 200}, {"key": "size", "title": "Size", "width": 80}])
        self.tree = Signal([])
        self.open = Signal([])
        self.items = Signal([])
        self.opening = Signal("")


def opened_view(tmp_path):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text("""---
TDL: 0.2
Name: main
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Align_Content: top_left, Width: 100%, Height: 100% }
  Children {
    TreeTable { Name: t, Label: Files, Columns: <| cols |>, Nodes: <| tree |>, Expanded: <| open |>, Opened: <| opening |>, Style { Height: 200 } }
    GridView { Name: g, Label: Photos, Items: <| items |>, Group_By: day, Style { Height: 200, Width: 100% } }
  }
}
""")
    app = App(root=tmp_path, width=420, height=460)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    app.show("main")
    return app, view, vm


def run_view(tmp_path, seed):
    app, view, vm = opened_view(tmp_path)
    rng = random.Random(seed)
    forest = Forest(rng)
    opened, items = [], [{"id": f"i{i}", "label": f"Photo {i}", "day": f"D{i // 7}"} for i in range(30)]
    vm.items.set(items)
    seen = []
    for step in range(25):
        if rng.random() < 0.7:
            random_edit(forest, rng, opened)
            vm.tree.set(list(forest.nodes))
            vm.open.set(list(opened))
        else:
            if rng.random() < 0.25 and items:  # a record replaced by one in another group, as a host does it: a new list holding the new record
                items = list(items)
                items[rng.randrange(len(items))] = {"id": f"r{step}", "label": f"Moved {step}", "day": f"D{rng.randint(0, 5)}"}
            else:
                items = [*items[:-1]] if rng.random() < 0.3 and items else [*items, {"id": f"x{step}", "label": f"New {step}", "day": f"D{step // 9}"}]
            vm.items.set(items)
            view.window.simulate("resize", width=float(rng.choice([300, 420, 600])), height=460.0)
        for _ in range(3):
            view.window.advance(16)
        seen.append(sorted(i for i in view._built.nodes if ".row[" in i or ".tile[" in i))
    return seen


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_the_built_rows_and_tiles_are_the_same_with_the_plain_functions(tmp_path, monkeypatch, seed):
    with monkeypatch.context() as plain:
        plain.setitem(tel._REGISTERED, "treetable_rows", tel._recorded("treetable_rows", old_tree_rows))  # the functions a view's expressions call
        plain.setitem(tel._REGISTERED, "grid_rows", tel._recorded("grid_rows", old_grid_rows))
        before = run_view(tmp_path / "plain", seed)
    after = run_view(tmp_path / "cached", seed)
    assert after == before and any(after)


# -- a row moved to another parent (`TreeTable { Movable: true }`): the hardest case for what is remembered ----------------------------------------------------------------------


def movable_tree():
    return [
        {"value": "docs", "name": "Docs", "children": [{"value": "a", "name": "A"}, {"value": "sub", "name": "Sub", "children": [{"value": "b", "name": "B"}]}]},
        {"value": "pics", "name": "Pics", "children": [{"value": "p", "name": "P"}]},
        {"value": "leaf", "name": "Leaf"},
    ]


MOVE_OPEN = ["docs", "sub", "pics", "leaf"]


def check_cold(tree, where=""):
    """The rows from what is remembered are those of a cold build of a deep copy (no list in it was ever seen)."""
    got = treetable.rows_of(tree, list(MOVE_OPEN), "name")
    assert got == treetable.rows_of(copy.deepcopy(tree), list(MOVE_OPEN), "name") == old_tree_rows(tree, list(MOVE_OPEN), "name"), where
    return got


def moved_in_place(tree):
    docs, pics = tree[0]["children"], tree[1]["children"]
    pics.append(docs.pop(1))  # `sub` and what is under it: the same lists, at a new parent


def moved_by_copies(tree):
    docs, pics = tree[0], tree[1]
    sub = docs["children"][1]
    return [{**docs, "children": [docs["children"][0]]}, {**pics, "children": [*pics["children"], sub]}, tree[2]]


def test_a_moved_subtree_is_made_again_at_its_new_level_and_parent():
    tree = movable_tree()
    check_cold(tree)
    sub = tree[0]["children"].pop(1)
    top = [sub, *tree]  # the same lists under `sub`, one level up
    rows = check_cold(top, "up a level")
    assert [(r["value"], r["tree"]["level"], r["tree"]["parent"]) for r in rows[:2]] == [("sub", 0, None), ("b", 1, "sub")]


def test_a_move_by_lists_changed_in_place_and_by_copies_shows_as_a_cold_build():
    tree = movable_tree()
    check_cold(tree)
    moved_in_place(tree)
    check_cold(tree, "in place")
    check_cold(list(tree), "a new top list")
    tree = movable_tree()
    check_cold(tree)
    check_cold(moved_by_copies(tree), "by copies")


def test_a_leaf_that_gains_children_and_a_branch_that_loses_its_last():
    tree = movable_tree()
    check_cold(tree)
    node = tree[1]["children"].pop()
    tree[2]["children"] = [node]  # the leaf gains a `children` key, and `pics` has none left
    rows = check_cold(tree, "in place")
    assert [r["tree"]["branch"] for r in rows if r["value"] in ("pics", "leaf")] == [False, True]
    check_cold(list(tree), "a new top list")


def test_moving_back_and_forth_does_not_take_an_older_entry():
    there = movable_tree()
    first = check_cold(there)
    back = moved_by_copies(there)
    for _ in range(3):
        check_cold(back, "moved")
        assert check_cold(there, "undone") == first
    moved_in_place(there)
    check_cold(there, "the first list changed in place after it was remembered")


def test_the_data_tables_keys_and_places_follow_a_move():
    tree = movable_tree()
    before = treetable.rows_of(tree, MOVE_OPEN, "name")
    keys, places = datatable._keys_of(before, "value")
    assert keys[places["sub"]] == "sub" and places["sub"] < places["pics"]
    moved_in_place(tree)
    after = treetable.rows_of(tree, MOVE_OPEN, "name")
    keys, places = datatable._keys_of(after, "value")
    assert keys == [r["value"] for r in after] and places["pics"] < places["sub"] < places["b"] < places["leaf"]
    before[:] = after  # the same list object with other rows in it
    assert datatable._keys_of(before, "value")[0] == keys
