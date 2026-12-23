"""The rules of the Grid View (`views/GridView_View.tdl`): a collection of tiles (icons, pictures, cards) that wraps to the width it has, built only where it shows.

It is not a new model. The body is the engine's one-axis virtual list, of ROWS of tiles: the number of tiles in a row comes from the width the view measures (`columns_of`), so a change of width remakes the rows, never the
tiles of a row that is not in view. The chosen items are the Data Table's (`datatable.Grid`, `datatable.click`: the rules of the Selection pattern, with the items as the rows) and the keys are those of its grid
(one Tab stop with a current item named by `active_descendant`), moving in two directions. The first half of this module is pure; `act` is what the view's handlers call and `wire` what runs after each build.
"""

from __future__ import annotations

import bisect
import math
import operator
from typing import Any, Iterable, Mapping, Optional

from tess_ui import datatable
from tess_ui.datatable import Grid, Outcome
from tess_ui.i18n import T

__all__ = ["ACTIONS", "HEADER", "OVERSCAN_ROWS", "Layout", "act", "caption_of", "columns_of", "label_of", "move", "rows_of", "tile_width", "wire"]

#: The built-in actions the view's handlers call (`act`).
ACTIONS = ("grid_key", "grid_click")
#: How many rows a virtual grid builds past each edge of the viewport.
OVERSCAN_ROWS = 3
#: The place a heading row carries in place of a tile's: the row `[(HEADER, text)]` is a heading, not tiles.
HEADER = -1
_KEEP = datatable._KEEP


def columns_of(width: Any, min_tile: Any, gap: Any, fixed: Any = 0) -> int:
    """How many tiles a row holds: `fixed` when it is given, else as many tiles of at least `min_tile` dp with `gap` between them as fit in `width` (at least one)."""
    if fixed:
        return max(1, int(fixed))
    tile, space = max(float(min_tile or 0), 1.0), max(float(gap or 0), 0.0)
    return max(1, int(math.floor((float(width or 0) + space) / (tile + space))))


def tile_width(width: Any, count: Any, gap: Any, min_tile: Any = 0) -> float:
    """How wide each tile of a row of `count` is: the room shared, the gaps taken out (`min_tile` before the view has measured its width)."""
    if not width:
        return float(min_tile or 0)
    return max(0.0, math.floor((float(width) - float(gap or 0) * (int(count) - 1)) / int(count)))


def label_of(item: Any) -> str:
    """The text of a tile: the `label` of its record."""
    return datatable.cell_text(item, "label")


def caption_of(item: Any) -> str:
    """The small text under a tile's label: the `caption` of its record, or nothing."""
    return datatable.cell_text(item, "caption")


_PAIRS: list[Any] = [None, [], []]  # the list, the pairs cut from it, the items as they were then
_ROWS: list[Any] = [None, 0, [], []]  # the list, the count, the rows, the items as they were then
_GROUPED: list[Any] = [None, 0, "", [], [], [], ([], [], [])]  # the list, the count, the field, the rows, the items as they were then, their fields as they were, the lines (`Layout`)


def _held(items: Any, was: list[Any]) -> bool:
    """Whether `items` still holds the very items `was` had (a list changed in place is not the list it was)."""
    return len(was) == len(items) and all(map(operator.is_, was, items))


def _pairs_of(items: Any, sized: bool) -> list[Any]:
    """The `(place, item)` pairs of `items`, remembered while it is the same list holding the same items."""
    if _PAIRS[0] is not items or not sized or not _held(items, _PAIRS[2]):
        listed = list(items) if isinstance(items, Iterable) and not isinstance(items, (str, bytes)) else []
        _PAIRS[:] = [items, list(enumerate(listed)), listed]
    return _PAIRS[1]


def group_of(item: Any, field: str) -> str:
    """The text of the group `item` is in: the text of its `field` (nothing when it has none, and then it is in no group)."""
    return datatable.cell_text(item, field)


