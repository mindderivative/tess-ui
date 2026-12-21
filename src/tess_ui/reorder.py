"""A `Container` or `ScrollView` with `Reorderable: true`: its rows can be moved by the pointer and the keyboard, and the app hears what moved. The shipped `Tabs` and `ChipGroup` views use it.

The rows are the children of the container (a `For` over the app's list keeps each row's identity by its key), or when `Reorder_Items` names them only the children of that name (an indicator or a text field among
them stays out of it). The toolkit never changes the app's list: a move runs `On_Reorder` with `event.from_index`, `event.to_index` (the row's place after it is taken out and put back, so `to_index` is where it
ends up) and `event.reason` (`pointer` or `keyboard`), and the ViewModel changes its list.

The rows lie along an axis, the container's `Flex_Direction` (a `ScrollView` that scrolls sideways: horizontal; no `Flex_Direction` on a `Container`: horizontal, the engine's default). A horizontal row may wrap
onto new lines (a chip group does): the gap is looked for in the line the pointer is nearest to.

Pointer: a press on a row, then moving `DRAG_START_PX` or more, starts a `tess_ui.drag.DragSession` of kind `list-row`; the container captures the pointer, the row shows the dragged state layer, a ghost of the row
follows the pointer, a 2 dp line in `primary` shows the gap the row would go to (across a column, down a row), and the scrolling view (the list itself when it is a `ScrollView`, else the nearest scrolling ancestor)
scrolls along its own axis while the pointer is within 24 dp of its edge. Letting go in the list moves the row;
Escape, or the pointer capture lost, ends the drag and nothing moves. Keyboard: Alt+Up and Alt+Down (a horizontal row: Alt+Left and Alt+Right) on a row (or in it) move it one place, and a live region says
`Moved to position N of M`. Nothing here animates, so reduced motion has nothing to turn off: the rows jump when the app's list changes.

A row that is, or holds, a `Drag_Source` (`tess_ui.dragdrop`) is not moved by the pointer: the nearer of the source and the list takes the press, and a source takes it from the list it is in. Alt+Up and Alt+Down still move the row.

`wire(view)` runs after each build (`ComposedView._sync`); a drag in progress survives it, and ends when its container is gone.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Optional

from tess_ui import a11y, behavior, drag, dragdrop, tokens
from tess_ui.drag import DragSession, DropLine, DropRegistry, DropTarget, Ghost
from tess_ui.i18n import T

__all__ = ["KIND", "announcement", "close", "list_nodes", "wire"]

#: The payload kind of a dragged row.
KIND = "list-row"
_SCROLLERS = ("ScrollView", "VirtualList")
_STEP_KEYS = {"vertical": {"arrow_up": -1, "arrow_down": 1}, "horizontal": {"arrow_left": -1, "arrow_right": 1}}
_TICK_MS = 16


def announcement(position: int, count: int) -> str:
    """What a screen reader is told after a row moved to `position` (from 1) of `count`."""
    return T("Moved to position {position} of {count}", position=position, count=count)


def _axis_of(inst: Any) -> str:
    """The way the rows of a reorderable container lie: `horizontal` for a `ScrollView` that scrolls sideways, else its `Flex_Direction` (`vertical` or, as in the engine, horizontal when it has none)."""
    if inst.widget == "ScrollView":
        if drag.scrolls_sideways(inst):
            return "horizontal"
        return "horizontal" if inst.effective_style().get("flex_direction", "vertical") == "horizontal" else "vertical"
    return "vertical" if inst.effective_style().get("flex_direction", "horizontal") == "vertical" else "horizontal"


class _Row:
    """The payload of a dragged row: which list, which place."""

    def __init__(self, list_id: str, index: int) -> None:
        self.list_id, self.index = list_id, index


class _Reorder:
    def __init__(self, view: Any) -> None:
        self.view = view
        self.registry = DropRegistry()
        self.undos: list[Any] = []
        self.lists: dict[str, tuple[Any, Any]] = {}  # a reorderable container's id -> its instance and its node
        self.axes: dict[str, str] = {}  # and the way its rows lie: `vertical` or `horizontal`
        self.session: Optional[DragSession] = None
        self.session_list: Optional[str] = None
        self.drag_undos: list[Any] = []
        self.ghost: Optional[Ghost] = None
        self.line: Optional[DropLine] = None
        self.source_interaction: Any = None
        self.announcer: Any = None
        self.captured: Any = None
        self.grab: tuple[float, float] = (0.0, 0.0)

    # -- wiring --------------------------------------------------------------------------------------------------------------------

    def rewire(self) -> None:
        for undo in self.undos:
            undo()
        self.undos = []
        self.registry.clear()
        self.lists = {}
        self.axes = {}
        view = self.view
        for inst in view.handle.composition.walk():
            if inst.widget not in ("Container", "ScrollView") or "reorderable" not in inst.props or not inst.value("reorderable") or inst.id not in view._built.outer:
                continue
            node = view._built.outer[inst.id]
            self.lists[inst.id] = (inst, node)
            self.axes[inst.id] = _axis_of(inst)
            self.undos.append(self.registry.add(self._target(inst.id)))
            for event, fn in (("pointer_down", self._down), ("pointer_move", self._move), ("pointer_up", self._up), ("pointer_cancel", self._cancel), ("pointer_leave", self._left), ("key_down", self._key)):
                self.undos.append(view._listen(node, event, lambda e, fn=fn, key=inst.id: fn(key, e)))
        if self.session is not None and (self.session_list not in self.lists or self.session.source != self.lists[self.session_list][1]):
            self.session.cancel()  # the container it was dragging in is gone

    def _target(self, list_id: str) -> DropTarget:
        def rect() -> Optional[drag.Rect]:
            found = self.lists.get(list_id)
            if found is None:
                return None
            box = drag.rect_of(found[1])
            view_box = self._viewport(found[0])
            if box is None:
                return None
            if view_box is not None:  # only the part of the list that shows
                left, top = max(box[0], view_box[0]), max(box[1], view_box[1])
                right, bottom = min(box[0] + box[2], view_box[0] + view_box[2]), min(box[1] + box[3], view_box[1] + view_box[3])
                box = (left, top, max(0.0, right - left), max(0.0, bottom - top))
            return drag.inflate(box, drag.AUTOSCROLL_ZONE)  # a pointer a little outside still means the nearest end, and is what scrolls the list

        return DropTarget(rect=rect, kinds=(KIND,), accepts=lambda payload, pos: isinstance(payload, _Row) and payload.list_id == list_id,
                          on_over=lambda payload, pos: self._over(payload, pos), on_leave=self._clear_line,
                          on_drop=lambda payload, pos: self._dropped(payload, pos))

    # -- rows ----------------------------------------------------------------------------------------------------------------------

    def _rows(self, list_id: str) -> list[tuple[Any, Any]]:
        inst, _ = self.lists[list_id]
        outer = self.view._built.outer
        named = inst.value("reorder_items") if "reorder_items" in inst.props else ""
        return [(child, outer[child.id]) for child in inst.children if child.id in outer and (not named or child.name == named)]

    def _rects(self, list_id: str) -> Optional[list[drag.Rect]]:
        """Where every row is now, or None when there are none or one has not been laid out."""
        boxes = [drag.rect_of(node) for _, node in self._rows(list_id)]
        found = [b for b in boxes if b is not None]
        return found if found and len(found) == len(boxes) else None

    def _index_of(self, rows: list[tuple[Any, Any]], node: Any) -> Optional[int]:
        while node is not None:
            for i, (_, row_node) in enumerate(rows):
                if row_node == node:
                    return i
            node = node.parent()
        return None

    def _viewport(self, inst: Any) -> Optional[drag.Rect]:
        scroller = self._scroller(inst)
        return None if scroller is None else drag.rect_of(self.view._built.outer[scroller.id])

    def _scroller(self, inst: Any) -> Optional[Any]:
        """What scrolls the list: itself when it is a `ScrollView`, else the nearest scrolling ancestor."""
        above = inst if inst.widget == "ScrollView" and inst.id in self.view._built.outer else inst.parent
        while above is not None:
            if above.widget in _SCROLLERS and above.id in self.view._built.outer:
                return above
            above = above.parent
        return None

    # -- keys ----------------------------------------------------------------------------------------------------------------------

    def _key(self, list_id: str, event: Any) -> None:
        if list_id not in self.lists:
            return
        if self.session is not None:
            return
        step = _STEP_KEYS[self.axes[list_id]].get(getattr(event, "key", "") or "")
        if step is None or not getattr(event, "alt", False) or getattr(event, "ctrl", False) or getattr(event, "meta", False) or getattr(event, "shift", False):
            return
        target = getattr(event, "target", None)
        try:
            if target is not None and target.get("kind") == "text_input":
                return
        except (AttributeError, ValueError):
            pass
        rows = self._rows(list_id)
        index = self._index_of(rows, target)
        if index is None or not 0 <= index + step < len(rows):
            return
        self._commit(list_id, index, index + step, "keyboard")

    # -- pointer -------------------------------------------------------------------------------------------------------------------

    def _down(self, list_id: str, event: Any) -> None:
        if self.session is not None and self.session.active:
            return
        self._forget()  # a press that never came to anything (its release went elsewhere) is not a drag to carry on with
        if getattr(event, "button", "primary") not in (None, "primary") or event.window_x is None or event.window_y is None:
            return
        target = event.target
        try:
            if target is not None and target.get("kind") == "text_input":
                return
        except (AttributeError, ValueError):
            pass
        rows = self._rows(list_id)
        index = self._index_of(rows, target)
        if index is None or rows[index][0].id in self.view._disabled_on:
            return
        inst, node = self.lists[list_id]
        if dragdrop.source_within(self.view, target, node):  # a `Drag_Source` in the row (or the list itself) is nearer than the list: the press is its drag
            return
        self.session_list = list_id
        self.session = DragSession(KIND, _Row(list_id, index), node, (float(event.window_x), float(event.window_y)), self.registry,
                                   threshold=tokens.DRAG_START_PX, on_start=self._started, on_end=self._ended)

    def _move(self, list_id: str, event: Any) -> None:
        session = self.session
        if session is None or self.session_list != list_id or event.window_x is None or event.window_y is None:
            return
        if session.move(float(event.window_x), float(event.window_y)) and self.ghost is not None:
            self._follow()

    def _up(self, list_id: str, event: Any) -> None:
        session = self.session
        if session is None or self.session_list != list_id:
            return
        if event.window_x is not None and event.window_y is not None and session.active:
            session.move(float(event.window_x), float(event.window_y))
        if session.active:
            session.drop()
        else:
            self._forget()

    def _left(self, list_id: str, event: Any) -> None:
        """The pointer left the container with the button down and the drag not begun: it is not going to be one (a drag that has begun holds the pointer)."""
        session = self.session
        if session is not None and not session.active and self.session_list == list_id and getattr(event, "target", None) in (None, self.lists[list_id][1]):
            self._forget()

    def _cancel(self, list_id: str, event: Any = None) -> None:
        if self.session is not None and self.session_list == list_id:
            self.session.cancel()
            self._forget()

    def _forget(self) -> None:
        self.session = None
        self.session_list = None

    # -- the drag ------------------------------------------------------------------------------------------------------------------

    def _started(self) -> None:
        """Past the threshold: captures the pointer and shows what a drag shows. Every layout value is read first."""
        view, session = self.view, self.session
        assert session is not None and self.session_list is not None
        list_id = self.session_list
        inst, node = self.lists[list_id]
        rows = self._rows(list_id)
        payload: _Row = session.payload
        if payload.index >= len(rows):  # the list changed under the press
            session.cancel()
            self._forget()
            return
        row_inst, row_node = rows[payload.index]
        box = drag.rect_of(row_node)
        scheme = view._scheme or tokens.BASELINE
        label = view._item_label(row_inst, row_node)
        text = view._tip_text("body_large")
        interaction = view._interactions.get(row_inst.id)
        # all read; now write
        self.source_interaction = interaction
        if interaction is not None:
            interaction.set_dragged(True)
        if box is not None:
            fill = scheme["surface_container_high"]
            self.ghost = Ghost(view.window, (box[2], box[3]), (*fill[:3], 235), label, scheme["on_surface"], text)
            self.grab = (session.origin[0] - box[0], session.origin[1] - box[1])
        else:
            self.ghost, self.grab = None, (0.0, 0.0)
        self.line = DropLine(view.window, scheme["primary"])
        node.capture_pointer()
        self.captured = node
        self.drag_undos = [view._listen(view.window.root, "key_down", self._escape)]
        view.timers.every(_TICK_MS, self._tick, name="reorder-scroll")
        if self.ghost is not None:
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
        """While the pointer rests near the edge of the scrolling viewport, scrolls it; then looks again at what is under the pointer."""
        session, list_id = self.session, self.session_list
        if session is None or list_id not in self.lists or not session.active:
            return
        inst = self.lists[list_id][0]
        scroller = self._scroller(inst)
        if scroller is None:
            return
        outer = self.view._built.outer[scroller.id]
        box = drag.rect_of(outer)
        if box is None:
            return
        sideways = drag.scrolls_sideways(scroller)
        step = drag.edge_step(session.pos[0], box[0], box[0] + box[2]) if sideways else drag.edge_step(session.pos[1], box[1], box[1] + box[3])
        if not step:
            return
        before = float(outer.get("scroll_offset") or 0.0)
        outer.set(scroll_offset=max(0.0, before + step))
        if float(outer.get("scroll_offset") or 0.0) != before:
            session.refresh()

    def _over(self, payload: _Row, pos: drag.Point) -> None:
        """The pointer is over the list: shows the line in the gap it would drop in (none when the drop would not move the row)."""
        line = self.line
        if line is None or payload.list_id not in self.lists:
            return
        rects = self._rects(payload.list_id)
        list_box = drag.rect_of(self.lists[payload.list_id][1])
        if rects is None or list_box is None:
            line.hide()
            return
        axis = self.axes[payload.list_id]
        slot, x, y, length = drag.gap_at(rects, pos, axis, (list_box[0], list_box[2]))
        if drag.move_target(payload.index, slot) == payload.index:
            line.hide()
            return
        line.show(x, y, length, vertical=axis == "horizontal")

    def _clear_line(self) -> None:
        if self.line is not None:
            self.line.hide()

    def _dropped(self, payload: _Row, pos: drag.Point) -> None:
        if payload.list_id not in self.lists:
            return
        rects = self._rects(payload.list_id)
        if rects is None:
            return
        slot = drag.gap_at(rects, pos, self.axes[payload.list_id])[0]
        self._commit(payload.list_id, payload.index, drag.move_target(payload.index, slot), "pointer")

    def _ended(self, dropped: bool) -> None:
        """Takes down everything the drag showed and gives the pointer back."""
        view = self.view
        if self.ghost is not None:
            self.ghost.hide()
        if self.line is not None:
            self.line.hide()
        self.ghost = self.line = None
        if self.source_interaction is not None:
            self.source_interaction.set_dragged(False)
            self.source_interaction = None
        view.timers.cancel("reorder-scroll")
        for undo in self.drag_undos:
            undo()
        self.drag_undos = []
        if self.captured is not None:
            self.captured.release_pointer()
            self.captured = None
        self._forget()

    # -- the move ------------------------------------------------------------------------------------------------------------------

    def _commit(self, list_id: str, source: int, to: int, reason: str) -> None:
        """Tells the app (`On_Reorder`) that row `source` goes to place `to`, and the live region where it went. No move, no call."""
        inst, _ = self.lists[list_id]
        if source == to or "on_reorder" not in inst.handlers or inst.id in self.view._disabled_on:
            return
        count = len(self._rows(list_id))
        told = SimpleNamespace(from_index=source, to_index=to, reason=reason)
        self.view._firing.append(inst)
        try:
            with behavior.caused_by(reason, inst.id):
                inst.fire("on_reorder", told)
        finally:
            self.view._firing.pop()
        self.announce(announcement(to + 1, count))

    def announce(self, text: str) -> None:
        """Says `text` through a polite live region (a layer of its own that is there as long as the view is)."""
        window = self.view.window
        if self.announcer is None:
            node = window.create("box", position="absolute", x=0.0, y=0.0, width=1.0, height=1.0, hit_testable=False)
            a11y.describe(node, role="status", live="polite", label=text)
            window.show_layer(node, modal=False, dismissible=False)
            self.announcer = node
        else:
            a11y.describe(self.announcer, label=text)

    def close(self) -> None:
        if self.session is not None:
            self.session.cancel()
        self._forget()
        for undo in self.undos:
            undo()
        self.undos = []
        if self.announcer is not None:
            self.view.window.hide_layer(self.announcer)
            self.announcer = None


def _state_of(view: Any) -> _Reorder:
    state = view.__dict__.get("_reorder")
    if state is None:
        state = view.__dict__["_reorder"] = _Reorder(view)
    return state


def list_nodes(view: Any) -> list[Any]:
    """The nodes of the view's reorderable containers (what `tess_ui.dragdrop` looks for above a press, to know a row of a list is nearer than a drag source further up)."""
    state = view.__dict__.get("_reorder")
    return [] if state is None else [node for _, node in state.lists.values()]


def wire(view: Any) -> None:
    """After each build: the keys and the pointer of every container that is `reorderable`."""
    _state_of(view).rewire()


def close(view: Any) -> None:
    """When the view closes: ends a drag and takes the live region down."""
    state = view.__dict__.get("_reorder")
    if state is not None:
        state.close()
