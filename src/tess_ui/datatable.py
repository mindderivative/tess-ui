"""The rules of the Data Table view (`views/DataTable_View.tdl`): the columns as drawn, the row keys, which rows are chosen, where the cell with the keyboard focus goes for each key, and what a
click, Enter or a drag of a column edge asks of the host.

Two halves. The first is pure: `columns_of`, `row_key_of`, `cell_text`, `Grid` and its `press`, `click`, `header` and `toggle_all`, which take the table's state as plain values and give back an
`Outcome` (where the cell focus goes, which rows are chosen, whether a sort, an activation or a resize is asked for). The second (`act`) is what the view's handlers call, through the built-in
actions `table_key`, `table_click`, `table_header` and `table_drag`: it reads the view's names (the rows, the columns, `selected`, the cell focus), asks the first half, and writes the outcome
back (the names, the scroll offsets, the announcements) and calls the handler params `on_sort`, `on_selection_change`, `on_activate` and `on_column_resize`.

The table holds no data of its own: `Rows` are the host's, in the order to show (sorting is the host's work), a row is chosen by its key (the `Row_Key` field of the row, else its place), and a
chosen row stays chosen when the rows change. The cell with the keyboard focus is state of the table (`cur_row`, from -1 for the header row, and `cur_col`); the grid is the one node that takes the
focus and says which cell it is on (`active_descendant`), so a cell that is not built (a virtual table builds the rows in view) can still be the current one.
"""

from __future__ import annotations

import math
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any, Callable, Iterable, Mapping, Optional

from tess_ui import tokens
from tess_ui.i18n import T
from tess_ui.reactive import Computed, Signal
from tess_ui.scrolling import offset_for_row

__all__ = ["ACTIONS", "ANNOUNCE_MS", "DEFAULT_WIDTH", "DIRECTIONS", "MODES", "OVERSCAN", "PAGE_MARGIN", "RESIZE_STEP", "SLOW_MS", "Grid", "Outcome", "cell_icon", "cell_text", "check_state", "col_at", "columns_of", "act", "chevron_hit", "lead_width", "level_of", "loading_of", "open_of", "pos_of", "size_of", "tree_meta",
           "measure_with", "page_rows", "press", "row_key_of", "row_name", "scroll_x_for", "scroll_y_for", "selected_set", "sort_cycle", "sort_said", "tip", "toggle_all", "total_width", "wire"]

DIRECTIONS = ("NONE", "ASCENDING", "DESCENDING")
MODES = ("NONE", "SINGLE", "MULTIPLE")
#: The width of a column that gives none, and what Ctrl+Left and Ctrl+Right change a column's width by (dp).
DEFAULT_WIDTH = 160.0
RESIZE_STEP = 8.0
#: A page key moves by the rows that fit in the viewport less this fraction of it.
PAGE_MARGIN = 0.10
#: How long a selection must rest before it is announced, and how many rows a virtual table builds past each edge of the viewport.
ANNOUNCE_MS = 300
#: How long a table must have been loading before its progress bar shows.
SLOW_MS = 200
OVERSCAN = 10
#: The built-in actions the view's handlers call (`act`).
ACTIONS = ("table_key", "table_click", "table_header", "table_drag")

_KEEP: Any = object()  # "leave the anchor as it is"


def level(density: Any) -> str:
    """The density level a view's `density` name stands for (`default` when there is none)."""
    return density if density in tokens.DENSITY_LEVELS else "default"


def _text(value: Any) -> str:
    return "" if value is None else str(value)


# -- columns and rows -----------------------------------------------------------------------------------------------------------

_COLUMNS: dict[tuple, tuple[Any, Any, list[dict[str, Any]]]] = {}


