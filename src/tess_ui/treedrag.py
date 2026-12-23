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


def _name(rows: Any, places: dict[Any, int], value: Any, column: str) -> str:
    found = places.get(value)
    return str(value) if found is None else datatable.cell_text(rows[found], column) or str(value)


def move(view: Any, host: "_Host", source: Any, place: treemove.Place, reason: str) -> None:
    """Tells the app (`On_Move`) that `source` goes to `place`, then looks whether it did: says where it went and takes the cursor to it (to the branch it is now inside, when that is closed). An app that refuses has its
    text said; one that has not moved the row yet is told nothing. From the keyboard a move into a closed branch opens it."""
    rows, places = host.fresh()
    if source not in places:
        return
    event = treemove.event_of(host.nodes(), rows, places, source, place, reason)
    column = host.column()
    name = _name(rows, places, source, column)
    parent_name = None if event.parent is None else _name(rows, places, event.parent, column)
    _call(host.scope, "on_move", event)
    if event.refusal is not None:
        if event.refusal:
            announce(view, event.refusal)
        return
    done = treemove.landed(host.nodes(), event)
    if done is None:
        return
    at, count = done
    if parent_name is None:
        announce(view, T("Moved {name} to the top level", name=name) if at is None else T("Moved {name} to the top level, position {position} of {count}", name=name, position=at, count=count))
    else:
        announce(view, T("Moved {name} into {parent}", name=name, parent=parent_name) if at is None
                 else T("Moved {name} into {parent}, position {position} of {count}", name=name, parent=parent_name, position=at, count=count))
    now, where = host.fresh()
    if reason == "keyboard" and event.position == "into" and source not in where and event.parent in where:
        host.open(now, where[event.parent], event.parent)
        now, where = host.fresh()
    host.follow(where, source if source in where else event.parent)


def _keyed(view: Any, host: "_Host", row: int, pressed: str) -> None:
    rows, places = host.fresh()
    if not 0 <= row < len(rows):
        return
    source = rows[row]["value"]
    found = treemove.key_target(rows, places, source, pressed, host.sorted())
    if isinstance(found, str):
        announce(view, _reason(found))
    elif isinstance(found, treemove.Place):
        move(view, host, source, found, "keyboard")


def key(view: Any, scope: Any, row: int, pressed: str) -> None:
    """Alt with the arrow `pressed` (`step_key`) on the body row `row` of a Tree Table: moves it, or says why there is nowhere to go."""
    _keyed(view, _Table(view, "", scope, None, None), row, pressed)


