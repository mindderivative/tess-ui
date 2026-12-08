"""The reading half of the live AT-SPI test (`test_atspi_tree_list.py`), run against a fake bus so a mistake in it shows without a compositor: how the
reader finds a container's rows, skips what is below a row, and reads the `StateChanged` signals in order."""

import json

from test_atspi_tree_list import (
    LIST_ITEM,
    TREE,
    TREE_ITEM,
    Reader,
    in_order,
    named,
    with_state,
)

WINDOW = 23


class FakeBus:
    """Paths are strings; `shape` maps a path to `(role, name, states, attributes, children)`."""

    def __init__(self, shape):
        self.shape = shape

    def children(self, dest, path):
        if path == "/root":
            return [("app", "/app")]
        return [("app", c) for c in self.shape[path][4]]

    def role(self, dest, path):
        return self.shape[path][0]

    def name(self, dest, path):
        return self.shape[path][1]

    def states(self, dest, path):
        return set(self.shape[path][2])

    def attributes(self, dest, path):
        return dict(self.shape[path][3])


SHAPE = {
    "/app": (75, "atspi", [], {}, ["/win"]),
    "/win": (WINDOW, "atspi", [], {}, ["/tree", "/list"]),
    "/tree": (TREE, "Files", [], {}, ["/a", "/b"]),
    "/a": (TREE_ITEM, "Documents", [22, 12], {"posinset": "1"}, ["/a-part"]),
    "/a-part": (20, "part", [], {}, ["/a-nested"]),
    "/a-nested": (TREE_ITEM, "Nested in a row", [], {}, []),
    "/b": (TREE_ITEM, "Readme", [22, 23], {"posinset": "2"}, []),
    "/list": (98, "Files", [], {}, ["/x"]),
    "/x": (LIST_ITEM, "Apple", [], {}, []),
}


def reader():
    found = Reader(FakeBus(SHAPE))
    found.app = lambda: ("app", "/app")  # the registry root is not faked
    return found


def test_the_rows_of_a_container_are_the_nodes_of_the_role_below_it_and_nothing_below_a_row_is_read():
    r = reader()
    rows = r.rows(TREE_ITEM, within=(TREE, "Files"))
    assert named(rows) == ["Documents", "Readme"]  # "Nested in a row" is below a row: not walked
    assert [x.attrs["posinset"] for x in rows] == ["1", "2"]
    assert with_state(rows, 12) == ["Documents"] and with_state(rows, 23) == ["Readme"]
    assert named(r.rows(LIST_ITEM, within=(TREE, "Files"))) == [] and named(r.rows(LIST_ITEM)) == ["Apple"]
    assert r.rows(TREE_ITEM, within=(TREE, "Nowhere")) == []


def test_a_depth_tells_a_group_wrapper_from_a_direct_child():
    r = reader()
    assert {x.depth for x in r.rows(TREE_ITEM, within=(TREE, "Files"))} == {3} and r.depth_of(TREE, "Files") == 2


def test_the_signals_are_read_by_name_and_the_alias_wins():
    r = reader()
    r.rows(TREE_ITEM)

    def line(path, state, on):
        return json.dumps({"path": path, "payload": {"data": [state, on, 0]}})

    r.alias["/b"] = "field"
    got = r.events([line("/a", "focused", 1), "not json", line("/b", "selected", 0), line("/zzzzzzzz9", "focused", 1)])
    assert got == [("Documents", "focused", 1), ("field", "selected", 0), ("zzzzzzz9"[-8:], "focused", 1)]


def test_groups_must_come_in_order_but_the_two_sides_of_one_move_may_swap():
    events = [("a", "focused", 0), ("b", "focused", 1), ("b", "focused", 0), ("c", "focused", 1)]
    assert in_order(events, [{("b", "focused", 1), ("a", "focused", 0)}, {("c", "focused", 1), ("b", "focused", 0)}])
    assert not in_order(events, [{("c", "focused", 1)}, {("a", "focused", 0)}])
    assert not in_order(events, [{("x", "focused", 1)}])