def columns_of(columns: Any, widths: Any, mode: Any, density: Any) -> list[dict[str, Any]]:
    """The columns as drawn, left to right: `{index, key, title, kind, width, min_width, align, sortable, resizable, flex, x}`. With `MULTIPLE` a checkbox column comes first (`kind` `check`, the width of the
    density's checkbox column). `columns` is the host's list of `{key, title, width, min_width, align, sortable, resizable}`; `widths` the widths the user has set (`{key: dp}`), which win over `width`.
    A column that gives no width is `DEFAULT_WIDTH` wide and, when it is the last one, `flex`: it takes the room the others leave. No column is narrower than its `min_width`; `x` is where it starts."""
    given: list[Any] = list(columns) if isinstance(columns, Iterable) and not isinstance(columns, (str, bytes, Mapping)) else []
    lv, widths = level(density), (widths if isinstance(widths, Mapping) else {})
    memo = (id(columns), id(widths), str(mode), lv)
    held = _COLUMNS.get(memo)
    if held is not None and held[0] is columns and held[1] is widths:
        return held[2]
    out: list[dict[str, Any]] = []
    x = 0.0
    if mode == "MULTIPLE":
        w = tokens.density_token(lv, "table_check_column")
        out.append({"index": 0, "key": "", "title": "", "kind": "check", "width": w, "min_width": w, "align": "START", "sortable": False, "resizable": False, "flex": False, "x": 0.0})
        x = w
    minimum = tokens.density_token(lv, "table_min_column")
    data = [c for c in given if isinstance(c, Mapping)]
    for n, column in enumerate(data):
        key = _text(column.get("key", n))
        given_min = column.get("min_width")
        floor = float(minimum if given_min is None else given_min)
        wide = widths.get(key, column.get("width"))
        width = max(floor, float(wide) if wide is not None else DEFAULT_WIDTH)
        align = _text(column.get("align")).upper()
        out.append({"index": len(out), "key": key, "title": _text(column.get("title", key)), "kind": "data", "width": width, "min_width": floor, "align": "END" if align == "END" else "START",
                    "sortable": bool(column.get("sortable", False)), "resizable": bool(column.get("resizable", False)), "flex": n == len(data) - 1 and wide is None, "x": x})
        x += width
    if len(_COLUMNS) >= 16:
        _COLUMNS.clear()
    _COLUMNS[memo] = (columns, widths, out)
    return out


def total_width(cols: list[dict[str, Any]]) -> float:
    """How wide the columns are together: the width the table is when the room is not more."""
    return float(sum(c["width"] for c in cols))


def row_key_of(row: Any, index: int, field: Any = "id") -> Any:
    """The key of `row`: its `field` (`Row_Key`), else its place in the list (a key must be text or a number: anything else is taken as its text)."""
    key = row.get(field) if (type(row) is dict or isinstance(row, Mapping)) and field else None  # a plain dict first: the check against the ABC costs more than the lookup
    if key is None:
        return index
    return key if isinstance(key, (str, int, float, bool)) else str(key)


def cell_text(row: Any, key: Any) -> str:
    """What the cell of `row` under the column `key` says: the field as text (nothing for a row that has none)."""
    return _text(row.get(key)) if isinstance(row, Mapping) else ""


def cell_icon(row: Any, key: Any) -> str:
    """The icon before the text of that cell: `row['icons'][key]`, else none."""
    icons = row.get("icons") if isinstance(row, Mapping) else None
    return _text(icons.get(key)) if isinstance(icons, Mapping) else ""


def row_name(row: Any, cols: list[dict[str, Any]]) -> str:
    """The name of a row for a screen reader: the text of its first column ("Select Report.pdf")."""
    first = next((c for c in cols if c["kind"] == "data"), None)
    return cell_text(row, first["key"]) if first is not None else ""


# -- a tree in the table (Tree Table): a row of `tree_column` carries `tree: {level, branch, open, parent, set_size, pos_in_set, loading}` --------------------------------

def tree_meta(row: Any) -> Optional[Mapping[str, Any]]:
    """The tree facts of a row (`level`, `branch`, `open`, `parent`, `set_size`, `pos_in_set`, `loading`), or none for a row of a plain table."""
    held = row.get("tree") if isinstance(row, Mapping) else None
    return held if isinstance(held, Mapping) else None


def lead_width(row: Any, key: Any, tree_column: Any, density: Any) -> float:
    """What comes before the text in the cell of the tree column: the indent of the row's level and the box of the chevron (nothing in another column or a plain row)."""
    meta = tree_meta(row) if tree_column and key == tree_column else None
    if meta is None:
        return 0.0
    lv = level(density)
    return tokens.density_token(lv, "tree_indent") * float(meta.get("level", 0)) + tokens.density_token(lv, "chevron_box")


def level_of(row: Any, tree_column: Any) -> Optional[int]:
    """What a screen reader hears as the row's level (from 1); none in a plain table."""
    meta = tree_meta(row) if tree_column else None
    return None if meta is None else int(meta.get("level", 0)) + 1


def open_of(row: Any, tree_column: Any) -> Optional[bool]:
    """Whether a branch row is expanded; none for a leaf and in a plain table (a leaf says nothing about it)."""
    meta = tree_meta(row) if tree_column else None
    return bool(meta.get("open")) if meta is not None and meta.get("branch") else None


def loading_of(row: Any, tree_column: Any) -> bool:
    """Whether a branch row's children are being loaded (a progress ring takes the chevron's place and the row is busy)."""
    meta = tree_meta(row) if tree_column else None
    return bool(meta is not None and meta.get("branch") and meta.get("loading"))


