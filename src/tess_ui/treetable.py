"""The rules of the Tree Table view (`views/TreeTable_View.tdl`): a tree whose rows have columns. It is not a third model: the rows that show are the Tree's (`tel._tree_rows`: each open branch's children follow
it, nothing under a closed branch is visited) and they are drawn by the Data Table (`datatable`), which keeps its columns, sort, resize, selection, grid keys and virtual rows.

What this module adds is the flat records the table is given. A node is `{value, ...fields of the columns..., label, icon, children, lazy, loading}`; its record is the node less `children`, with the
`tree_column` field taken from `label` when the node has none, `icons[tree_column]` from `icon`, and `tree`: `{level, branch, open, parent, set_size, pos_in_set, loading}`. The key of a row is its `value`.
"""

from __future__ import annotations

import operator
from typing import Any, Callable, Mapping

__all__ = ["column_of", "rows_of", "to_load", "toggled"]


def column_of(columns: Any, tree_column: Any = "") -> str:
    """The key of the column that holds the tree (indent, chevron and icon): `tree_column`, else the key of the first column."""
    if tree_column:
        return str(tree_column)
    first = next((c for c in (columns or ()) if isinstance(c, Mapping)), None)
    return "" if first is None else str(first.get("key", 0))


class _Entry:
    """The rows of one list of sibling nodes and of everything open under them, made once and kept while nothing they were made from has changed."""

    __slots__ = ("src", "objs", "level", "parent", "column", "opened", "branches", "records", "kids", "snap", "shape")

    def __init__(self, src: Any, objs: tuple[Any, ...], level: int, parent: Any, column: str, opened: frozenset[Any]) -> None:
        self.src, self.objs, self.level, self.parent, self.column, self.opened = src, objs, level, parent, column, opened
        self.branches: frozenset[Any] = frozenset()  # the values of the branches whose open state these rows were made from: the ones in this list and in the open lists below it
        self.records: list[dict[str, Any]] = []
        self.kids: list[_Entry] = []
        self.snap: list[dict[str, Any]] = []  # a shallow copy of each node as it was, to see a node changed in place
        self.shape: tuple[bool, ...] = ()  # whether each node had children, which make it a branch


def _copy(node: Any) -> dict[str, Any]:
    """A shallow copy of a node, with its own copy of the `icons` mapping (the one value the records merge instead of sharing)."""
    held = dict(node)
    if isinstance(held.get("icons"), dict):
        held["icons"] = dict(held["icons"])
    return held


_EMPTY = _Entry((), (), 0, None, "", frozenset())


def _same(old: tuple[Any, ...], new: tuple[Any, ...]) -> bool:
    return len(old) == len(new) and all(map(operator.is_, old, new))


def _same_value(a: Any, b: Any) -> bool:
    return a is b or (type(a) is type(b) and a == b)


#: What makes the record of one row: `(node, column, level, parent, position, size, branch, open, siblings)`, where `siblings` is the values of the branches in the row's own list.
Record = Callable[[Any, str, int, Any, int, int, bool, bool, list[Any]], dict[str, Any]]