def rows_of(items: Any, count: Any, group_by: Any = "") -> list[list[tuple[int, Any]]]:
    """The items in rows of `count`: each row a list of `(place, item)`. The `(place, item)` pairs are remembered while the list is the same one with the same items, and the rows while the count is too, as the
    view asks once for each use: a change of width that leaves the tiles in a row as they were does nothing, and one that changes them cuts the pairs again, not the items. An item replaced in place is seen.

    With `group_by` (a field name) the items are in groups, each run of items with the same text in that field one group: a group with a heading starts with a heading row `[(HEADER, text)]`, and its tiles
    are cut into rows of their own, so the last row of a group may be short. Items with no text in the field have no heading (the ones at the start of the list sit before the first). The places stay the
    items' places in the whole list. A field changed in place is seen too: the groups they were in are remembered and compared."""
    count = max(1, int(count or 1))
    sized = hasattr(items, "__len__")
    if group_by:
        return _grouped(items, count, str(group_by), sized)[3]
    if _ROWS[0] is not items or _ROWS[1] != count or not sized or not _held(items, _ROWS[3]):
        pairs = _pairs_of(items, sized)
        _ROWS[:] = [items, count, [pairs[start:start + count] for start in range(0, len(pairs), count)], _PAIRS[2]]
    return _ROWS[2]


def _raw_group(item: Any, field: str) -> Any:
    return item.get(field) if type(item) is dict else (item.get(field) if isinstance(item, Mapping) else None)


def _grouped(items: Any, count: int, field: str, sized: bool) -> list[Any]:
    """The remembered cut of `items` into groups of rows (`_GROUPED`): the rows, and for each row of tiles where it starts and ends and where it is in the rows. It is the same cut while the list is the
    same one holding the same items, and each item's field holds the value it held (so a field changed in place, which keeps the item, is seen), and the count and field are the same."""
    pairs = _pairs_of(items, sized)
    listed = _PAIRS[2]
    raw = [_raw_group(item, field) for item in listed]
    if _GROUPED[0] is items and sized and _GROUPED[1] == count and _GROUPED[2] == field and _GROUPED[5] == raw and _held(items, _GROUPED[4]):
        return _GROUPED
    groups = [datatable._text(value) for value in raw]
    rows: list[list[tuple[int, Any]]] = []
    start = 0
    while start < len(pairs):
        stop = start + 1
        while stop < len(pairs) and groups[stop] == groups[start]:
            stop += 1
        if groups[start]:
            rows.append([(HEADER, groups[start])])
        rows.extend(pairs[at:min(at + count, stop)] for at in range(start, stop, count))
        start = stop
    lines: tuple[list[int], list[int], list[int]] = ([], [], [])
    for at, row in enumerate(rows):
        if row[0][0] != HEADER:
            lines[0].append(row[0][0])
            lines[1].append(row[-1][0] + 1)
            lines[2].append(at)
    _GROUPED[:] = [items, count, field, rows, listed, raw, lines]
    return _GROUPED


class Layout:
    """Where the tiles are: which row of the list each is in, and the row of tiles it is in (what the arrows move by). Without groups it is plain arithmetic on the count (nothing is built for 100000 tiles);
    with groups it reads the cut `rows_of` made, where a heading row is a row of the list that no tile is in, and a row of tiles ends where its group does."""

    def __init__(self, total: int, count: int, lines: Optional[tuple[list[int], list[int], list[int]]] = None) -> None:
        self.total, self.count, self.grouped = total, max(1, count), lines is not None
        self.starts, self.ends, self.at = lines or ([], [], [])  # for each row of tiles: the place of its first tile, the place after its last, and where it is in the list

    @classmethod
    def of(cls, items: Any, count: int, group_by: Any = "") -> "Layout":
        total = len(items) if hasattr(items, "__len__") else 0
        return cls(total, count, _grouped(items, max(1, int(count or 1)), str(group_by), hasattr(items, "__len__"))[6] if group_by else None)

    def row_of(self, index: int) -> int:
        """The row of the list the tile at `index` is in (-1 for none)."""
        if index < 0 or index >= self.total:
            return -1
        return self.at[bisect.bisect_right(self.starts, index) - 1] if self.grouped else index // self.count

    def move(self, index: int, key: str, page: int = 1, ctrl: bool = False) -> int:
        """The place of the current tile after `key` (see `move`). The arrows go from tile to tile through the groups and never land on a heading; Up and Down keep the column and stop at the last tile of a row that is short;
        Home and End go to the ends of the row of tiles (with Ctrl, of the grid); a page is `page` rows of tiles."""
        if not self.grouped:
            return move(index, key, self.count, self.total, page, ctrl)
        if self.total <= 0:
            return -1
        last = self.total - 1
        if index < 0:
            return last if key == "end" and ctrl else (0 if key in ("arrow_down", "arrow_right", "page_down", "home", "end") else -1)
        line = bisect.bisect_right(self.starts, index) - 1
        column = index - self.starts[line]

        def across(to: int) -> int:
            to = max(0, min(to, len(self.starts) - 1))
            return min(self.starts[to] + column, self.ends[to] - 1)

        if key == "arrow_left":
            return max(index - 1, 0)
        if key == "arrow_right":
            return min(index + 1, last)
        if key == "arrow_up":
            return across(line - 1) if line > 0 else index
        if key == "arrow_down":
            return across(line + 1) if line < len(self.starts) - 1 else index
        if key == "home":
            return 0 if ctrl else self.starts[line]
        if key == "end":
            return last if ctrl else self.ends[line] - 1
        if key == "page_up":
            return across(line - page) if line > 0 else index
        if key == "page_down":
            return across(line + page) if line < len(self.starts) - 1 else index
        return index