def size_of(row: Any, tree_column: Any, total: int) -> int:
    """How many siblings the row has (itself included) in a tree; the number of rows in a plain table."""
    meta = tree_meta(row) if tree_column else None
    return total if meta is None else int(meta.get("set_size", total))


def pos_of(row: Any, tree_column: Any, index: int) -> int:
    """The row's place among its siblings from 1 in a tree; its place in the list from 1 in a plain table."""
    meta = tree_meta(row) if tree_column else None
    return index + 1 if meta is None else int(meta.get("pos_in_set", index + 1))


def chevron_hit(x: Any, row: Any, col: dict[str, Any], tree_column: Any, density: Any) -> bool:
    """Whether a press at `x` dp from the left of a row is on the chevron of a branch: the box after the indent, in the tree column."""
    meta = tree_meta(row) if tree_column and col.get("key") == tree_column else None
    if x is None or meta is None or not meta.get("branch"):
        return False
    lv = level(density)
    left = col["x"] + tokens.density_token(lv, "row_padding_x") + tokens.density_token(lv, "tree_indent") * float(meta.get("level", 0))
    return left <= float(x) < left + tokens.density_token(lv, "chevron_box")


_SETS: list[Any] = [None, frozenset()]


def selected_set(selected: Any) -> frozenset:
    """The chosen keys as a set (the rows ask once each, so the last list is remembered)."""
    if _SETS[0] is not selected:
        _SETS[0] = selected
        _SETS[1] = frozenset(selected) if isinstance(selected, Iterable) and not isinstance(selected, (str, bytes)) else frozenset()
    return _SETS[1]


def check_state(rows: Any, field: Any, selected: Any) -> Optional[bool]:
    """The header checkbox: `True` when every row is chosen, `False` when none is, `None` (mixed) when some are."""
    chosen = selected_set(selected)
    if not chosen or not rows:
        return False
    count = sum(1 for i, row in enumerate(rows) if row_key_of(row, i, field) in chosen)
    return True if count == len(rows) else None if count else False


def sort_cycle(column: str, current: str, direction: str) -> tuple[str, str]:
    """The sort after a click on `column`: none, ascending, descending, none; another column starts at ascending."""
    if column != current or direction == "NONE":
        return column, "ASCENDING"
    return (column, "DESCENDING") if direction == "ASCENDING" else ("", "NONE")


def sort_said(cols: list[dict[str, Any]], column: str, direction: str) -> str:
    """The announcement of a sort the user made."""
    if direction == "NONE" or not column:
        return T("Not sorted")
    title = next((c["title"] for c in cols if c["key"] == column), column)
    return T("Sorted by {title}, ascending", title=title) if direction == "ASCENDING" else T("Sorted by {title}, descending", title=title)


# -- measuring ------------------------------------------------------------------------------------------------------------------

_window: Any = None
_measured: dict[tuple[str, float, float], float] = {}
#: Per character, in ems, when no window can measure a text.
ESTIMATE_EM = 0.55


def measure_with(window: Any) -> None:
    """Measures with `window` from now on (the fonts are the engine's, the same on every window)."""
    global _window
    if window is not _window:
        _window = window
        _measured.clear()


def forget_window(window: Any, instead: Any) -> None:
    """`window` has closed: it is not held for measuring any longer, `instead` measures."""
    if _window is window:
        measure_with(instead)


def _width(text: str, size: float, weight: float) -> float:
    key = (text, size, weight)
    held = _measured.get(key)
    if held is None:
        held = math.ceil(len(text) * size * ESTIMATE_EM)
        if _window is not None:
            try:
                held = math.ceil(_window.measure_text(text, font_family="Roboto", font_size=size, font_weight=weight)[0])
            except Exception:  # noqa: BLE001 - a window that is gone: the estimate stands
                pass
        if len(_measured) >= 4096:
            _measured.clear()
        _measured[key] = held
    return held


def tip(text: Any, room: Any, density: Any, header: bool = False, icon: bool = False) -> str:
    """The tooltip of a cell: its text when the text does not fit the cell (the width less the padding, the icon and, in a header, the sort indicator), else none."""
    text = _text(text)
    if not text:
        return ""
    lv = level(density)
    size = 13.0 if lv == "dense" else 14.0 if (lv == "compact" or header) else 16.0
    pad = 2 * tokens.density_token(lv, "row_padding_x")
    gap = tokens.density_token(lv, "icon_label_gap")
    if header:
        pad += tokens.density_token(lv, "table_sort_icon") + gap
    elif icon:
        pad += tokens.density_token(lv, "table_cell_icon") + gap
    return text if _width(text, size, 500.0 if header else 400.0) > float(room or 0) - pad else ""