class RowsCache:
    """The rows of trees, remembered for each list of sibling nodes (`record` says what a row is). The Tree Table and the Tree each keep one.

    Only open branches are walked, so the work is the rows that show, not the nodes there are. The records of a list of sibling nodes (and of what is open under it) are remembered while the list, its nodes,
    its place (level and parent), the tree column and the open state of the branches it holds are the same: opening or closing one branch, or replacing one node and the lists above it, makes the rows of those
    lists again and reuses the rest. A node changed in place (or a list of children changed in place) is seen too: each remembered list keeps a copy of its nodes and is checked against it, which costs a pass
    over the rows that show; only a replaced node is cheaper, as the lists that did not change are not made again."""

    def __init__(self, record: Record) -> None:
        self.record = record
        self.cache: dict[int, _Entry] = {}  # id(a list of sibling nodes) -> its entry (the entry keeps the list, so the id is not reused)
        self.recent: list[_Entry] = []  # the entries of the last few trees asked for: what is kept
        self.kept = 0  # how many entries the last cleaning kept

    def rows(self, nodes: Any, expanded: Any, tree_column: Any) -> list[dict[str, Any]]:
        """The records of the rows that show, in order (a new list; the records are shared, so they are not to be changed)."""
        from tess_ui import tel  # the Tree's own rules for a branch (tel imports this module)

        column = str(tree_column or "")
        opened = frozenset(expanded or ())
        changed: dict[int, frozenset[Any]] = {}  # an older open state -> the branches whose state differs from now
        checked: dict[int, bool] = {}  # id(entry) -> whether it, and every list open under it, is as it was made
        record = self.record

        def intact(entry: _Entry) -> bool:
            known = checked.get(id(entry))
            if known is None:
                listed = list(entry.src)
                kids = [n.get("children") for n in listed]
                known = checked[id(entry)] = (
                    len(listed) == len(entry.snap)
                    and _same(entry.objs, (*listed, *kids))
                    and entry.shape == tuple(map(bool, kids))
                    and all(map(operator.eq, listed, entry.snap))
                    and all(map(intact, entry.kids))
                )
            return known

        def fresh(entry: _Entry, objs: tuple[Any, ...], level: int, parent: Any) -> bool:
            if entry.level != level or entry.column != column or not _same_value(entry.parent, parent) or not _same(entry.objs, objs) or not intact(entry):
                return False
            if entry.opened is opened:
                return True
            diff = changed.get(id(entry.opened))
            if diff is None:
                diff = changed[id(entry.opened)] = opened ^ entry.opened
            return diff.isdisjoint(entry.branches)

        def build(src: Any, level: int, parent: Any) -> _Entry:
            listed = list(src or ())
            if not listed:
                return _EMPTY
            objs = (*listed, *(n.get("children") for n in listed))
            cacheable = isinstance(src, (list, tuple))
            held = self.cache.get(id(src)) if cacheable else None
            if held is not None and held.src is src and fresh(held, objs, level, parent):
                return held
            entry = _Entry(src, objs, level, parent, column, opened)
            entry.snap = [_copy(n) for n in listed]
            entry.shape = tuple(bool(n.get("children")) for n in listed)
            size = len(listed)
            siblings = [n["value"] for n in listed if tel._is_branch(n)]
            branches = set(siblings)
            out: list[dict[str, Any]] = entry.records
            for position, node in enumerate(listed, 1):
                branch = tel._is_branch(node)
                is_open = branch and node["value"] in opened
                out.append(record(node, column, level, parent, position, size, branch, is_open, siblings))
                if is_open:
                    below = build(node.get("children") or [], level + 1, node["value"])
                    if below.records:
                        out.extend(below.records)
                        entry.kids.append(below)
                        branches |= below.branches
            entry.branches = frozenset(branches)
            if cacheable:
                self.cache[id(src)] = entry
            return entry

        root = build(nodes, 0, None)
        if root is not _EMPTY:
            if root in self.recent:
                self.recent.remove(root)
            self.recent.append(root)
            del self.recent[:-4]
            if len(self.cache) > 2 * self.kept + 64:
                self._clean()
        return list(root.records)

    def _clean(self) -> None:
        """Forgets the entries no recent tree reaches (the lists an edit replaced)."""
        live: dict[int, _Entry] = {}
        stack = list(self.recent)
        while stack:
            entry = stack.pop()
            if id(entry.src) not in live:
                live[id(entry.src)] = entry
                stack.extend(entry.kids)
        self.cache.clear()
        self.cache.update(live)
        self.kept = len(live)


def _table_record(node: Any, column: str, level: int, parent: Any, position: int, size: int, branch: bool, is_open: bool, siblings: list[Any]) -> dict[str, Any]:
    record = {k: v for k, v in node.items() if k != "children"}
    if column and column not in record:
        record[column] = node.get("label", "")
    icon = node.get("icon", "")
    if icon and column:
        record["icons"] = {**(record.get("icons") or {}), column: icon}
    record["tree"] = {"level": level, "branch": branch, "open": is_open, "parent": parent, "set_size": size, "pos_in_set": position, "loading": bool(node.get("loading", False))}
    return record


_TABLE = RowsCache(_table_record)


def rows_of(nodes: Any, expanded: Any, tree_column: Any) -> list[dict[str, Any]]:
    """The records of the rows that show, in order (see `RowsCache`)."""
    return _TABLE.rows(nodes, expanded, tree_column)


def toggled(expanded: Any, key: Any, opened: Any) -> list[Any]:
    """The open branches after the branch `key` was opened (`opened` true) or closed."""
    held = [v for v in (expanded or ()) if v != key]
    return held + [key] if opened else held


def to_load(nodes: Any, key: Any, opened: Any) -> list[Any]:
    """`[key]` when the branch `key` has just opened and is lazy (it has to be loaded), else nothing."""
    if not opened:
        return []
    from tess_ui import tel

    return [key] if key in tel._tree_to_load(nodes, [], [key]) else []