def move(index: int, key: str, count: int, total: int, page: int = 1, ctrl: bool = False) -> int:
    """The place of the current item after `key` (the way the row runs already applied: Left is the previous item), in a grid of `total` items in rows of `count`; `page` is the rows a page key moves. The arrows
    never wrap past the ends; Down from a row above a shorter last row goes to the last item. From no item (-1) a key that moves forward goes to the first. Home and End go to the ends of the row (with Ctrl, of the grid)."""
    if total <= 0:
        return -1
    last = total - 1
    if index < 0:
        if key == "end" and ctrl:
            return last
        return 0 if key in ("arrow_down", "arrow_right", "page_down", "home", "end") else -1
    if key == "arrow_left":
        return max(index - 1, 0)
    if key == "arrow_right":
        return min(index + 1, last)
    if key == "arrow_up":
        return index - count if index - count >= 0 else index
    if key == "arrow_down":
        if index + count <= last:
            return index + count
        return last if index // count < last // count else index
    if key == "home":
        return 0 if ctrl else index - index % count
    if key == "end":
        return last if ctrl else min(index - index % count + count - 1, last)
    if key == "page_up":
        return max(index - page * count, index % count)
    if key == "page_down":
        target = index + page * count
        if target <= last:
            return target
        return last if index // count < last // count else index
    return index


# -- the view's side ------------------------------------------------------------------------------------------------------------

_read, _assign, _call = datatable._read, datatable._assign, datatable._call


def _state(scope: Any) -> tuple[Grid, Layout, float]:
    """The view's state in `scope`: the items as a `Grid` (one dummy column: an item is a row), where the tiles are (`Layout`), and the height of a row of the list."""
    items = _read(scope, "items") or []
    mode = str(_read(scope, "selection_mode", "NONE") or "NONE").upper()
    keys, pos = datatable._keys_of(items, _read(scope, "item_key", "id"))
    count = columns_of(_read(scope, "view_w", 0), _read(scope, "min_tile_width", 120), _read(scope, "gap", 8), _read(scope, "columns", 0))
    row_h = float(_read(scope, "tile_height", 120) or 0) + float(_read(scope, "gap", 8) or 0)
    g = Grid(keys, [{"kind": "data", "key": "", "x": 0.0, "width": 1.0, "index": 0}], mode, list(_read(scope, "selected") or []), _read(scope, "anchor"), int(_read(scope, "cur", -1)), 0,
             float(_read(scope, "body_h", 0.0) or 0.0), row_h, pos=pos)
    g.row = min(g.row, len(keys) - 1) if keys else -1
    return g, Layout.of(items, count, _read(scope, "group_by", "")), row_h