# -- the grid -------------------------------------------------------------------------------------------------------------------


@dataclass
class Outcome:
    """What a key or a press did: where the cell focus is now, and what else the host is asked to do."""

    row: int
    col: int
    anchor: Any = _KEEP
    selected: Optional[list] = None  # the chosen keys when they changed
    detail: str = ""  # `select`, `toggle`, `range`, `all` or `clear` with `selected`
    sort: Optional[tuple[str, str]] = None  # the column and direction to sort by
    activate: Optional[int] = None  # the place of the row to activate
    resize: Optional[tuple[str, float]] = None  # the column and by how much to change its width (a key)
    toggle: Optional[tuple[int, bool]] = None  # the place of the branch row to open (true) or close (false)


@dataclass
class Grid:
    """The state a key or a press is read against. `row` is -1 on the header row; `col` counts the checkbox column; `viewport` is the height of the body."""

    keys: list
    cols: list[dict[str, Any]]
    mode: str = "NONE"
    selected: Optional[list] = None
    anchor: Any = None
    row: int = -1
    col: int = 0
    viewport: float = 0.0
    row_height: float = 40.0
    sort_column: str = ""
    sort_direction: str = "NONE"
    pos: Any = None  # key -> place, when the caller has it already
    rows: Any = None  # the records, read only for a tree (`tree_col`)
    tree_col: int = -1  # the place of the tree column in `cols`, -1 in a plain table

    def __post_init__(self) -> None:
        self.selected = list(self.selected or [])
        if self.pos is None:
            self.pos = {key: i for i, key in enumerate(self.keys)}

    def _ordered(self, chosen: Iterable[Any]) -> list:
        """`chosen` in the order of the rows; keys that no row has now keep their place after them."""
        held = set(chosen)
        return [k for k in self.keys if k in held] + [k for k in (self.selected or []) if k in held and k not in self.pos]

    def _span(self, a: Any, b: Any) -> list:
        i, j = self.pos[a], self.pos[b]
        return self.keys[min(i, j):max(i, j) + 1]

    def _from(self, key: Any) -> Any:
        """The anchor of a range that ends on `key`: the anchor, else the row with the cell focus, else `key`."""
        if self.anchor in self.pos:
            return self.anchor
        return self.keys[self.row] if 0 <= self.row < len(self.keys) else key


def page_rows(viewport: float, row_height: float) -> int:
    """The rows a page key moves: the viewport less 10 percent, in whole rows (at least one)."""
    return max(1, int(math.floor(viewport * (1.0 - PAGE_MARGIN) / row_height))) if row_height > 0 else 1


def _tree_arrow(g: Grid, key: str, row: int, out: Outcome) -> Optional[Outcome]:
    """The treegrid keys on the tree column's cell: Right opens a closed branch and, on an open one, goes to its first child; Left closes an open branch and, on a leaf or a closed branch below the top,
    goes to the parent row. None when the key does the ordinary thing (a move to the next or previous cell). `key` is already the key of the way the row runs (`step_key`)."""
    meta = tree_meta(g.rows[row])
    if meta is None:
        return None
    branch, is_open = bool(meta.get("branch")), bool(meta.get("open"))
    if key == "arrow_right":
        if branch and not is_open:
            out.toggle = (row, True)
            return out
        child = tree_meta(g.rows[row + 1]) if branch and row + 1 < len(g.keys) else None
        if child is not None and int(child.get("level", 0)) > int(meta.get("level", 0)):
            out.row = row + 1
            return out
        return None
    if branch and is_open:
        out.toggle = (row, False)
        return out
    parent = g.pos.get(meta.get("parent")) if meta.get("parent") is not None else None
    if parent is not None:
        out.row = parent
        return out
    return None


def toggle_all(g: Grid) -> Outcome:
    """The header checkbox: chooses every row, or clears them from the checked state (mixed chooses every row)."""
    held = set(g.selected or [])
    every = bool(g.keys) and all(k in held for k in g.keys)
    return Outcome(-1, g.col, selected=[] if every else list(g.keys), detail="clear" if every else "all")


def header(g: Grid, col: int) -> Outcome:
    """A press or Enter on the header cell `col`: it sorts a sortable column and toggles every row in the checkbox column, and never chooses a row."""
    col = min(max(col, 0), len(g.cols) - 1) if g.cols else 0
    cell = g.cols[col] if g.cols else None
    out = Outcome(-1, col)
    if cell is not None and cell["kind"] == "check":
        return toggle_all(_at(g, -1, col))
    if cell is not None and cell["sortable"]:
        out.sort = sort_cycle(cell["key"], g.sort_column, g.sort_direction)
    return out


