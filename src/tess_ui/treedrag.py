"""Moving a row of a Tree Table with `Movable: true` in the view: the pointer drag (`wire`), Alt with an arrow (`key`) and what both do with the answer (`move`). The rules are in `tess_ui.treemove`.

The drag is that of `gridreorder`: a `tess_ui.drag.DragSession` of its own kind, the pointer captured by the grid (not the row, which the virtual list may drop), a ghost of the tree cell's text, a 2 dp line at the gap
(indented to the level the row would have) or an outline on the row it would go into, the body scrolling while the pointer is near its top or bottom edge, and a closed branch opening when the pointer rests on it.
The row under the pointer is found by arithmetic (row height and scroll), so rows that are not built are found too. Escape, a lost capture or the row leaving the rows ends it with nothing moved.
"""

from __future__ import annotations

import math
from typing import Any, Optional

from tess_ui import datatable, direction, drag, dragdrop, tokens, treemove
from tess_ui.datatable import _assign, _call, _read
from tess_ui.drag import DragSession, DropLine, DropOutline, DropRegistry, DropTarget, Ghost
from tess_ui.i18n import T

__all__ = ["KIND", "OPEN_MS", "announce", "close", "key", "move", "wire"]

#: The payload kind of a dragged row.
KIND = "tree-row"
#: How long the pointer rests in the `into` part of a closed branch before it opens (ms).
OPEN_MS = 700
_TICK_MS = 16
_REFUSED_OPACITY = 0.38
_OPEN_TIMER, _TICK_TIMER = "tree-drag-open", "tree-drag-scroll"


def announce(view: Any, text: str) -> None:
    """Says `text` once, politely (`Window.announce`; an engine without it says nothing)."""
    say = getattr(view.window, "announce", None)
    if say is not None:
        say(str(text), "polite")


def _reason(word: str) -> str:
    """The words for why a key has nowhere to move the row."""
    if word == "first":
        return T("Already first")
    if word == "last":
        return T("Already last")
    if word == "no_way_in":
        return T("Cannot move in")
    if word == "top":
        return T("Already at the top level")
    if word == "fixed":
        return T("Cannot be moved")
    return T("Cannot move there")


class _Rows:
    """`{value: place}` of one list of records, made once for that list."""

    def __init__(self) -> None:
        self.rows: Any = None
        self.places: dict[Any, int] = {}

    def of(self, rows: Any) -> dict[Any, int]:
        if rows is not self.rows:
            self.rows, self.places = rows, {r["value"]: i for i, r in enumerate(rows)}
        return self.places


def _sorted(scope: Any) -> bool:
    return bool(str(_read(scope, "sort_column", "") or ""))


def _name(rows: Any, places: dict[Any, int], value: Any, column: str) -> str:
    found = places.get(value)
    return str(value) if found is None else datatable.cell_text(rows[found], column) or str(value)


def move(view: Any, scope: Any, source: Any, place: treemove.Place, reason: str) -> None:
    """Tells the app (`On_Move`) that `source` goes to `place`, then looks whether it did: says where it went and takes the cursor to it (to the branch it is now inside, when that is closed). An app that refuses has its
    text said; one that has not moved the row yet is told nothing. From the keyboard a move into a closed branch opens it."""
    rows = _read(scope, "rows") or []
    places = _Rows().of(rows)
    if source not in places:
        return
    event = treemove.event_of(_read(scope, "tree_nodes"), rows, places, source, place, reason)
    column = str(_read(scope, "tree_column", "") or "")
    name = _name(rows, places, source, column)
    parent_name = None if event.parent is None else _name(rows, places, event.parent, column)
    _call(scope, "on_move", event)
    if event.refusal is not None:
        if event.refusal:
            announce(view, event.refusal)
        return
    nodes = _read(scope, "tree_nodes")
    done = treemove.landed(nodes, event)
    if done is None:
        return
    at, count = done
    if parent_name is None:
        announce(view, T("Moved {name} to the top level", name=name) if at is None else T("Moved {name} to the top level, position {position} of {count}", name=name, position=at, count=count))
    else:
        announce(view, T("Moved {name} into {parent}", name=name, parent=parent_name) if at is None
                 else T("Moved {name} into {parent}, position {position} of {count}", name=name, parent=parent_name, position=at, count=count))
    now = _read(scope, "rows") or []
    where = _Rows().of(now)
    if reason == "keyboard" and event.position == "into" and source not in where and event.parent in where:
        index = where[event.parent]
        _call(scope, "on_toggle", {"key": event.parent, "open": True, "index": index, "row": now[index]})
        now = _read(scope, "rows") or []
        where = _Rows().of(now)
    row = where.get(source, where.get(event.parent))
    if row is None:
        return
    _assign(scope, "cur_row", row)
    lv = datatable.level(_read(scope, "density", ""))
    offset = float(_read(scope, "scroll_y", 0.0) or 0.0)
    new = datatable.scroll_y_for(row, tokens.density_token(lv, "row_height"), float(_read(scope, "body_h", 0.0) or 0.0), offset)
    if new != offset:
        _assign(scope, "scroll_y", new)


