"""The rules of the Grid View (`views/GridView_View.tdl`): a collection of tiles (icons, pictures, cards) that wraps to the width it has, built only where it shows.

It is not a new model. The body is the engine's one-axis virtual list, of ROWS of tiles: the number of tiles in a row comes from the width the view measures (`columns_of`), so a change of width remakes the rows, never the
tiles of a row that is not in view. The chosen items are the Data Table's (`datatable.Grid`, `datatable.click`: the rules of the Selection pattern, with the items as the rows) and the keys are those of its grid
(one Tab stop with a current item named by `active_descendant`), moving in two directions. The first half of this module is pure; `act` is what the view's handlers call and `wire` what runs after each build.
"""

from __future__ import annotations

import bisect
import math
import operator
from collections import OrderedDict
from typing import Any, Iterable, Mapping, NamedTuple, Optional

from tess_ui import datatable
from tess_ui.datatable import Grid, Outcome
from tess_ui.i18n import T
from tess_ui.reorder import announcement

__all__ = ["ACTIONS", "HEADER", "OVERSCAN_ROWS", "Drop", "Layout", "act", "caption_of", "columns_of", "drop_at", "gap_x", "label_of", "move", "pack", "reorder", "rows_of", "tile_at", "tile_span", "tile_width", "wire"]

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


def tile_width(width: Any, count: Any, gap: Any, min_tile: Any = 0, span: Any = 1) -> float:
    """How wide each tile of a row of `count` is: the room shared, the gaps taken out (`min_tile` before the view has measured its width). A tile of `span` cells (1 to `count`) is that many cells and the gaps between them."""
    space, span = float(gap or 0), max(1, min(int(span or 1), max(1, int(count))))
    one = float(min_tile or 0) if not width else max(0.0, math.floor((float(width) - space * (int(count) - 1)) / int(count)))
    return one * span + space * (span - 1)


def tile_span(item: Any, field: Any, count: Any = 1) -> int:
    """How many cells (columns) the tile of `item` covers: the whole number in its `field`, from 1 to `count`. A record with no such field, no field named, or a value that is not a number covers 1; a number below 1 is 1 and one above `count` is `count`."""
    if not field:
        return 1
    value = item.get(field) if isinstance(item, Mapping) else None
    try:
        span = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError, OverflowError):
        return 1
    return max(1, min(span, max(1, int(count or 1))))


def pack(spans: Iterable[Any], count: Any) -> tuple[list[int], list[int]]:
    """Packs tiles of the given `spans` into rows of `count` cells, in order and no other: a tile goes in the row that is open if it fits in what is left of it, else it starts the next row and the cells that were left stay empty
    (a tile is never put ahead of one before it). A span is clamped to 1 to `count`. Returns `(ends, cols)`: `ends[k]` is the place after the last tile of row `k` and `cols[i]` the cell tile `i` starts at."""
    count = max(1, int(count or 1))
    ends: list[int] = []
    cols: list[int] = []
    used = 0
    for at, span in enumerate(spans):
        span = max(1, min(int(span), count))
        if used and used + span > count:
            ends.append(at)
            used = 0
        cols.append(used)
        used += span
    if cols:
        ends.append(len(cols))
    return ends, cols


def label_of(item: Any) -> str:
    """The text of a tile: the `label` of its record."""
    return datatable.cell_text(item, "label")


def caption_of(item: Any) -> str:
    """The small text under a tile's label: the `caption` of its record, or nothing."""
    return datatable.cell_text(item, "caption")


class _Held:
    """What is remembered of one list of items: the items as they were then (`listed`), the `(place, item)` pairs cut from it, and what was made from the pairs: the rows by count, and the groups by count and field."""

    __slots__ = ("items", "listed", "pairs", "rows", "grouped")

    def __init__(self, items: Any, listed: list[Any]) -> None:
        self.items, self.listed, self.pairs = items, listed, list(enumerate(listed))
        self.rows: dict[int, list[list[tuple[int, Any]]]] = {}
        self.grouped: dict[tuple[int, str, str], list[Any]] = {}  # (count, field, span field) -> [the rows, the items' fields as they were, the lines (`Layout`), the spans as they were]