def _at(g: Grid, row: int, col: int) -> Grid:
    g.row, g.col = row, col
    return g


def click(g: Grid, row: int, col: int, ctrl: bool = False, shift: bool = False) -> Outcome:
    """A press on the body row `row`, in the column `col`: the rules of the Selection pattern (a plain press chooses the row, Ctrl toggles it, Shift chooses the range from the anchor, Ctrl and Shift add the range);
    a press in the checkbox column toggles the row. `SINGLE` chooses the row; `NONE` chooses nothing."""
    out = Outcome(row, col)
    if not 0 <= row < len(g.keys) or g.mode == "NONE":
        return out
    key = g.keys[row]
    held = set(g.selected or [])
    if g.mode == "SINGLE":
        out.selected, out.anchor, out.detail = [key], key, "select"
    elif (g.cols[col]["kind"] == "check" if col < len(g.cols) else False) or (ctrl and not shift):
        out.selected, out.anchor, out.detail = g._ordered(held ^ {key}), key, "toggle"
    elif shift:
        start = g._from(key)
        span = g._span(start, key)
        out.selected, out.anchor, out.detail = g._ordered(held | set(span) if ctrl else span), start, "range"
    else:
        out.selected, out.anchor, out.detail = [key], key, "select"
    return out


def press(g: Grid, key: str, ctrl: bool = False, shift: bool = False) -> Optional[Outcome]:
    """What the key `key` does with the cell focus where `g` says it is: None for a key the table does not use. The arrows move one cell without wrapping, Home and End go to the ends of the row (with Ctrl, of
    the grid), a page key moves by `page_rows`, Enter sorts a header cell and activates a body row, Space chooses or toggles the row, Ctrl+A chooses every row, Shift with an arrow, Home, End or a page key chooses
    the range from the anchor (rows, never cells), and Ctrl+Left and Ctrl+Right on a header cell change its column's width by `RESIZE_STEP`."""
    key = str(key).lower()
    rows, cols = len(g.keys), len(g.cols)
    row, col = g.row, g.col
    out = Outcome(row, col)
    if rows and row >= rows:
        row = out.row = rows - 1
    last = rows - 1
    if key == "a" and ctrl:
        if g.mode != "MULTIPLE" or not rows:
            return out
        out.selected, out.detail = list(g.keys), "all"
        return out
    if key in ("arrow_left", "arrow_right") and ctrl and row == -1:
        cell = g.cols[col] if col < cols else None
        if cell is not None and cell["resizable"]:
            out.resize = (cell["key"], RESIZE_STEP if key == "arrow_right" else -RESIZE_STEP)
        return out
    step = page_rows(g.viewport, g.row_height)
    if g.tree_col >= 0 and key in ("arrow_left", "arrow_right") and not (ctrl or shift) and col == g.tree_col and 0 <= row < rows:
        moved = _tree_arrow(g, key, row, out)
        if moved is not None:
            return moved
    if key == "arrow_left":
        col = max(col - 1, 0)
    elif key == "arrow_right":
        col = min(col + 1, cols - 1)
    elif key == "arrow_up":
        row = max(row - 1, -1)
    elif key == "arrow_down":
        row = min(row + 1, last) if rows else -1
    elif key == "home":
        if shift:
            row = 0 if rows else row
        elif ctrl:
            row, col = -1, 0
        else:
            col = 0
    elif key == "end":
        if shift:
            row = last if rows else row
        elif ctrl:
            row, col = (last if rows else -1), cols - 1
        else:
            col = cols - 1
    elif key == "page_up":
        row = max(row - step, 0) if row >= 0 else -1
    elif key == "page_down":
        row = min(row + step, last) if rows else -1
    elif key == "enter":
        cell = g.cols[col] if col < cols else None
        if row == -1:
            if cell is None:
                return out
            return toggle_all(_at(g, -1, col)) if cell["kind"] == "check" else header(g, col)
        out.activate = row
        return out
    elif key in ("space", " "):
        if row == -1:
            cell = g.cols[col] if col < cols else None
            return toggle_all(_at(g, -1, col)) if cell is not None and cell["kind"] == "check" else out
        if g.mode == "NONE" or row >= rows:
            return out
        held, k = set(g.selected or []), g.keys[row]
        out.selected, out.anchor = (g._ordered(held ^ {k}), k) if g.mode == "MULTIPLE" else ([k], k)
        out.detail = "toggle" if g.mode == "MULTIPLE" else "select"
        return out
    else:
        return None
    out.row, out.col = row, col
    if shift and g.mode == "MULTIPLE" and row >= 0 and key in ("arrow_up", "arrow_down", "home", "end", "page_up", "page_down") and rows:
        start = g._from(g.keys[row])
        out.selected, out.anchor, out.detail = g._span(start, g.keys[row]), start, "range"
    return out