class _Geometry:
    """Where the rows are now. `box` is `(left, top, width, height)`: the rows' extent across and the part that shows down; `start` is how far from the start side a row of level 0 starts and `indent` what each level adds."""

    def __init__(self, box: drag.Rect, indent: float, start: float, rtl: bool) -> None:
        self.box, self.indent, self.start, self.rtl = box, indent, start, rtl
        self.view_span = (box[0], box[0] + box[2])  # the part across that shows, when it scrolls sideways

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

    def measure(self, y: float) -> tuple[float, float]:
        """The window's `y` as `treemove.pointer_target` takes it: `(y below the top of the first row, row height)`."""
        raise NotImplementedError

    def row_at(self, y: float) -> int:
        value, height = self.measure(y)
        return int(value // height) if height > 0 else -1

    def span(self, row: int) -> tuple[float, float]:
        """`(top, height)` of the row `row` in the window; past the last row, the bottom of it and no height."""
        raise NotImplementedError


class _Sizes(_Geometry):
    """A Tree Table: rows of one height in a body that scrolls, so a row that is not built is found by arithmetic."""

    def __init__(self, box: drag.Rect, offset: float, row_h: float, indent: float, start: float, rtl: bool) -> None:
        super().__init__(box, indent, start, rtl)
        self.offset, self.row_h = offset, row_h

    def measure(self, y: float) -> tuple[float, float]:
        return y - self.box[1] + self.offset, self.row_h

    def span(self, row: int) -> tuple[float, float]:
        return self.box[1] + row * self.row_h - self.offset, self.row_h


class _Host:
    """What the drag and the keys need to know of one widget whose rows move: its scope and the node that captures the pointer and hears the events."""

    swallows_release = False  # whether the release that ends a drag would be heard as a press on a row

    def __init__(self, view: Any, ident: str, scope: Any, node: Any) -> None:
        self.view, self.id, self.scope, self.node = view, ident, scope, node

    def fresh(self) -> tuple[Any, dict[Any, int]]:
        """The records of the rows that show as they are now, and `{value: place}`."""
        raise NotImplementedError

    def rows(self) -> tuple[Any, dict[Any, int]]:
        """The same, kept while nothing could have changed them (what a pointer move reads)."""
        return self.fresh()

    def nodes(self) -> Any:
        raise NotImplementedError

    def column(self) -> str:
        raise NotImplementedError

    def sorted(self) -> bool:
        return False

    def open(self, rows: Any, index: int, value: Any) -> None:
        """Opens the closed branch `value`, the row `index` of `rows`."""
        raise NotImplementedError

    def follow(self, places: dict[Any, int], value: Any) -> None:
        """Takes the cursor to the row of `value`, when it shows."""
        raise NotImplementedError

    def geometry(self) -> Optional[_Geometry]:
        raise NotImplementedError

    def draggable(self, row: int, along: float) -> bool:
        """Whether a press `along` from the start side of the row `row` may pick it up (not on its chevron or checkbox)."""
        raise NotImplementedError

    def grab(self, row: int, sizes: _Geometry) -> tuple[float, float, float]:
        """`(left, width, height)` of the ghost of the row `row`: where it is picked up from."""
        raise NotImplementedError

    def mark(self, value: Any) -> None:
        """Shows the row of `value` as the one being dragged (`None`: no row)."""
        raise NotImplementedError

    def remark(self, value: Any) -> None:
        """After a build during a drag: shows it again where the build does not keep it."""

    def scroll(self, y: float) -> bool:
        """Scrolls when the pointer's `y` is near the top or bottom edge; whether anything moved."""
        raise NotImplementedError

    def pressed(self, state: "_TreeDrag", event: Any) -> None:
        """A key on the node: Alt with an arrow on a row goes no further, so an app's Alt+Left (back) does not also run."""
        raise NotImplementedError


class _Table(_Host):
    swallows_release = True

    def __init__(self, view: Any, ident: str, scope: Any, node: Any, body: Any, places: "Optional[_Rows]" = None) -> None:
        super().__init__(view, ident, scope, node)
        self.body = body
        self.places = places or _Rows()

    def fresh(self) -> tuple[Any, dict[Any, int]]:
        rows = _read(self.scope, "rows") or []
        return rows, self.places.of(rows)

    def nodes(self) -> Any:
        return _read(self.scope, "tree_nodes")

    def column(self) -> str:
        return str(_read(self.scope, "tree_column", "") or "")

    def sorted(self) -> bool:
        return bool(str(_read(self.scope, "sort_column", "") or ""))

    def open(self, rows: Any, index: int, value: Any) -> None:
        _call(self.scope, "on_toggle", {"key": value, "open": True, "index": index, "row": rows[index]})

    def _level(self) -> str:
        return datatable.level(_read(self.scope, "density", ""))

    def _columns(self) -> Any:
        return datatable.columns_of(_read(self.scope, "columns"), _read(self.scope, "widths"), str(_read(self.scope, "selection_mode", "NONE") or "NONE").upper(), self._level())

    def follow(self, places: dict[Any, int], value: Any) -> None:
        row = places.get(value)
        if row is None:
            return
        _assign(self.scope, "cur_row", row)
        offset = float(_read(self.scope, "scroll_y", 0.0) or 0.0)
        new = datatable.scroll_y_for(row, tokens.density_token(self._level(), "row_height"), float(_read(self.scope, "body_h", 0.0) or 0.0), offset)
        if new != offset:
            _assign(self.scope, "scroll_y", new)

    def geometry(self) -> Optional[_Sizes]:
        box = drag.rect_of(self.body)
        if box is None:
            return None
        lv, column = self._level(), self.column()
        left = next((c["x"] for c in self._columns() if c["kind"] == "data" and c["key"] == column), 0.0)
        sizes = _Sizes(box, float(self.body.get("scroll_offset") or 0.0), tokens.density_token(lv, "row_height"), tokens.density_token(lv, "tree_indent"),
                       left + tokens.density_token(lv, "row_padding_x"), direction.is_rtl(self.node))
        shown = self.view._built.outer.get(f"{self.id}.hscroll")
        clip = None if shown is None else drag.rect_of(shown)
        if clip is not None:
            sizes.view_span = (clip[0], clip[0] + clip[2])
        return sizes

    def draggable(self, row: int, along: float) -> bool:
        cols = self._columns()
        col = cols[datatable.col_at(cols, along)] if cols else None
        rows, _places = self.rows()
        return not (col is None or col["kind"] == "check" or datatable.chevron_hit(along, rows[row], col, _read(self.scope, "tree_column", ""), self._level()))

    def grab(self, row: int, sizes: Any) -> tuple[float, float, float]:
        column = self.column()
        col = next((c for c in self._columns() if c["kind"] == "data" and c["key"] == column), None)
        wide = col["width"] if col is not None else datatable.DEFAULT_WIDTH
        start = col["x"] if col is not None else 0.0
        left = sizes.box[0] + sizes.box[2] - start - wide if sizes.rtl else sizes.box[0] + start
        return left, wide, sizes.row_h

    def mark(self, value: Any) -> None:
        _assign(self.scope, "drag_row", value)

    def scroll(self, y: float) -> bool:
        sizes = self.geometry()
        if sizes is None:
            return False
        step = drag.edge_step(y, sizes.box[1], sizes.box[1] + sizes.box[3])
        if not step:
            return False
        rows, _places = self.rows()
        new = min(max(0.0, sizes.offset + step), max(0.0, len(rows) * sizes.row_h - sizes.box[3]))
        if new == sizes.offset:
            return False
        self.body.set(scroll_offset=new)
        _assign(self.scope, "scroll_y", new)
        return True

    def pressed(self, state: "_TreeDrag", event: Any) -> None:
        if int(_read(self.scope, "cur_row", -1)) >= 0:
            event.stop()  # `datatable.act` moves the row


class _TreeDrag:
    def __init__(self, view: Any) -> None:
        self.view = view
        self.registry = DropRegistry()
        self.undos: list[Any] = []
        self.hosts: dict[str, _Host] = {}  # a movable widget's id -> what is known of it
        self.places = _Rows()  # of a Tree Table's records, kept across builds while the list is the same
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
        self.hosts = {}
        view = self.view
        for inst in view.handle.composition.walk():
            host = _host(view, inst, self.places)
            if host is None:
                continue
            self.hosts[inst.id] = host
            self.undos.append(self.registry.add(self._target(inst.id)))
            for event, fn in (("pointer_down", self._down), ("pointer_move", self._move), ("pointer_up", self._up), ("pointer_cancel", self._cancel), ("pointer_leave", self._left),
                              ("key_down", self._keys)):
                self.undos.append(view._listen(host.node, event, lambda e, fn=fn, key=inst.id: fn(key, e)))
        session = self.session
        if session is not None and (self.table not in self.hosts or session.source != self.hosts[self.table].node):
            self._abandon()  # the widget it was dragging in is gone
        elif session is not None and session.active:
            self.hosts[self.table].remark(session.payload[1])  # type: ignore[index]
            session.refresh()  # the rows may have changed under the pointer

    def _target(self, table: str) -> DropTarget:
        def rect() -> Optional[drag.Rect]:
            host = self.hosts.get(table)
            sizes = None if host is None else host.geometry()
            return None if sizes is None else drag.inflate(sizes.box, drag.AUTOSCROLL_ZONE)

        return DropTarget(rect=rect, kinds=(KIND,), accepts=lambda payload, pos: payload[0] == table, on_over=lambda payload, pos: self._over(payload, pos),
                          on_leave=self._clear, on_drop=lambda payload, pos: self._dropped(payload, pos))

    def _target_at(self, payload: tuple[str, Any], pos: drag.Point) -> tuple[Any, Optional[_Geometry]]:
        table, source = payload
        host = self.hosts.get(table)
        sizes = None if host is None else host.geometry()
        if host is None or sizes is None:
            return treemove.NOOP, None
        rows, places = host.rows()
        y, height = sizes.measure(pos[1])
        return treemove.pointer_target(rows, places, source, y, height, sizes.pick(pos[0]), host.sorted()), sizes

    # -- pointer -------------------------------------------------------------------------------------------------------------------

    def _down(self, table: str, event: Any) -> None:
        if self.session is not None and self.session.active:
            return
        self._forget()
        self.view.__dict__.pop("_tree_dragged", None)
        if getattr(event, "button", "primary") not in (None, "primary") or event.window_x is None or event.window_y is None:
            return
        host = self.hosts[table]
        if _read(host.scope, "disabled") or table in self.view._disabled_on:
            return
        sizes = host.geometry()
        if sizes is None:
            return
        x, y = float(event.window_x), float(event.window_y)
        if not drag.contains(sizes.box, x, y):
            return  # the header, a scroll bar
        rows, _places = host.rows()
        row = sizes.row_at(y)
        if not 0 <= row < len(rows) or not treemove.can_pick(rows[row]) or not host.draggable(row, sizes.along(x)):
            return
        if dragdrop.source_within(self.view, event.target, host.node):  # a `Drag_Source` in the row is nearer: the press is its drag
            return
        self.table = table
        self.session = DragSession(KIND, (table, rows[row]["value"]), host.node, (x, y), self.registry, threshold=tokens.DRAG_START_PX, on_start=self._started, on_end=self._ended)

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
        if session is not None and not session.active and self.table == table and getattr(event, "target", None) in (None, self.hosts[table].node):
            self._forget()

    def _cancel(self, table: str, event: Any = None) -> None:
        if self.table == table:
            self._abandon()

    def _keys(self, table: str, event: Any) -> None:
        """Alt with an arrow on a row is the widget's: an app's Alt+Left (back) does not also run."""
        if not getattr(event, "alt", False) or event.ctrl or event.shift or getattr(event, "key", None) not in ("arrow_up", "arrow_down", "arrow_left", "arrow_right"):
            return
        self.hosts[table].pressed(self, event)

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
        host = self.hosts[table]
        sizes = host.geometry()
        rows, places = host.rows()
        source = session.payload[1]
        if sizes is None or source not in places:
            self._abandon()
            return
        row = places[source]
        left, wide, height = host.grab(row, sizes)
        self.grab = (session.origin[0] - left, session.origin[1] - sizes.span(row)[0])
        name = datatable.cell_text(rows[row], host.column())
        scheme = view._scheme or tokens.BASELINE
        fill = scheme["surface_container_high"]
        self.ghost = Ghost(view.window, (wide, height), (*fill[:3], 235), name, scheme["on_surface"], view._tip_text("body_medium"))
        self.line = DropLine(view.window, scheme["primary"])
        self.outline = DropOutline(view.window, scheme["primary"])
        self.cursor_before = host.node.get("cursor")
        host.node.capture_pointer()
        self.captured = host.node
        self.drag_undos = [view._listen(view.window.root, "key_down", self._escape)]
        view.timers.every(_TICK_MS, self._tick, name=_TICK_TIMER)
        host.mark(source)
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
        """While the pointer rests near the top or bottom edge, scrolls and looks again at what is under the pointer."""
        session, table = self.session, self.table
        if session is None or table not in self.hosts or not session.active:
            return
        if self.hosts[table].scroll(session.pos[1]):
            session.refresh()

    def _refused(self, refused: bool) -> None:
        if self.ghost is not None:
            self.ghost.node.set(opacity=_REFUSED_OPACITY if refused else 1.0)
        if self.captured is not None:
            self.captured.set(cursor="not_allowed" if refused else self.cursor_before)

    def _over(self, payload: tuple[str, Any], pos: drag.Point) -> None:
        """The pointer is over the widget: the line at the gap, or the outline on the row, that a drop here would go to (neither where it would move nothing or is not allowed)."""
        if self.line is None or self.outline is None or payload[0] not in self.hosts:
            return
        host = self.hosts[payload[0]]
        rows, places = host.rows()
        if payload[1] not in places:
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
            top, height = sizes.span(found.target)
            low, high = max(top, box[1]), min(top + height, box[1] + box[3])
            if high > low:
                left, wide = sizes.across(box[0], box[2])
                self.outline.show((left, low, wide, high - low))
            else:
                self.outline.hide()
            meta = rows[found.target]["tree"]
            self._open_after(rows[found.target]["value"] if meta.get("branch") and not meta.get("open") else None)
            return
        self.outline.hide()
        self._open_after(None)
        y = sizes.span(max(found.gap, 0))[0]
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
        if session is None or table not in self.hosts or value is None:
            return
        rows, places = self.hosts[table].rows()
        index = places.get(value)
        if index is None:
            return
        self.hosts[table].open(rows, index, value)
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
        move(self.view, self.hosts[payload[0]], payload[1], found, "pointer")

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
        host = None if self.table is None else self.hosts.get(self.table)
        if host is not None:
            host.mark(None)
        if host is None or host.swallows_release:
            view.__dict__["_tree_dragged"] = True  # the release that follows is not a press on a row (`datatable.act`)
        if not dropped:
            announce(view, T("Move canceled"))
        self._forget()

    def close(self) -> None:
        self._abandon()
        for undo in self.undos:
            undo()
        self.undos = []


def _host(view: Any, inst: Any, places: _Rows) -> Optional[_Host]:
    """The host of an instance that is a movable Tree Table or Tree, else none."""
    if inst.id not in view._built.outer:
        return None
    widgets = {i.widget for i in inst.identities if i.part is None}
    if "DataTable" in widgets:
        scope = inst.handlers["on_key"][1]
        body = view._built.outer.get(f"{inst.id}.hscroll.sheet.body_box.body")
        if not _read(scope, "movable") or not _read(scope, "tree_column") or body is None:
            return None
        return _Table(view, inst.id, scope, view._built.outer[inst.id], body, places)
    if "Tree" in widgets and "on_key" in inst.handlers:
        scope = inst.handlers["on_key"][1]
        if _read(scope, "movable"):
            from tess_ui.treeviewdrag import TreeHost  # it imports this module

            return TreeHost(view, inst, scope)
    return None


def wire(view: Any) -> None:
    """After each build: the pointer of every Tree Table and Tree that is `movable` (a view with none keeps nothing)."""
    state = view.__dict__.get("_tree_drag")
    if state is None:
        state = _TreeDrag(view)
        state.rewire()
        if state.hosts:
            view.__dict__["_tree_drag"] = state
        return
    state.rewire()


def close(view: Any) -> None:
    """When the view closes: ends a drag."""
    state = view.__dict__.get("_tree_drag")
    if state is not None:
        state.close()