_HELD: "OrderedDict[int, _Held]" = OrderedDict()  # id(items) -> what is remembered of it (the entry keeps the list, so the id is not reused); the last `datatable.KEPT` lists, so grids side by side do not push each other out


def _held(items: Any, was: list[Any]) -> bool:
    """Whether `items` still holds the very items `was` had (a list changed in place is not the list it was)."""
    return len(was) == len(items) and all(map(operator.is_, was, items))


def _held_of(items: Any, sized: bool) -> _Held:
    """What is remembered of `items`, while it is the same list holding the same items (made again, with nothing made from it, when not)."""
    entry = _HELD.get(id(items)) if sized else None
    if entry is not None and entry.items is items and _held(items, entry.listed):
        _HELD.move_to_end(id(items))
        return entry
    entry = _Held(items, list(items) if isinstance(items, Iterable) and not isinstance(items, (str, bytes)) else [])
    if sized:
        datatable.remember(_HELD, id(items), entry)
    return entry


def group_of(item: Any, field: str) -> str:
    """The text of the group `item` is in: the text of its `field` (nothing when it has none, and then it is in no group)."""
    return datatable.cell_text(item, field)


def rows_of(items: Any, count: Any, group_by: Any = "", span_field: Any = "") -> list[list[tuple[int, Any]]]:
    """The items in rows of `count`: each row a list of `(place, item)`. The `(place, item)` pairs are remembered while the list is the same one with the same items, and the rows while the count is too, as the
    view asks once for each use: a change of width that leaves the tiles in a row as they were does nothing, and one that changes them cuts the pairs again, not the items. An item replaced in place is seen.
    The last few lists asked for are remembered each (`datatable.KEPT`), so views side by side do not make each other's rows again.

    With `group_by` (a field name) the items are in groups, each run of items with the same text in that field one group: a group with a heading starts with a heading row `[(HEADER, text)]`, and its tiles
    are cut into rows of their own, so the last row of a group may be short. Items with no text in the field have no heading (the ones at the start of the list sit before the first). The places stay the
    items' places in the whole list. A field changed in place is seen too: the groups they were in are remembered and compared.

    With `span_field` (a field name) a tile may cover several cells of a row (`tile_span`) and the rows are packed in order (`pack`): a tile that does not fit what is left of its row starts the next, so a row may be short
    of `count` cells, and a row of tiles never holds more than `count`. A span changed in place is seen as a group is: the spans as they were are remembered and compared. With no `span_field` nothing here is done."""
    count = max(1, int(count or 1))
    sized = hasattr(items, "__len__")
    if group_by or span_field:
        return _grouped(items, count, str(group_by or ""), sized, str(span_field or ""))[0]
    entry = _held_of(items, sized)
    rows = entry.rows.get(count)
    if rows is None:
        pairs = entry.pairs
        if len(entry.rows) >= KEPT_COUNTS:
            entry.rows.clear()
        rows = entry.rows[count] = [pairs[start:start + count] for start in range(0, len(pairs), count)]
    return rows


def _raw_group(item: Any, field: str) -> Any:
    return item.get(field) if type(item) is dict else (item.get(field) if isinstance(item, Mapping) else None)


KEPT_COUNTS = 4  # how many counts (or counts and fields) are remembered for one list