# -- scrolling ------------------------------------------------------------------------------------------------------------------


def scroll_y_for(row: int, row_height: float, viewport: float, offset: float) -> float:
    """The vertical offset that shows the whole of body row `row` with the least scroll (the header row never scrolls)."""
    return offset_for_row(row, row_height, viewport, offset)


def scroll_x_for(cols: list[dict[str, Any]], col: int, viewport: float, offset: float) -> float:
    """The horizontal offset that shows the whole of column `col` with the least scroll."""
    if not cols or viewport <= 0 or not 0 <= col < len(cols):
        return offset
    left, right = cols[col]["x"], cols[col]["x"] + cols[col]["width"]
    if right - left > viewport or left < offset:
        return left
    if right > offset + viewport:
        return right - viewport
    return offset


def col_at(cols: list[dict[str, Any]], x: Any, default: int = 0) -> int:
    """The column under `x` dp from the left of a row (the last one when past the end); `default` when there is no pointer."""
    if x is None or not cols:
        return default
    for c in cols:
        if x < c["x"] + c["width"]:
            return c["index"]
    return cols[-1]["index"]


# -- the view's side ------------------------------------------------------------------------------------------------------------

KEPT = 4  # how many lists a cache below keeps (the last asked for): two views on screen do not push each other out, and a view that is gone is let go of in time


def remember(cache: "OrderedDict[int, Any]", key: int, entry: Any) -> None:
    """Puts `entry` last in `cache` (an ordered dict, keyed by the `id` of a list the entry holds, so the id is not reused) and lets go of the oldest beyond `KEPT`."""
    cache[key] = entry
    cache.move_to_end(key)
    while len(cache) > KEPT:
        cache.popitem(last=False)


_KEYS: "OrderedDict[int, list[Any]]" = OrderedDict()  # id(rows) -> [rows, field, the key field of each row, the keys, their places]


def _unwrap(value: Any) -> Any:
    return value.get() if isinstance(value, (Signal, Computed)) else value


def _read(scope: Any, name: str, default: Any = None) -> Any:
    try:
        return _unwrap(scope.lookup(name))
    except KeyError:
        return default


def raw_field(rows: Any, field: Any) -> list[Any]:
    """The value of `field` in each of `rows` as `row_key_of` reads it (`None` for a row that is not a mapping or has none)."""
    try:
        return [row.get(field) for row in rows]  # the common case, rows that are dicts, in one pass
    except AttributeError:
        return [row.get(field) if isinstance(row, Mapping) else None for row in rows]


def _keys_of(rows: Any, field: Any) -> tuple[list, dict]:
    """The keys of every row and their places. They are remembered for the last few lists asked for (`KEPT`), each while it is the same list and the key field of each row has the value it had: the keys are a
    function of the length, the `field` and those values alone, so a row appended, removed, moved or replaced, or a key changed in place, is seen, and a row changed in any other field costs nothing. A list
    that is not a list or tuple (it cannot be read twice) is remembered as the object it is."""
    held = _KEYS.get(id(rows)) if rows else None
    if held is not None and held[0] is rows and held[1] == field and (held[2] is None or held[2] == raw_field(rows, field)):
        _KEYS.move_to_end(id(rows))
        return held[3], held[4]
    listed = rows or []
    keys = [row_key_of(row, i, field) for i, row in enumerate(listed)]
    places = {key: i for i, key in enumerate(keys)}
    if rows:
        remember(_KEYS, id(rows), [rows, field, raw_field(rows, field) if isinstance(rows, (list, tuple)) else None, keys, places])
    return keys, places


def _grid(scope: Any) -> tuple[Grid, list[dict[str, Any]]]:
    """The table's state in `scope`, as a `Grid`."""
    rows = _read(scope, "rows") or []
    mode = str(_read(scope, "selection_mode", "NONE") or "NONE").upper()
    lv = level(_read(scope, "density", ""))
    cols = columns_of(_read(scope, "columns"), _read(scope, "widths"), mode, lv)
    keys, pos = _keys_of(rows, _read(scope, "row_key", "id"))
    chosen = _read(scope, "selected") or []
    g = Grid(keys, cols, mode, list(chosen), _read(scope, "anchor"), int(_read(scope, "cur_row", -1)), int(_read(scope, "cur_col", 0)),
             float(_read(scope, "body_h", 0.0) or 0.0), tokens.density_token(lv, "row_height"), str(_read(scope, "sort_column", "") or ""), str(_read(scope, "sort_direction", "NONE") or "NONE"), pos)
    g.row, g.col = min(g.row, len(keys) - 1) if keys else -1, min(g.col, max(len(cols) - 1, 0))
    tree_column = _read(scope, "tree_column", "") or ""
    if tree_column:
        g.rows = rows
        g.tree_col = next((c["index"] for c in cols if c["kind"] == "data" and c["key"] == tree_column), -1)
    return g, cols


