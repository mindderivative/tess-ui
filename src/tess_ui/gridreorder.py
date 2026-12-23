"""The pointer drag of a `GridView` with `Reorderable: true`: a press on a tile, then moving `DRAG_START_PX` or more, picks the tile up; letting go over a gap puts it there (`gridview.reorder`, which calls `On_Reorder`).

It is the drag of `tess_ui.reorder` (a `tess_ui.drag.DragSession` of its own kind, the pointer captured by the grid, a ghost of the tile following the pointer, a 2 dp `primary` line at the gap, the list scrolling while the
pointer is within 24 dp of the top or bottom edge, Escape or a lost capture ending it with nothing moved) with the arithmetic of a grid in place of a line of rows. The engine's own `reorder` events find the gap
inside one wrapping line; a grid is a virtual list of rows of tiles, only some of them built, so the gap is worked out from the pointer's position and the sizes the grid has (`gridview.drop_at`: row height, tile width,
the scroll, right to left) and not from the tiles that happen to be built. A tile of a grid with groups goes no further than its group (`gridview.drop_at`).

`wire(view)` runs after each build (`gridview.wire`); a drag in progress survives it, and ends when its grid is gone.
"""

from __future__ import annotations

from typing import Any, Optional

from tess_ui import direction, drag, dragdrop, gridview, tokens
from tess_ui.datatable import _read
from tess_ui.drag import DragSession, DropLine, DropRegistry, DropTarget, Ghost

__all__ = ["KIND", "close", "wire"]

#: The payload kind of a dragged tile.
KIND = "grid-tile"
_TICK_MS = 16


class _Tile:
    """The payload of a dragged tile: which grid, which place."""

    def __init__(self, grid_id: str, index: int) -> None:
        self.grid_id, self.index = grid_id, index


class _Sizes:
    """What a grid has now: where its tiles are (`layout`), its rows' viewport `(left, top, width, height)`, how far it is scrolled, the height of a row of the list, a tile's width and height, the gap and whether it runs right to left."""

    def __init__(self, layout: gridview.Layout, box: drag.Rect, offset: float, row_h: float, tile_w: float, tile_h: float, gap: float, rtl: bool) -> None:
        self.layout, self.box, self.offset, self.row_h, self.tile_w, self.tile_h, self.gap, self.rtl = layout, box, offset, row_h, tile_w, tile_h, gap, rtl

    @property
    def body(self) -> tuple[float, float, float]:
        return self.box[0], self.box[1], self.box[2]

    def drop(self, index: int, pos: drag.Point) -> Optional[gridview.Drop]:
        return gridview.drop_at(self.layout, index, pos, self.body, self.offset, self.row_h, self.tile_w, self.gap, self.rtl)

    def tile(self, pos: drag.Point) -> Optional[int]:
        return gridview.tile_at(self.layout, pos, self.body, self.offset, self.row_h, self.tile_w, self.tile_h, self.gap, self.rtl)