def _grouped(items: Any, count: int, field: str, sized: bool, span_field: str = "") -> list[Any]:
    """The remembered cut of `items` into groups of rows: `[the rows, each item's field as it was, the lines, the spans as they were]`, and for each row of tiles where it starts and ends and where it is in the rows (and with spans the
    cell each tile starts at and its span). It is the same cut while the list is the same one holding the same items, and each item's field and span hold the value they held (so a field changed in place, which keeps the item, is
    seen), and the count, field and span field are the same. With no `field` the whole list is one group with no heading."""
    entry = _held_of(items, sized)
    pairs, listed = entry.pairs, entry.listed
    raw = [_raw_group(item, field) for item in listed] if field else None
    spans = [tile_span(item, span_field, count) for item in listed] if span_field else None
    cut = entry.grouped.get((count, field, span_field))
    if cut is not None and cut[1] == raw and cut[3] == spans:
        return cut
    groups = [datatable._text(value) for value in raw] if raw is not None else [""] * len(pairs)
    rows: list[list[tuple[int, Any]]] = []
    lines: tuple[list[int], ...] = ([], [], [], [], []) + (([0] * len(pairs), spans) if spans is not None else ())  # for each row of tiles: where it starts and stops, where it is in the rows, and where its group starts and stops; with spans, each tile's first cell and span
    start = 0
    while start < len(pairs):
        stop = start + 1
        while stop < len(pairs) and groups[stop] == groups[start]:
            stop += 1
        if groups[start]:
            rows.append([(HEADER, groups[start])])
        if spans is not None:
            ends, cols = pack(spans[start:stop], count)
            lines[5][start:stop] = cols
            cuts = [(start + at, start + end) for at, end in zip([0] + ends[:-1], ends)]
        else:
            cuts = [(at, min(at + count, stop)) for at in range(start, stop, count)]
        for at, end in cuts:
            lines[0].append(at)
            lines[1].append(end)
            lines[2].append(len(rows))
            lines[3].append(start)
            lines[4].append(stop)
            rows.append(pairs[at:end])
        start = stop
    if len(entry.grouped) >= KEPT_COUNTS:
        entry.grouped.clear()
    cut = entry.grouped[(count, field, span_field)] = [rows, raw, lines, spans]
    return cut