def _assign(scope: Any, name: str, value: Any) -> None:
    try:
        scope.assign(name, value)
    except KeyError:
        pass


def _call(scope: Any, handler: str, payload: Any) -> None:
    """Calls the handler param `handler` of the view with `payload` (a param the caller left out does nothing)."""
    try:
        scope.call_action(handler, [payload], {})
    except KeyError:
        pass


def _apply(view: Any, scope: Any, g: Grid, cols: list[dict[str, Any]], out: Outcome, source: str) -> None:
    """Writes an `Outcome` into the view and tells the host: the cell focus (and the scroll that shows it), the chosen rows, a sort, a resize and an activation."""
    _assign(scope, "cur_row", out.row)
    _assign(scope, "cur_col", out.col)
    offset_y = float(_read(scope, "scroll_y", 0.0) or 0.0)
    new_y = scroll_y_for(out.row, g.row_height, g.viewport, offset_y)
    if new_y != offset_y:
        _assign(scope, "scroll_y", new_y)
    offset_x = float(_read(scope, "scroll_x", 0.0) or 0.0)
    new_x = scroll_x_for(cols, out.col, float(_read(scope, "view_w", 0.0) or 0.0), offset_x)
    if new_x != offset_x:
        _assign(scope, "scroll_x", new_x)
    if out.anchor is not _KEEP:
        _assign(scope, "anchor", out.anchor)
    if out.selected is not None and out.selected != g.selected:
        _assign(scope, "selected", out.selected)
        _call(scope, "on_selection_change", {"selection": out.selected, "count": len(out.selected), "reason": source, "detail": out.detail, "anchor": out.anchor if out.anchor is not _KEEP else g.anchor})
        count = len(out.selected)
        name = view.timer_name(scope, "table_told")
        _assign(scope, "told", "")  # a text that is the same as the last is not said again: clear it first
        view.timers.after(ANNOUNCE_MS, lambda: _assign(scope, "told", T("{count} selected", count=count)), name)
    if out.sort is not None:
        column, direction = out.sort
        _assign(scope, "sort_column", column)
        _assign(scope, "sort_direction", direction)
        _assign(scope, "said", sort_said(cols, column, direction))
        _call(scope, "on_sort", {"column": column, "direction": direction})
    if out.resize is not None:
        key, delta = out.resize
        resize(scope, cols, key, next(c["width"] for c in cols if c["key"] == key) + delta, final=True)
    if out.toggle is not None:
        index, opened = out.toggle
        rows = _read(scope, "rows") or []
        if 0 <= index < len(rows):
            _call(scope, "on_toggle", {"key": g.keys[index], "open": opened, "index": index, "row": rows[index]})
    if out.activate is not None:
        _activate(scope, g, out.activate)


def _activate(scope: Any, g: Grid, index: int) -> None:
    rows = _read(scope, "rows") or []
    if 0 <= index < len(rows):
        _call(scope, "on_activate", {"key": g.keys[index], "index": index, "row": rows[index]})


def resize(scope: Any, cols: list[dict[str, Any]], key: str, width: float, final: bool) -> None:
    """Sets the width of the column `key` (not under its minimum) and, when `final`, tells the host once."""
    column = next((c for c in cols if c["key"] == key and c["kind"] == "data"), None)
    if column is None:
        return
    width = max(float(width), column["min_width"])
    widths = dict(_read(scope, "widths") or {})
    if widths.get(key) != width:
        widths[key] = width
        _assign(scope, "widths", widths)
    if final:
        _call(scope, "on_column_resize", {"column": key, "width": width})