class _GridDrag:
    def __init__(self, view: Any) -> None:
        self.view = view
        self.registry = DropRegistry()
        self.undos: list[Any] = []
        self.grids: dict[str, tuple[Any, Any, Any]] = {}  # a reorderable grid's id -> its scope, its node and the node of its rows
        self.session: Optional[DragSession] = None
        self.session_grid: Optional[str] = None
        self.drag_undos: list[Any] = []
        self.ghost: Optional[Ghost] = None
        self.line: Optional[DropLine] = None
        self.captured: Any = None
        self.grab: tuple[float, float] = (0.0, 0.0)

    # -- wiring --------------------------------------------------------------------------------------------------------------------

    def rewire(self) -> None:
        for undo in self.undos:
            undo()
        self.undos = []
        self.registry.clear()
        self.grids = {}
        view = self.view
        for inst in view.handle.composition.walk():
            if inst.id not in view._built.outer or not any(i.widget == "GridView" and i.part is None for i in inst.identities):
                continue
            scope = inst.handlers["on_key"][1]
            body = view._built.outer.get(f"{inst.id}.body")
            if not _read(scope, "reorderable") or body is None:
                continue
            node = view._built.outer[inst.id]
            self.grids[inst.id] = (scope, node, body)
            self.undos.append(self.registry.add(self._target(inst.id)))
            for event, fn in (("pointer_down", self._down), ("pointer_move", self._move), ("pointer_up", self._up), ("pointer_cancel", self._cancel), ("pointer_leave", self._left)):
                self.undos.append(view._listen(node, event, lambda e, fn=fn, key=inst.id: fn(key, e)))
        if self.session is not None and (self.session_grid not in self.grids or self.session.source != self.grids[self.session_grid][1]):
            self.session.cancel()  # the grid it was dragging in is gone

    def _target(self, grid_id: str) -> DropTarget:
        def rect() -> Optional[drag.Rect]:
            found = self.grids.get(grid_id)
            box = None if found is None else drag.rect_of(found[2])
            return None if box is None else drag.inflate(box, drag.AUTOSCROLL_ZONE)  # a pointer a little outside still means the nearest end, and is what scrolls the list

        return DropTarget(rect=rect, kinds=(KIND,), accepts=lambda payload, pos: isinstance(payload, _Tile) and payload.grid_id == grid_id,
                          on_over=lambda payload, pos: self._over(payload, pos), on_leave=self._clear_line, on_drop=lambda payload, pos: self._dropped(payload, pos))

    def _sizes(self, grid_id: str) -> Optional[_Sizes]:
        """What the grid has now; None before it is laid out."""
        found = self.grids.get(grid_id)
        if found is None:
            return None
        scope, node, body = found
        box = drag.rect_of(body)
        items = _read(scope, "items") or []
        if box is None or not hasattr(items, "__len__"):
            return None
        gap = float(_read(scope, "gap", 8) or 0)
        count = gridview.columns_of(box[2], _read(scope, "min_tile_width", 120), gap, _read(scope, "columns", 0))
        tile_h = float(_read(scope, "tile_height", 120) or 0)
        layout = gridview.Layout.of(items, count, _read(scope, "group_by", ""), _read(scope, "span_field", ""))
        return _Sizes(layout, box, float(body.get("scroll_offset") or 0.0), tile_h + gap, gridview.tile_width(box[2], count, gap, _read(scope, "min_tile_width", 120)), tile_h, gap, direction.is_rtl(node))

    # -- pointer -------------------------------------------------------------------------------------------------------------------

    def _down(self, grid_id: str, event: Any) -> None:
        if self.session is not None and self.session.active:
            return
        self._forget()  # a press that never came to anything (its release went elsewhere) is not a drag to carry on with
        self.view.__dict__.pop("_grid_dragged", None)
        if getattr(event, "button", "primary") not in (None, "primary") or event.window_x is None or event.window_y is None:
            return
        scope, node, _ = self.grids[grid_id]
        if _read(scope, "disabled") or grid_id in self.view._disabled_on:
            return
        sizes = self._sizes(grid_id)
        index = None if sizes is None else sizes.tile((float(event.window_x), float(event.window_y)))
        if index is None or dragdrop.source_within(self.view, event.target, node):  # a `Drag_Source` in the tile is nearer than the grid: the press is its drag
            return
        self.session_grid = grid_id
        self.session = DragSession(KIND, _Tile(grid_id, index), node, (float(event.window_x), float(event.window_y)), self.registry,
                                   threshold=tokens.DRAG_START_PX, on_start=self._started, on_end=self._ended)

    def _move(self, grid_id: str, event: Any) -> None:
        session = self.session
        if session is None or self.session_grid != grid_id or event.window_x is None or event.window_y is None:
            return
        if session.move(float(event.window_x), float(event.window_y)) and self.ghost is not None:
            self._follow()

    def _up(self, grid_id: str, event: Any) -> None:
        session = self.session
        if session is None or self.session_grid != grid_id:
            return
        if event.window_x is not None and event.window_y is not None and session.active:
            session.move(float(event.window_x), float(event.window_y))
        if session.active:
            session.drop()
        else:
            self._forget()

    def _left(self, grid_id: str, event: Any) -> None:
        """The pointer left the grid with the button down and the drag not begun: it is not going to be one (a drag that has begun holds the pointer)."""
        session = self.session
        if session is not None and not session.active and self.session_grid == grid_id and getattr(event, "target", None) in (None, self.grids[grid_id][1]):
            self._forget()

    def _cancel(self, grid_id: str, event: Any = None) -> None:
        if self.session is not None and self.session_grid == grid_id:
            self.session.cancel()
            self._forget()

    def _forget(self) -> None:
        self.session = None
        self.session_grid = None

    # -- the drag ------------------------------------------------------------------------------------------------------------------

    def _started(self) -> None:
        """Past the threshold: captures the pointer and shows what a drag shows. Every layout value is read first."""
        view, session, grid_id = self.view, self.session, self.session_grid
        assert session is not None and grid_id is not None
        scope, node, _ = self.grids[grid_id]
        sizes = self._sizes(grid_id)
        payload: _Tile = session.payload
        items = _read(scope, "items") or []
        if sizes is None or payload.index >= len(items):  # the list changed under the press
            session.cancel()
            self._forget()
            return
        layout = sizes.layout
        cells = layout.width_of(payload.index)  # a tile that spans cells is as wide as them and the gaps between
        run, wide = layout.cell_of(payload.index) * (sizes.tile_w + sizes.gap), cells * sizes.tile_w + (cells - 1) * sizes.gap
        origin = (sizes.box[0] + sizes.box[2] - run - wide if sizes.rtl else sizes.box[0] + run, sizes.box[1] + layout.row_of(payload.index) * sizes.row_h - sizes.offset)  # where the tile is in the window
        scheme = view._scheme or tokens.BASELINE
        fill = scheme["surface_container_high"]
        self.ghost = Ghost(view.window, (wide, sizes.tile_h), (*fill[:3], 235), gridview.label_of(items[payload.index]), scheme["on_surface"], view._tip_text("body_medium"))
        self.grab = (session.origin[0] - origin[0], session.origin[1] - origin[1])
        self.line = DropLine(view.window, scheme["primary"])
        node.capture_pointer()
        self.captured = node
        self.drag_undos = [view._listen(view.window.root, "key_down", self._escape)]
        view.timers.every(_TICK_MS, self._tick, name="grid-reorder-scroll")
        self._follow()

    def _escape(self, event: Any) -> None:
        if getattr(event, "key", None) == "escape" and self.session is not None:
            self.session.cancel()
            self._forget()

    def _follow(self) -> None:
        assert self.session is not None and self.ghost is not None
        x, y = self.session.pos
        self.ghost.show(x - self.grab[0], y - self.grab[1])

    def _tick(self) -> None:
        """While the pointer rests near the top or bottom edge of the rows, scrolls them (as far as there are rows); then looks again at what is under the pointer."""
        session, grid_id = self.session, self.session_grid
        if session is None or grid_id not in self.grids or not session.active:
            return
        sizes = self._sizes(grid_id)
        if sizes is None:
            return
        step = drag.edge_step(session.pos[1], sizes.box[1], sizes.box[1] + sizes.box[3])
        if not step:
            return
        rows = sizes.layout.line_row(sizes.layout.lines - 1) + 1 if sizes.layout.lines else 0
        new = min(max(0.0, sizes.offset + step), max(0.0, rows * sizes.row_h - sizes.box[3]))
        if new != sizes.offset:
            self.grids[grid_id][2].set(scroll_offset=new)
            session.refresh()

    def _over(self, payload: _Tile, pos: drag.Point) -> None:
        """The pointer is over the grid: shows the line at the gap it would drop in (none where the drop would not move the tile)."""
        line = self.line
        if line is None or payload.grid_id not in self.grids:
            return
        sizes = self._sizes(payload.grid_id)
        found = None if sizes is None else sizes.drop(payload.index, pos)
        if sizes is None or found is None or drag.move_target(payload.index, found.slot) == payload.index:
            line.hide()
            return
        x = gridview.gap_x(sizes.layout.gap_cell(found.line, found.col), sizes.layout.row_cells(found.line), sizes.box[0], sizes.box[2], sizes.tile_w, sizes.gap, sizes.rtl)
        line.show(x, sizes.box[1] + sizes.layout.line_row(found.line) * sizes.row_h - sizes.offset, sizes.tile_h, vertical=True)

    def _clear_line(self) -> None:
        if self.line is not None:
            self.line.hide()

    def _dropped(self, payload: _Tile, pos: drag.Point) -> None:
        found = self.grids.get(payload.grid_id)
        sizes = self._sizes(payload.grid_id)
        drop = None if found is None or sizes is None else sizes.drop(payload.index, pos)
        if found is not None and drop is not None:
            gridview.reorder(self.view, found[0], payload.index, drag.move_target(payload.index, drop.slot), "pointer")

    def _ended(self, dropped: bool) -> None:
        """Takes down everything the drag showed and gives the pointer back."""
        view = self.view
        if self.ghost is not None:
            self.ghost.hide()
        if self.line is not None:
            self.line.hide()
        self.ghost = self.line = None
        view.timers.cancel("grid-reorder-scroll")
        for undo in self.drag_undos:
            undo()
        self.drag_undos = []
        if self.captured is not None:
            self.captured.release_pointer()
            self.captured = None
        view.__dict__["_grid_dragged"] = True  # the release that follows is not a press on a tile (`gridview.act`)
        self._forget()

    def close(self) -> None:
        if self.session is not None:
            self.session.cancel()
        self._forget()
        for undo in self.undos:
            undo()
        self.undos = []


def wire(view: Any) -> None:
    """After each build: the pointer of every grid that is `reorderable` (a view with none keeps nothing)."""
    state = view.__dict__.get("_grid_drag")
    if state is None:
        state = _GridDrag(view)
        state.rewire()
        if state.grids:  # kept only once a grid is reorderable
            view.__dict__["_grid_drag"] = state
        return
    state.rewire()


def close(view: Any) -> None:
    """When the view closes: ends a drag."""
    state = view.__dict__.get("_grid_drag")
    if state is not None:
        state.close()