def _apply(view: Any, scope: Any, g: Grid, layout: Layout, row_h: float, out: Outcome, source: str) -> None:
    """Writes an `Outcome` into the view: the current item and the scroll that shows its row, the chosen items (told to the host and announced once, as in a table) and an activation."""
    _assign(scope, "cur", out.row)
    offset = float(_read(scope, "scroll_y", 0.0) or 0.0)
    new = datatable.scroll_y_for(layout.row_of(out.row), row_h, g.viewport, offset)
    if new != offset:
        _assign(scope, "scroll_y", new)
    if out.anchor is not _KEEP:
        _assign(scope, "anchor", out.anchor)
    if out.selected is not None and out.selected != g.selected:
        _assign(scope, "selected", out.selected)
        _call(scope, "on_selection_change", {"selection": out.selected, "count": len(out.selected), "reason": source, "detail": out.detail, "anchor": out.anchor if out.anchor is not _KEEP else g.anchor})
        total = len(out.selected)
        name = view.timer_name(scope, "grid_told")
        _assign(scope, "told", "")  # a text that is the same as the last is not said again: clear it first
        view.timers.after(datatable.ANNOUNCE_MS, lambda: _assign(scope, "told", T("{count} selected", count=total)), name)
    if out.activate is not None:
        items = _read(scope, "items") or []
        if 0 <= out.activate < len(items):
            _call(scope, "on_activate", {"key": g.keys[out.activate], "index": out.activate, "item": items[out.activate]})


def _key(g: Grid, layout: Layout, key: str, ctrl: bool, shift: bool) -> Optional[Outcome]:
    """What the key `key` does: None for a key the grid does not use."""
    key = str(key).lower()
    total = len(g.keys)
    out = Outcome(g.row, 0)
    if key == "a" and ctrl:
        if g.mode == "MULTIPLE" and total:
            out.selected, out.detail = list(g.keys), "all"
        return out
    if key == "enter":
        out.activate = g.row if 0 <= g.row < total else None
        return out
    if key in ("space", " "):
        if g.mode != "NONE" and 0 <= g.row < total:
            k = g.keys[g.row]
            held = set(g.selected or [])
            out.selected, out.anchor = (g._ordered(held ^ {k}), k) if g.mode == "MULTIPLE" else ([k], k)
            out.detail = "toggle" if g.mode == "MULTIPLE" else "select"
        return out
    if key not in ("arrow_left", "arrow_right", "arrow_up", "arrow_down", "home", "end", "page_up", "page_down"):
        return None
    page = datatable.page_rows(g.viewport, g.row_height)
    out.row = layout.move(g.row, key, page, ctrl)
    if shift and g.mode == "MULTIPLE" and out.row >= 0:
        start = g._from(g.keys[out.row])
        out.selected, out.anchor, out.detail = g._span(start, g.keys[out.row]), start, "range"
    return out


def act(view: Any, scope: Any, kind: str, *args: Any) -> None:
    """The built-in actions of the view's handlers. `grid_key(key, ctrl, shift)`: a key at the grid. `grid_click(index, ctrl, shift)`: a press on the item at `index`; a second press on it within the double click
    time activates it."""
    g, layout, row_h = _state(scope)
    if kind == "grid_key":
        out = _key(g, layout, args[0], bool(args[1]), bool(args[2]))
        if out is not None:
            _apply(view, scope, g, layout, row_h, out, "keyboard")
    elif kind == "grid_click":
        index, ctrl, shift = int(args[0]), bool(args[1]), bool(args[2])
        out = datatable.click(g, index, 0, ctrl, shift)
        _apply(view, scope, g, layout, row_h, out, "pointer")
        if 0 <= index < len(g.keys):
            from tess_ui import tel  # a second press on the same item within the double click time

            if tel._press_twice(("grid-item", g.keys[index])):
                _apply(view, scope, g, layout, row_h, Outcome(index, 0, activate=index), "pointer")


def wire(view: Any) -> None:
    """After each build, for every Grid View in the view: the grid's `active_descendant` is the node of the tile with the keyboard focus (none while its row is not built)."""
    for inst in view.handle.composition.walk():
        if inst.id not in view._built.outer or not any(i.widget == "GridView" and i.part is None for i in inst.identities):
            continue
        grid = view._built.outer[inst.id]
        scope = inst.handlers["on_key"][1]
        items = _read(scope, "items") or []
        index = int(inst.state["cur"].get())
        target = None
        if 0 <= index < len(items):
            count = columns_of(_read(scope, "view_w", 0), _read(scope, "min_tile_width", 120), _read(scope, "gap", 8), _read(scope, "columns", 0))
            key = datatable.row_key_of(items[index], index, _read(scope, "item_key", "id"))
            row = Layout.of(items, count, _read(scope, "group_by", "")).row_of(index)
            target = view._built.nodes.get(f"{inst.id}.body.row[{row}].tile[{key}]")
        if grid.get("active_descendant") != target:
            grid.set(active_descendant=target)