def act(view: Any, scope: Any, kind: str, *args: Any) -> None:
    """The built-in actions of the view's handlers. `table_key(key, ctrl, shift[, alt])`: a key at the grid. `table_click(row, x, ctrl, shift)`: a press on body row `row` at `x` dp from the left of the row (none:
    from the keyboard or assistive technology). `table_header(col)`: a press on header cell `col`. `table_drag(phase, col, x)`: a drag of the edge of column `col`: `start`, `move` and `end`, `x` in the window."""
    g, cols = _grid(scope)
    if kind == "table_key":
        key, ctrl, shift = args[0], bool(args[1]), bool(args[2])
        alt = len(args) > 3 and bool(args[3])
        if alt and not (ctrl or shift) and g.row >= 0 and g.tree_col >= 0 and str(key).lower() in ("arrow_up", "arrow_down", "arrow_left", "arrow_right") and _read(scope, "movable"):
            from tess_ui import treedrag  # Alt with an arrow moves the row (`treedrag` imports this module)

            treedrag.key(view, scope, g.row, str(key).lower())
            return
        out = press(g, key, ctrl, shift)
        if out is not None:
            _apply(view, scope, g, cols, out, "keyboard")
    elif kind == "table_click":
        row, x, ctrl, shift = int(args[0]), args[1], bool(args[2]), bool(args[3])
        if view.__dict__.pop("_tree_dragged", False):  # the release that ended a drag is not a press on a row
            return
        col = col_at(cols, x, g.col)
        if g.tree_col >= 0 and 0 <= row < len(g.keys) and chevron_hit(x, g.rows[row], cols[g.tree_col], _read(scope, "tree_column", ""), _read(scope, "density", "")):
            meta = tree_meta(g.rows[row]) or {}
            _apply(view, scope, g, cols, Outcome(row, g.tree_col, toggle=(row, not meta.get("open"))), "pointer")  # a press on the chevron opens or closes and chooses nothing
            return
        out = click(g, row, col, ctrl, shift)
        _apply(view, scope, g, cols, out, "pointer")
        if x is not None and 0 <= row < len(g.keys):
            from tess_ui import tel  # a second press on the same row within the double click time

            if tel._press_twice(("table-row", g.keys[row])):
                _activate(scope, g, row)
    elif kind == "table_header":
        col = int(args[0])
        _apply(view, scope, g, cols, header(g, col), "pointer")
    elif kind == "table_drag":
        phase, col, x = args[0], int(args[1]), args[2]
        column = cols[col] if 0 <= col < len(cols) else None
        if column is None or not column["resizable"]:
            return
        if phase == "start":
            _assign(scope, "drag", {"key": column["key"], "x": float(x or 0.0), "width": column["width"]})
            _assign(scope, "cur_row", -1)
            _assign(scope, "cur_col", col)
            return
        held = _read(scope, "drag")
        if not held or held.get("key") != column["key"]:
            return
        resize(scope, cols, column["key"], held["width"] + float(x or 0.0) - held["x"], final=phase == "end")
        if phase == "end":
            _assign(scope, "drag", None)


def wire(view: Any) -> None:
    """After each build, for every Data Table in the view: the grid's `active_descendant` is the node of the cell with the keyboard focus (none while that row is not built), and the progress bar of a loading
    table is wanted 200 ms after `loading` went true (and not at all when it went false before). The pointer of a `movable` one, and of a `movable` Tree, is `treedrag`'s."""
    movable = False
    for inst in view.handle.composition.walk():
        if inst.id not in view._built.outer:
            continue
        widgets = {i.widget for i in inst.identities if i.part is None}
        if "Tree" in widgets and "on_key" in inst.handlers:
            movable = movable or bool(_read(inst.handlers["on_key"][1], "movable"))
        if "DataTable" not in widgets:
            continue
        grid = view._built.outer[inst.id]
        row, col = int(inst.state["cur_row"].get()), int(inst.state["cur_col"].get())
        scope = inst.handlers["on_key"][1]  # the scope the view's own names are read in
        movable = movable or bool(_read(scope, "movable"))
        rows = _read(scope, "rows") or []
        if row < 0:
            target = view._built.nodes.get(f"{inst.id}.hscroll.sheet.header.hcell[{col}]")
        elif row < len(rows):
            target = view._built.nodes.get(f"{inst.id}.hscroll.sheet.body_box.body.row[{row_key_of(rows[row], row, _read(scope, 'row_key', 'id'))}].cell[{col}]")
        else:
            target = None
        if grid.get("active_descendant") != target:
            grid.set(active_descendant=target)
        slow, name = inst.state["slow"], f"table-slow:{inst.id}"
        if _read(scope, "loading"):
            if not slow.get() and not view.timers.running(name):
                view.timers.after(SLOW_MS, lambda slow=slow: slow.set(True), name)
        else:
            view.timers.cancel(name)
            if slow.get():
                slow.set(False)
    if movable or "_tree_drag" in view.__dict__:
        from tess_ui import treedrag  # the pointer of the tables that are `movable`

        treedrag.wire(view)