def key(view: Any, scope: Any, row: int, pressed: str) -> None:
    """Alt with the arrow `pressed` (`step_key`) on the body row `row`: moves it, or says why there is nowhere to go."""
    rows = _read(scope, "rows") or []
    if not 0 <= row < len(rows):
        return
    places = _Rows().of(rows)
    source = rows[row]["value"]
    found = treemove.key_target(rows, places, source, pressed, _sorted(scope))
    if isinstance(found, str):
        announce(view, _reason(found))
    elif isinstance(found, treemove.Place):
        move(view, scope, source, found, "keyboard")


class _Sizes:
    """What a table has now: its body `(left, top, width, height)`, scroll, row height, indent, where the tree column starts and whether it runs right to left."""

    def __init__(self, box: drag.Rect, offset: float, row_h: float, indent: float, start: float, rtl: bool) -> None:
        self.box, self.offset, self.row_h, self.indent, self.start, self.rtl = box, offset, row_h, indent, start, rtl
        self.view_span = (box[0], box[0] + box[2])  # the part across that shows, when the table scrolls sideways

    def across(self, left: float, width: float) -> tuple[float, float]:
        """`(left, width)` cut to what shows."""
        low, high = max(left, self.view_span[0]), min(left + width, self.view_span[1])
        return low, max(0.0, high - low)

    def along(self, x: float) -> float:
        """How far `x` is from the start side of the rows."""
        return self.box[0] + self.box[2] - x if self.rtl else x - self.box[0]

    def pick(self, x: float) -> int:
        """The level the pointer's `x` asks for: each indent toward the start side is one level up."""
        return math.floor((self.along(x) - self.start) / self.indent) if self.indent > 0 else 0