class Layout:
    """Where the tiles are: which row of the list each is in, and the row of tiles it is in (what the arrows move by). Without groups it is plain arithmetic on the count (nothing is built for 100000 tiles);
    with groups it reads the cut `rows_of` made, where a heading row is a row of the list that no tile is in, and a row of tiles ends where its group does. With spans the cut also says the cell each tile starts at
    (`cells`) and how many it covers (`widths`), and Up and Down, the drop and the tile under a point go by cells, not by the number of tiles before; without them (`cells` is None) all of that is the arithmetic it was."""

    def __init__(self, total: int, count: int, lines: Optional[tuple[list[int], ...]] = None) -> None:
        self.total, self.count, self.grouped = total, max(1, count), lines is not None
        self.starts, self.ends, self.at, self.group_starts, self.group_ends = (lines[:5] if lines else ([], [], [], [], []))  # for each row of tiles: the place of its first tile, the place after its last, where it is in the list, and where its group starts and stops
        self.cells: Optional[list[int]] = lines[5] if lines is not None and len(lines) > 6 else None  # with spans: for each tile, the cell (column, from the start edge) it starts at
        self.widths: list[int] = lines[6] if lines is not None and len(lines) > 6 else []  # and how many cells it covers

    @classmethod
    def of(cls, items: Any, count: int, group_by: Any = "", span_field: Any = "") -> "Layout":
        total = len(items) if hasattr(items, "__len__") else 0
        return cls(total, count, _grouped(items, max(1, int(count or 1)), str(group_by or ""), hasattr(items, "__len__"), str(span_field or ""))[2] if group_by or span_field else None)

    def row_of(self, index: int) -> int:
        """The row of the list the tile at `index` is in (-1 for none)."""
        if index < 0 or index >= self.total:
            return -1
        return self.at[bisect.bisect_right(self.starts, index) - 1] if self.grouped else index // self.count

    @property
    def lines(self) -> int:
        """How many rows of tiles there are."""
        return len(self.starts) if self.grouped else -(-self.total // self.count)

    def bounds(self, line: int) -> tuple[int, int]:
        """The place of the first tile of row of tiles `line` and the place after its last."""
        if self.grouped:
            return self.starts[line], self.ends[line]
        return line * self.count, min(line * self.count + self.count, self.total)

    def line_row(self, line: int) -> int:
        """Where row of tiles `line` is in the list (a heading row is a row of the list that is no row of tiles)."""
        return self.at[line] if self.grouped else line

    def line_of(self, index: int) -> int:
        """The row of tiles the tile at `index` is in."""
        return bisect.bisect_right(self.starts, index) - 1 if self.grouped else index // self.count

    def line_at_row(self, row: int) -> int:
        """The row of tiles the row `row` of the list stands for: its own, the first of the group for a heading, the first or last for a row before or past the lists."""
        last = self.lines - 1
        return max(0, min(bisect.bisect_left(self.at, row) if self.grouped else row, last))

    def span_of(self, index: int) -> tuple[int, int]:
        """The places of the first tile of the group the tile at `index` is in and the one after its last (the whole list without groups)."""
        if not self.grouped:
            return 0, self.total
        line = self.line_of(index)
        return self.group_starts[line], self.group_ends[line]

    def slot_in(self, line: int, col: int) -> int:
        """The gap (the place of the tile after it) at column `col` of row of tiles `line`: the end of the row when `col` is past its last tile."""
        first, stop = self.bounds(line)
        return first + min(max(col, 0), stop - first)

    def place_of(self, slot: int, at_end: bool = False) -> tuple[int, int]:
        """The row of tiles and the column the gap `slot` is shown at: the start of the row of tiles its next tile is in, or with `at_end` (or at the end of the list) the end of the row before."""
        if self.total <= 0:
            return 0, 0
        line = self.line_of(slot - 1) if (at_end or slot >= self.total) and slot > 0 else self.line_of(min(slot, self.total - 1))
        return line, slot - self.bounds(line)[0]

    def cell_of(self, index: int) -> int:
        """The cell (column, counted from the start edge) the tile at `index` starts at."""
        return self.cells[index] if self.cells is not None else index - self.bounds(self.line_of(index))[0]

    def width_of(self, index: int) -> int:
        """How many cells the tile at `index` covers."""
        return self.widths[index] if self.cells is not None else 1

    def row_cells(self, line: int) -> int:
        """How many cells row of tiles `line` fills: its tiles' spans (a row that left a gap is shorter than `count`)."""
        first, stop = self.bounds(line)
        return self.cells[stop - 1] + self.widths[stop - 1] if self.cells is not None and stop > first else stop - first

    def gap_cell(self, line: int, col: int) -> int:
        """The cell the gap before tile `col` of row of tiles `line` is at (the end of the row when `col` is past its last tile)."""
        first, stop = self.bounds(line)
        if self.cells is None:
            return col
        return self.cells[first + col] if 0 <= col < stop - first else (self.row_cells(line) if col >= stop - first else 0)

    def slot_at(self, line: int, across: float, tile_w: float, gap: float) -> int:
        """The gap in row of tiles `line` the distance `across` (from the start edge) is nearest: the place of the first tile of the row plus the number of its tiles whose middle `across` is past."""
        first, stop = self.bounds(line)
        pitch = max(tile_w + gap, 1.0)
        if self.cells is None:
            return first + min(max(0, math.ceil((across - tile_w / 2) / pitch)), stop - first)
        slot = first
        for place in range(first, stop):
            if self.cells[place] * pitch + (self.widths[place] * pitch - gap) / 2 >= across:
                break
            slot = place + 1
        return slot

    def tile_in(self, line: int, across: float, tile_w: float, gap: float) -> Optional[int]:
        """The place of the tile of row of tiles `line` the distance `across` (from the start edge) is over: None for the room between tiles or past them."""
        first, stop = self.bounds(line)
        pitch = max(tile_w + gap, 1.0)
        if across < 0:
            return None
        if self.cells is None:
            col = int(math.floor(across / pitch))
            return None if col >= stop - first or across - col * pitch >= tile_w else first + col
        for place in range(first, stop):
            start = self.cells[place] * pitch
            if across < start:
                return None
            if across < start + self.widths[place] * pitch - gap:
                return place
        return None

    def _over(self, line: int, cell: int) -> int:
        """The tile of row of tiles `line` that holds `cell` (the first cell of the tile above or below, which is where the arrows keep their place); the row's last tile when the row is shorter and none does. The tiles of a row are
        one after another from cell 0, so a tile that covers `cell` is the only one that can be there."""
        for place in range(self.starts[line], self.ends[line]):
            if self.cells[place] <= cell < self.cells[place] + self.widths[place]:  # type: ignore[index]
                return place
        return self.ends[line] - 1

    def shift(self, index: int, key: str) -> Optional[int]:
        """Where the tile at `index` goes for Alt with `key` (a key as the row runs: Left is the previous place): one place for Left and Right, a whole row of tiles for Up and Down (the same column, or the
        last tile of a short last row). None where it would not move: at the ends, or past the group it is in (a tile never leaves its group)."""
        if not 0 <= index < self.total:
            return None
        if key == "arrow_left":
            to = index - 1
        elif key == "arrow_right":
            to = index + 1
        elif key in ("arrow_up", "arrow_down"):
            to = self.move(index, key)
        else:
            return None
        first, stop = self.span_of(index)
        return to if first <= to < stop and to != index else None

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
            if self.cells is not None:
                return self._over(to, self.cells[index])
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


class Drop(NamedTuple):
    """Where a tile dropped at a point goes: the gap `slot` (the place of the tile it comes before, `total` for the end of the list) and where to show it, the row of tiles `line` and the column `col` (0 the gap before the first tile)."""

    slot: int
    line: int
    col: int


def drop_at(layout: Layout, source: int, pos: tuple[float, float], body: tuple[float, float, float], offset: float, row_h: float, tile_w: float, gap: float, rtl: bool = False) -> Optional[Drop]:
    """The gap the pointer at `pos` (window coordinates) is nearest, for the tile at `source` being moved, in the grid's rows of the list. `body` is the left, top and width of the rows' viewport, `offset` how far
    they are scrolled, `row_h` the height of a row of the list and `tile_w` the width of a tile. The row is the one under the pointer's height (a heading row stands for the first row of tiles of its group; above the first and
    below the last, those rows), and the column counts the tiles whose middle the pointer is past, from the start edge (`rtl`: the right; a tile that spans cells is as wide as its cells and the gaps between them, `Layout.slot_at`). With groups a gap outside the group of `source` is the nearest end of that group.
    `drop_at(...).slot` goes to `drag.move_target` for the place the tile has afterwards. None for no tiles."""
    if layout.total <= 0 or row_h <= 0 or not 0 <= source < layout.total:
        return None
    left, top, width = body
    line = layout.line_at_row(int(math.floor((pos[1] - top + offset) / row_h)))
    across = left + width - pos[0] if rtl else pos[0] - left
    slot = layout.slot_at(line, across, tile_w, gap)
    first, stop = layout.span_of(source)
    if first <= slot <= stop:
        return Drop(slot, line, slot - layout.bounds(line)[0])
    slot = min(max(slot, first), stop)
    return Drop(slot, *layout.place_of(slot, at_end=slot == stop))


def tile_at(layout: Layout, pos: tuple[float, float], body: tuple[float, float, float], offset: float, row_h: float, tile_w: float, tile_h: float, gap: float, rtl: bool = False) -> Optional[int]:
    """The place of the tile under the pointer at `pos` (same arguments as `drop_at`, and the tile's height), None for a heading, the room between tiles or past them."""
    if layout.total <= 0 or row_h <= 0:
        return None
    left, top, width = body
    y = pos[1] - top + offset
    row = int(math.floor(y / row_h))
    line = layout.line_at_row(row)
    if y < 0 or layout.line_row(line) != row or y - row * row_h >= tile_h:
        return None
    across = left + width - pos[0] if rtl else pos[0] - left
    return layout.tile_in(line, across, tile_w, gap)


def gap_x(col: int, columns: int, left: float, width: float, tile_w: float, gap: float, rtl: bool = False) -> float:
    """Where the line that shows the gap before cell `col` of a row `columns` cells long is across (window coordinates): the middle of the gap between two tiles, the edge of the tile at either end of the row. Without spans a cell is a tile
    (`col` is the number of tiles before the gap, `columns` the tiles in the row); with them `Layout.gap_cell` and `Layout.row_cells` give the two."""
    run = col * (tile_w + gap) - (gap / 2 if 0 < col < columns else (gap if col >= columns > 0 else 0.0))
    return left + width - run if rtl else left + run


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
    return g, Layout.of(items, count, _read(scope, "group_by", ""), _read(scope, "span_field", "")), row_h


def _tell(view: Any, scope: Any, text: str) -> None:
    """Says `text` once through the grid's live region."""
    name = view.timer_name(scope, "grid_told")
    _assign(scope, "told", "")  # a text that is the same as the last is not said again: clear it first
    view.timers.after(datatable.ANNOUNCE_MS, lambda: _assign(scope, "told", text), name)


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
        _tell(view, scope, T("{count} selected", count=len(out.selected)))
    if out.activate is not None:
        items = _read(scope, "items") or []
        if 0 <= out.activate < len(items):
            _call(scope, "on_activate", {"key": g.keys[out.activate], "index": out.activate, "item": items[out.activate]})


def _first_index(items: Any, key: Any, field: Any) -> int:
    """The place of the tile with key `key` in `items` (-1 for none)."""
    for place, item in enumerate(items or []):
        if datatable.row_key_of(item, place, field) == key:
            return place
    return -1


def reorder(view: Any, scope: Any, source: int, to: int, reason: str) -> bool:
    """Tells the app (`On_Reorder`) that the tile at `source` goes to place `to` (the place it has once it is taken out and put back, `{from_index, to_index, reason}`), then says where it went: the
    live region hears `Moved to position N of M`, and if the app moved the tile (its list now has it at `to`) the current tile is that one and its row is shown. The grid never changes `items`. False, and no call,
    where nothing moves: not reorderable or disabled, no handler, a place out of the list, or `source` is `to`."""
    items = _read(scope, "items") or []
    total = len(items) if hasattr(items, "__len__") else 0
    if not _read(scope, "reorderable") or _read(scope, "disabled") or getattr(_read(scope, "on_reorder"), "handler", None) is None or source == to or not (0 <= source < total and 0 <= to < total):
        return False
    field = _read(scope, "item_key", "id")
    key = datatable.row_key_of(items[source], source, field)
    _call(scope, "on_reorder", {"from_index": source, "to_index": to, "reason": reason})
    _tell(view, scope, announcement(to + 1, total))
    now = _read(scope, "items") or []
    if 0 <= to < len(now) and datatable.row_key_of(now[to], to, field) == key:  # the app moved it: the current tile and the scroll follow it
        _assign(scope, "cur", to)
        count = columns_of(_read(scope, "view_w", 0), _read(scope, "min_tile_width", 120), _read(scope, "gap", 8), _read(scope, "columns", 0))
        row_h = float(_read(scope, "tile_height", 120) or 0) + float(_read(scope, "gap", 8) or 0)
        offset = float(_read(scope, "scroll_y", 0.0) or 0.0)
        new = datatable.scroll_y_for(Layout.of(now, count, _read(scope, "group_by", ""), _read(scope, "span_field", "")).row_of(to), row_h, float(_read(scope, "body_h", 0.0) or 0.0), offset)
        if new != offset:
            _assign(scope, "scroll_y", new)
    return True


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
        if len(args) > 3 and args[3] and not args[1] and not args[2] and _read(scope, "reorderable"):  # Alt with an arrow moves the current tile
            to = layout.shift(g.row, str(args[0]).lower())
            if to is not None:
                reorder(view, scope, g.row, to, "keyboard")
            return
        out = _key(g, layout, args[0], bool(args[1]), bool(args[2]))
        if out is not None:
            _apply(view, scope, g, layout, row_h, out, "keyboard")
    elif kind == "grid_click":
        index, ctrl, shift = int(args[0]), bool(args[1]), bool(args[2])
        if view.__dict__.pop("_grid_dragged", False):  # the release that ended a drag is not a press on a tile
            return
        out = datatable.click(g, index, 0, ctrl, shift)
        _apply(view, scope, g, layout, row_h, out, "pointer")
        if 0 <= index < len(g.keys):
            from tess_ui import tel  # a second press on the same item within the double click time

            if tel._press_twice(("grid-item", g.keys[index])):
                _apply(view, scope, g, layout, row_h, Outcome(index, 0, activate=index), "pointer")


def wire(view: Any) -> None:
    """After each build, for every Grid View in the view: the grid's `active_descendant` is the node of the tile with the keyboard focus (none while its row is not built), and the pointer of one that is `reorderable` is wired."""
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
            row = Layout.of(items, count, _read(scope, "group_by", ""), _read(scope, "span_field", "")).row_of(index)
            target = view._built.nodes.get(f"{inst.id}.body.row[{row}].tile[{key}]")
        if grid.get("active_descendant") != target:
            grid.set(active_descendant=target)
    from tess_ui import gridreorder  # the pointer of the grids that are `reorderable`

    gridreorder.wire(view)
