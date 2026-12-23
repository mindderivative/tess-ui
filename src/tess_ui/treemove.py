"""The rules of moving a Tree Table row to another parent (`TreeTable { Movable: true }`): no window, no clock. The pointer drag (`treedrag`) and the keys (`datatable.act`) both ask here.

They read the flat records of `treetable.rows_of`: each row's `tree` (level, branch, open, parent, pos_in_set, set_size, loading), its `value` and the node's own `disabled`, `movable` and `accepts_children`
(a record is its node less `children`). `places` is `{value: place in the records}`. So finding a target costs the depth of a row, not the number of nodes; only the event (`event_of`, once, at the drop) reads the
nodes themselves, along one path.

A target is a `Place` (the new parent and the index among its children, `APPEND` when the end of a list not counted here), `NOOP` (it would not move the row, so nothing is shown) or `REFUSED` (not allowed there).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Optional, Sequence, Union

__all__ = ["APPEND", "NOOP", "REFUSED", "MoveEvent", "Place", "accepts", "can_pick", "event_of", "find", "gap_target", "into_target", "key_target", "landed", "pointer_target", "zone"]


class _Sentinel:
    __slots__ = ("name",)

    def __init__(self, name: str) -> None:
        self.name = name

    def __repr__(self) -> str:
        return self.name


APPEND: Any = _Sentinel("APPEND")  # the end of the new parent's children, counted at the drop
NOOP: Any = _Sentinel("NOOP")
REFUSED: Any = _Sentinel("REFUSED")


@dataclass(frozen=True)
class Place:
    """Where a row would go. `parent` is the new parent's value (`None`: the top level), `index` the place among its children once the row is taken out (`None`: the app chooses; `APPEND`: the end),
    `position` what was aimed at (`before`, `after` or `into`), `level` the level the row would have, `gap` the gap between rows the line is drawn at (-1: none) and `target` the row an `into` outlines (-1: none)."""

    parent: Any
    index: Any
    position: str
    level: int = 0
    gap: int = -1
    target: int = -1


Target = Union[Place, _Sentinel]


def _meta(row: Mapping[str, Any]) -> Mapping[str, Any]:
    return row["tree"]


def can_pick(row: Mapping[str, Any]) -> bool:
    """Whether a row may be picked up or moved: not disabled and not `movable: false`."""
    return not row.get("disabled") and row.get("movable", True) is not False


def accepts(row: Mapping[str, Any]) -> bool:
    """Whether rows may be moved into a row: not disabled, not loading, and `accepts_children`, which left out is whether it is a branch."""
    if row.get("disabled") or _meta(row).get("loading"):
        return False
    said = row.get("accepts_children")
    return bool(_meta(row).get("branch")) if said is None else bool(said)


def _inside(rows: Sequence[Mapping[str, Any]], places: Mapping[Any, int], value: Any, source: Any) -> bool:
    """Whether `value` is `source` or anything under it: the parent chain of `value` is walked (the depth, not the size of the subtree)."""
    seen = 0
    while value is not None and seen <= len(rows):
        if value == source:
            return True
        found = places.get(value)
        value = None if found is None else _meta(rows[found]).get("parent")
        seen += 1
    return False


def _parent_takes(rows: Sequence[Mapping[str, Any]], places: Mapping[Any, int], source: Any, parent: Any) -> bool:
    """Whether `source` may have `parent`: never inside itself; its own parent always (a move among siblings); another one only when it accepts."""
    if _inside(rows, places, parent, source):
        return False
    if parent is None or parent == _meta(rows[places[source]]).get("parent"):
        return True
    found = places.get(parent)
    return found is not None and accepts(rows[found])


def _finish(rows: Sequence[Mapping[str, Any]], places: Mapping[Any, int], source: Any, place: Place, sorted_: bool) -> Target:
    """A place as it may be used: refused, a no-op, or (when the table is sorted) offered only for `into` and the top level, with no index."""
    if not _parent_takes(rows, places, source, place.parent):
        return REFUSED
    meta = _meta(rows[places[source]])
    same = place.parent == meta.get("parent")
    if sorted_:
        if place.position != "into" and place.parent is not None:
            return REFUSED
        if same:
            return NOOP  # the order of siblings is the sort's
        return Place(place.parent, None, place.position, place.level, place.gap, place.target)
    if same and (place.index == meta["pos_in_set"] - 1 or (place.index is APPEND and meta["pos_in_set"] == meta["set_size"])):
        return NOOP
    return place


def _index_before(rows: Sequence[Mapping[str, Any]], places: Mapping[Any, int], source: Any, sibling: int, after: bool) -> int:
    """The index, with `source` taken out, of the place before (or after) the sibling row at `sibling`."""
    here, there = _meta(rows[places[source]]), _meta(rows[sibling])
    index = there["pos_in_set"] - 1 + (1 if after else 0)
    if here.get("parent") == there.get("parent") and here["pos_in_set"] < there["pos_in_set"] + (1 if after else 0):
        index -= 1
    return index


def into_target(rows: Sequence[Mapping[str, Any]], places: Mapping[Any, int], source: Any, row: int, sorted_: bool = False) -> Target:
    """Into the row at `row`, at the end of its children."""
    held = rows[row]
    if _inside(rows, places, held["value"], source) or not accepts(held):
        return REFUSED
    return _finish(rows, places, source, Place(held["value"], APPEND, "into", _meta(held)["level"] + 1, target=row), sorted_)


def gap_target(rows: Sequence[Mapping[str, Any]], places: Mapping[Any, int], source: Any, gap: int, pick: Optional[int] = None, top: bool = False, sorted_: bool = False) -> Target:
    """The place of the gap before the row `gap` (`len(rows)`: after the last). The gap after the last row of a subtree is several places: `pick` is the level the pointer asks for (none: the deepest), never
    above the level of the row below the gap. `top`: the pointer aimed at the top part of the row below the gap, else at the bottom part of the row above it (which only changes `position`)."""
    if not rows:
        return Place(None, 0, "before", 0, 0)
    above, below = (rows[gap - 1] if gap > 0 else None), (rows[gap] if gap < len(rows) else None)
    low = _meta(below)["level"] if below is not None else 0
    high = max(low, _meta(above)["level"] if above is not None else 0)
    level = high if pick is None else min(max(pick, low), high)
    if below is not None and level == low:
        sibling, after = gap, False
    else:
        assert above is not None
        sibling = gap - 1
        while _meta(rows[sibling])["level"] > level:
            found = places.get(_meta(rows[sibling])["parent"])
            if found is None:
                return REFUSED
            sibling = found
        after = True
    meta = _meta(rows[sibling])
    parent = meta.get("parent")
    if _inside(rows, places, parent, source):
        return REFUSED
    if rows[sibling]["value"] == source:
        return NOOP
    if not after and (top or above is None):
        position = "before"
    else:
        position = "into" if above is not None and level > _meta(above)["level"] else "after"
    index = _index_before(rows, places, source, sibling, after)
    return _finish(rows, places, source, Place(parent, index, position, level, gap), sorted_)


def zone(into: bool, fraction: float) -> str:
    """The part of a row a pointer is in, `fraction` from its top (0 to 1): a row that accepts children has `before` (the top quarter), `into` (the middle half) and `after`; another only two halves."""
    if into:
        return "before" if fraction < 0.25 else ("into" if fraction < 0.75 else "after")
    return "before" if fraction < 0.5 else "after"


def pointer_target(rows: Sequence[Mapping[str, Any]], places: Mapping[Any, int], source: Any, y: float, row_height: float, pick: Optional[int] = None, sorted_: bool = False) -> Target:
    """The target under a pointer `y` dp below the top of the first row (the scroll added by the caller), found by arithmetic, so rows that are not built are found too. Below the last row is the gap after it."""
    total = len(rows)
    if not total or row_height <= 0 or source not in places:
        return NOOP
    row = int(y // row_height)
    if row >= total:
        return gap_target(rows, places, source, total, pick, False, sorted_)
    if row < 0:
        return gap_target(rows, places, source, 0, pick, True, sorted_)
    held = rows[row]
    part = zone(held["value"] != source and accepts(held), y / row_height - row)
    if part == "into":
        return into_target(rows, places, source, row, sorted_)
    return gap_target(rows, places, source, row if part == "before" else row + 1, pick, part == "before", sorted_)


def _sibling(rows: Sequence[Mapping[str, Any]], row: int, step: int) -> Optional[int]:
    """The place of the previous (`step` -1) or next (+1) sibling of the row at `row`: the rows of the subtrees between are passed over."""
    level, at = _meta(rows[row])["level"], row + step
    while 0 <= at < len(rows):
        here = _meta(rows[at])["level"]
        if here == level:
            return at
        if here < level:
            return None
        at += step
    return None


def key_target(rows: Sequence[Mapping[str, Any]], places: Mapping[Any, int], source: Any, key: str, sorted_: bool = False) -> Union[Target, str]:
    """Alt with the arrow `key` on the row of `source` (Left and Right already swapped in right to left, `step_key`): a `Place`, or the word for why there is nowhere to go (`first`, `last`, `no_way_in`,
    `top`, `fixed`, `refused`), or `NOOP` (Up and Down while the table is sorted)."""
    row = places.get(source)
    if row is None or key not in ("arrow_up", "arrow_down", "arrow_left", "arrow_right"):
        return NOOP
    if not can_pick(rows[row]):
        return "fixed"
    meta = _meta(rows[row])
    found: Target
    if key in ("arrow_up", "arrow_down"):
        if sorted_:
            return NOOP
        up = key == "arrow_up"
        other = _sibling(rows, row, -1 if up else 1)
        if other is None:
            return "first" if up else "last"
        found = _finish(rows, places, source, Place(meta.get("parent"), _index_before(rows, places, source, other, not up), "before" if up else "after", meta["level"]), sorted_)
    elif key == "arrow_right":
        other = _sibling(rows, row, -1)
        if other is None or not accepts(rows[other]):
            return "no_way_in"
        found = into_target(rows, places, source, other, sorted_)
    else:
        parent = places.get(meta.get("parent")) if meta.get("parent") is not None else None
        if parent is None:
            return "top"
        above = _meta(rows[parent])
        found = _finish(rows, places, source, Place(above.get("parent"), above["pos_in_set"], "into" if sorted_ else "after", above["level"]), sorted_)
    return "refused" if found is REFUSED else found


def find(nodes: Any, path: Sequence[Any]) -> Optional[Mapping[str, Any]]:
    """The node at the end of `path` (values from the top level down), or none."""
    listed, found = nodes, None
    for value in path:
        found = next((n for n in (listed or ()) if n.get("value") == value), None)
        if found is None:
            return None
        listed = found.get("children")
    return found


def _path(rows: Sequence[Mapping[str, Any]], places: Mapping[Any, int], value: Any) -> list[Any]:
    path: list[Any] = []
    while value is not None:
        path.append(value)
        value = _meta(rows[places[value]]).get("parent")
    return path[::-1]


class MoveEvent:
    """What `On_Move` is given (see the Tree tables guide). `refuse(text)` says why the app did not move the row; the table announces the text."""

    __slots__ = ("source", "source_path", "parent", "parent_path", "index", "from_parent", "from_index", "position", "reason", "refusal")

    def __init__(self, source: Any, source_path: list[Any], parent: Any, parent_path: list[Any], index: Optional[int], from_parent: Any, from_index: int, position: str, reason: str) -> None:
        self.source, self.source_path, self.parent, self.parent_path, self.index = source, source_path, parent, parent_path, index
        self.from_parent, self.from_index, self.position, self.reason = from_parent, from_index, position, reason
        self.refusal: Optional[str] = None

    def refuse(self, text: Any = "") -> None:
        self.refusal = str(text)


def event_of(nodes: Any, rows: Sequence[Mapping[str, Any]], places: Mapping[Any, int], source: Any, place: Place, reason: str) -> MoveEvent:
    """The event of moving `source` to `place`. The nodes are read only for an `APPEND` place: the number of children the new parent has (`None` for a lazy one not loaded)."""
    meta = _meta(rows[places[source]])
    parent_path = _path(rows, places, place.parent)
    index = place.index
    if index is APPEND:
        node = None if place.parent is None else find(nodes, parent_path) or {}
        children = list((nodes if node is None else node.get("children")) or ())
        index = None if node is not None and not children and node.get("lazy") else len(children) - (1 if meta.get("parent") == place.parent else 0)
    return MoveEvent(source, _path(rows, places, source), place.parent, parent_path, index, meta.get("parent"), meta["pos_in_set"] - 1, place.position, reason)


def landed(nodes: Any, event: MoveEvent) -> Optional[tuple[Optional[int], int]]:
    """After `On_Move`: `(position from 1, number of children)` when the node is now under `event.parent` (and, among its old siblings, at `event.index`), else none; `(None, 0)` when the event had no index, so its place is not said."""
    if event.parent is None:
        children = list(nodes or ())
    else:
        children = list((find(nodes, event.parent_path) or {}).get("children") or ())
    at = next((i for i, n in enumerate(children) if n.get("value") == event.source), None)
    if at is None or (event.parent == event.from_parent and event.index is not None and at != event.index):
        return None  # not there, or (among the same siblings, where it was before) still in its old place
    return (None, 0) if event.index is None else (at + 1, len(children))