class _TreeDrag:
    def __init__(self, view: Any) -> None:
        self.view = view
        self.registry = DropRegistry()
        self.undos: list[Any] = []
        self.tables: dict[str, tuple[Any, Any, Any]] = {}  # a movable table's id -> its scope, its grid node and its body node
        self.places = _Rows()
        self.session: Optional[DragSession] = None
        self.table: Optional[str] = None
        self.drag_undos: list[Any] = []
        self.ghost: Optional[Ghost] = None
        self.line: Optional[DropLine] = None
        self.outline: Optional[DropOutline] = None
        self.captured: Any = None
        self.cursor_before: Any = None
        self.grab: tuple[float, float] = (0.0, 0.0)
        self.hover: Any = None  # the value of the closed branch the open timer is running for

    # -- wiring --------------------------------------------------------------------------------------------------------------------

    def rewire(self) -> None:
        for undo in self.undos:
            undo()
        self.undos = []
        self.registry.clear()
        self.tables = {}
        view = self.view
        for inst in view.handle.composition.walk():
            if inst.id not in view._built.outer or not any(i.widget == "DataTable" and i.part is None for i in inst.identities):
                continue
            scope = inst.handlers["on_key"][1]
            body = view._built.outer.get(f"{inst.id}.hscroll.sheet.body_box.body")
            if not _read(scope, "movable") or not _read(scope, "tree_column") or body is None:
                continue
            node = view._built.outer[inst.id]
            self.tables[inst.id] = (scope, node, body)
            self.undos.append(self.registry.add(self._target(inst.id)))
            for event, fn in (("pointer_down", self._down), ("pointer_move", self._move), ("pointer_up", self._up), ("pointer_cancel", self._cancel), ("pointer_leave", self._left),
                              ("key_down", self._keys)):
                self.undos.append(view._listen(node, event, lambda e, fn=fn, key=inst.id: fn(key, e)))
        session = self.session
        if session is not None and (self.table not in self.tables or session.source != self.tables[self.table][1]):
            self._abandon()  # the table it was dragging in is gone
        elif session is not None and session.active:
            session.refresh()  # the rows may have changed under the pointer

    def _target(self, table: str) -> DropTarget:
        def rect() -> Optional[drag.Rect]:
            found = self.tables.get(table)
            box = None if found is None else drag.rect_of(found[2])
            return None if box is None else drag.inflate(box, drag.AUTOSCROLL_ZONE)

        return DropTarget(rect=rect, kinds=(KIND,), accepts=lambda payload, pos: payload[0] == table, on_over=lambda payload, pos: self._over(payload, pos),
                          on_leave=self._clear, on_drop=lambda payload, pos: self._dropped(payload, pos))

    def _sizes(self, table: str) -> Optional[_Sizes]:
        found = self.tables.get(table)
        if found is None:
            return None
        scope, node, body = found
        box = drag.rect_of(body)
        if box is None:
            return None
        lv = datatable.level(_read(scope, "density", ""))
        cols = datatable.columns_of(_read(scope, "columns"), _read(scope, "widths"), str(_read(scope, "selection_mode", "NONE") or "NONE").upper(), lv)
        column = str(_read(scope, "tree_column", "") or "")
        left = next((c["x"] for c in cols if c["kind"] == "data" and c["key"] == column), 0.0)
        sizes = _Sizes(box, float(body.get("scroll_offset") or 0.0), tokens.density_token(lv, "row_height"), tokens.density_token(lv, "tree_indent"),
                       left + tokens.density_token(lv, "row_padding_x"), direction.is_rtl(node))
        shown = self.view._built.outer.get(f"{table}.hscroll")
        clip = None if shown is None else drag.rect_of(shown)
        if clip is not None:
            sizes.view_span = (clip[0], clip[0] + clip[2])
        return sizes

    def _rows(self, table: str) -> tuple[Any, dict[Any, int]]:
        rows = _read(self.tables[table][0], "rows") or []
        return rows, self.places.of(rows)

    def _target_at(self, payload: tuple[str, Any], pos: drag.Point) -> tuple[Any, Optional[_Sizes]]:
        table, source = payload
        sizes = self._sizes(table)
        if sizes is None or table not in self.tables:
            return treemove.NOOP, None
        rows, places = self._rows(table)
        y = pos[1] - sizes.box[1] + sizes.offset
        return treemove.pointer_target(rows, places, source, y, sizes.row_h, sizes.pick(pos[0]), _sorted(self.tables[table][0])), sizes

    # -- pointer -------------------------------------------------------------------------------------------------------------------

    def _down(self, table: str, event: Any) -> None:
        if self.session is not None and self.session.active:
            return
        self._forget()
        self.view.__dict__.pop("_tree_dragged", None)
        if getattr(event, "button", "primary") not in (None, "primary") or event.window_x is None or event.window_y is None:
            return
        scope, node, _ = self.tables[table]
        if _read(scope, "disabled") or table in self.view._disabled_on:
            return
        sizes = self._sizes(table)
        if sizes is None:
            return
        x, y = float(event.window_x), float(event.window_y)
        if not drag.contains(sizes.box, x, y):
            return  # the header, a scroll bar
        rows, _places = self._rows(table)
        row = int((y - sizes.box[1] + sizes.offset) // sizes.row_h)
        if not 0 <= row < len(rows) or not treemove.can_pick(rows[row]):
            return
        lv = datatable.level(_read(scope, "density", ""))
        cols = datatable.columns_of(_read(scope, "columns"), _read(scope, "widths"), str(_read(scope, "selection_mode", "NONE") or "NONE").upper(), lv)
        along = sizes.along(x)
        col = cols[datatable.col_at(cols, along)] if cols else None
        if col is None or col["kind"] == "check" or datatable.chevron_hit(along, rows[row], col, _read(scope, "tree_column", ""), lv):
            return
        if dragdrop.source_within(self.view, event.target, node):  # a `Drag_Source` in the cell is nearer: the press is its drag
            return
        self.table = table
        self.session = DragSession(KIND, (table, rows[row]["value"]), node, (x, y), self.registry, threshold=tokens.DRAG_START_PX, on_start=self._started, on_end=self._ended)

    def _move(self, table: str, event: Any) -> None:
        session = self.session
        if session is None or self.table != table or event.window_x is None or event.window_y is None:
            return
        if session.move(float(event.window_x), float(event.window_y)) and self.ghost is not None:
            self._follow()

    def _up(self, table: str, event: Any) -> None:
        session = self.session
        if session is None or self.table != table:
            return
        if event.window_x is not None and event.window_y is not None and session.active:
            session.move(float(event.window_x), float(event.window_y))
        if session.finished or self.session is not session:
            return
        if session.active:
            session.drop()
        else:
            self._forget()

    def _left(self, table: str, event: Any) -> None:
        session = self.session
        if session is not None and not session.active and self.table == table and getattr(event, "target", None) in (None, self.tables[table][1]):
            self._forget()

    def _cancel(self, table: str, event: Any = None) -> None:
        if self.table == table:
            self._abandon()

    def _keys(self, table: str, event: Any) -> None:
        """Alt with an arrow on a body row is the table's (`datatable.act` moves the row): it goes no further, so an app's Alt+Left (back) does not also run."""
        if not getattr(event, "alt", False) or event.ctrl or event.shift or getattr(event, "key", None) not in ("arrow_up", "arrow_down", "arrow_left", "arrow_right"):
            return
        scope = self.tables[table][0]
        if int(_read(scope, "cur_row", -1)) >= 0:
            event.stop()

    def _abandon(self) -> None:
        if self.session is not None:
            self.session.cancel()
        self._forget()

    def _forget(self) -> None:
        self.session = None
        self.table = None

    # -- the drag ------------------------------------------------------------------------------------------------------------------

    def _started(self) -> None:
        view, session, table = self.view, self.session, self.table
        assert session is not None and table is not None
        scope, node, _ = self.tables[table]
        sizes = self._sizes(table)
        rows, places = self._rows(table)
        source = session.payload[1]
        if sizes is None or source not in places:
            self._abandon()
            return
        row = places[source]
        lv = datatable.level(_read(scope, "density", ""))
        cols = datatable.columns_of(_read(scope, "columns"), _read(scope, "widths"), str(_read(scope, "selection_mode", "NONE") or "NONE").upper(), lv)
        column = str(_read(scope, "tree_column", "") or "")
        col = next((c for c in cols if c["kind"] == "data" and c["key"] == column), None)
        wide = col["width"] if col is not None else datatable.DEFAULT_WIDTH
        start = col["x"] if col is not None else 0.0
        left = sizes.box[0] + sizes.box[2] - start - wide if sizes.rtl else sizes.box[0] + start
        self.grab = (session.origin[0] - left, session.origin[1] - (sizes.box[1] + row * sizes.row_h - sizes.offset))
        name = datatable.cell_text(rows[row], column)
        scheme = view._scheme or tokens.BASELINE
        fill = scheme["surface_container_high"]
        self.ghost = Ghost(view.window, (wide, sizes.row_h), (*fill[:3], 235), name, scheme["on_surface"], view._tip_text("body_medium"))
        self.line = DropLine(view.window, scheme["primary"])
        self.outline = DropOutline(view.window, scheme["primary"])
        self.cursor_before = node.get("cursor")
        node.capture_pointer()
        self.captured = node
        self.drag_undos = [view._listen(view.window.root, "key_down", self._escape)]
        view.timers.every(_TICK_MS, self._tick, name=_TICK_TIMER)
        _assign(scope, "drag_row", source)
        announce(view, T("Picked up {name}", name=name))
        self._follow()

    def _escape(self, event: Any) -> None:
        if getattr(event, "key", None) == "escape":
            self._abandon()

    def _follow(self) -> None:
        assert self.session is not None and self.ghost is not None
        x, y = self.session.pos
        self.ghost.show(x - self.grab[0], y - self.grab[1])

    def _tick(self) -> None:
        """While the pointer rests near the top or bottom edge of the body, scrolls it and looks again at what is under the pointer."""
        session, table = self.session, self.table
        if session is None or table not in self.tables or not session.active:
            return
        sizes = self._sizes(table)
        if sizes is None:
            return
        step = drag.edge_step(session.pos[1], sizes.box[1], sizes.box[1] + sizes.box[3])
        if not step:
            return
        rows, _places = self._rows(table)
        new = min(max(0.0, sizes.offset + step), max(0.0, len(rows) * sizes.row_h - sizes.box[3]))
        if new != sizes.offset:
            scope, _node, body = self.tables[table]
            body.set(scroll_offset=new)
            _assign(scope, "scroll_y", new)
            session.refresh()

    def _refused(self, refused: bool) -> None:
        if self.ghost is not None:
            self.ghost.node.set(opacity=_REFUSED_OPACITY if refused else 1.0)
        if self.captured is not None:
            self.captured.set(cursor="not_allowed" if refused else self.cursor_before)

    def _over(self, payload: tuple[str, Any], pos: drag.Point) -> None:
        """The pointer is over the table: the line at the gap, or the outline on the row, that a drop here would go to (neither where it would move nothing or is not allowed)."""
        if self.line is None or self.outline is None or payload[0] not in self.tables:
            return
        if payload[1] not in self._rows(payload[0])[1]:
            self._abandon()  # the row left the nodes
            return
        found, sizes = self._target_at(payload, pos)
        self._refused(found is treemove.REFUSED)
        if sizes is None or not isinstance(found, treemove.Place):
            self._clear_marks()
            self._open_after(None)
            return
        box = sizes.box
        if found.target >= 0:
            self.line.hide()
            top = box[1] + found.target * sizes.row_h - sizes.offset
            low, high = max(top, box[1]), min(top + sizes.row_h, box[1] + box[3])
            if high > low:
                left, wide = sizes.across(box[0], box[2])
                self.outline.show((left, low, wide, high - low))
            else:
                self.outline.hide()
            rows, _places = self._rows(payload[0])
            meta = rows[found.target]["tree"]
            self._open_after(rows[found.target]["value"] if meta.get("branch") and not meta.get("open") else None)
            return
        self.outline.hide()
        self._open_after(None)
        y = box[1] + max(found.gap, 0) * sizes.row_h - sizes.offset
        if not box[1] - 1 <= y <= box[1] + box[3] + 1:
            self.line.hide()
            return
        inset = min(sizes.start + sizes.indent * found.level, box[2])
        left, wide = sizes.across(box[0] if sizes.rtl else box[0] + inset, box[2] - inset)
        self.line.show(left, y, wide)

    def _open_after(self, value: Any) -> None:
        """Opens the closed branch `value` once the pointer has rested on it for `OPEN_MS`; any other place (or none) stops the wait."""
        if value == self.hover:
            return
        self.view.timers.cancel(_OPEN_TIMER)
        self.hover = value
        if value is not None:
            self.view.timers.after(OPEN_MS, self._open, _OPEN_TIMER)

    def _open(self) -> None:
        session, table, value = self.session, self.table, self.hover
        self.hover = None
        if session is None or table not in self.tables or value is None:
            return
        rows, places = self._rows(table)
        index = places.get(value)
        if index is None:
            return
        _call(self.tables[table][0], "on_toggle", {"key": value, "open": True, "index": index, "row": rows[index]})
        session.refresh()

    def _clear_marks(self) -> None:
        if self.line is not None:
            self.line.hide()
        if self.outline is not None:
            self.outline.hide()

    def _clear(self) -> None:
        self._clear_marks()
        self._open_after(None)
        self._refused(False)

    def _dropped(self, payload: tuple[str, Any], pos: drag.Point) -> None:
        found, sizes = self._target_at(payload, pos)
        if sizes is None or not isinstance(found, treemove.Place):
            announce(self.view, T("Move canceled"))
            return
        move(self.view, self.tables[payload[0]][0], payload[1], found, "pointer")

    def _ended(self, dropped: bool) -> None:
        """Takes down everything the drag showed and gives the pointer back."""
        view = self.view
        self._clear()
        if self.ghost is not None:
            self.ghost.hide()
        self.ghost = self.line = self.outline = None
        view.timers.cancel(_TICK_TIMER)
        for undo in self.drag_undos:
            undo()
        self.drag_undos = []
        if self.captured is not None:
            self.captured.set(cursor=self.cursor_before)
            self.captured.release_pointer()
            self.captured = None
        if self.table in self.tables:
            _assign(self.tables[self.table][0], "drag_row", None)
        view.__dict__["_tree_dragged"] = True  # the release that follows is not a press on a row (`datatable.act`)
        if not dropped:
            announce(view, T("Move canceled"))
        self._forget()

    def close(self) -> None:
        self._abandon()
        for undo in self.undos:
            undo()
        self.undos = []


def wire(view: Any) -> None:
    """After each build: the pointer of every table that is `movable` (a view with none keeps nothing)."""
    state = view.__dict__.get("_tree_drag")
    if state is None:
        state = _TreeDrag(view)
        state.rewire()
        if state.tables:
            view.__dict__["_tree_drag"] = state
        return
    state.rewire()


def close(view: Any) -> None:
    """When the view closes: ends a drag."""
    state = view.__dict__.get("_tree_drag")
    if state is not None:
        state.close()
