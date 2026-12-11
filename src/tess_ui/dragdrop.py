"""Drag and drop inside the app: a node with `Drag_Source: true` is picked up with the pointer, a node with `Drop_Target: true` takes what it is told it may, and the ViewModel does what the drop means.

A source gives the thing a `Drag_Kind` (a string: `"file-row"`) and a `Drag_Payload` (an expression, read when the press is made: the row's own data, an id). A target lists the kinds it takes in `Drop_Accepts` (a target with none takes nothing)
and runs `On_Drop` with the payload. The toolkit never changes the app's data: the source stays where it is, and what a drop means is the handler's. Both are on `Container`, `Rect`, `ScrollView` and `VirtualList`; for a text or a picture
put the source on a container around it. It is the same `tess_ui.drag.DragSession` a reorderable list uses, with more than one target.

Events (each `event` has `payload`, `kind`, `x`, `y` (window coordinates) and `source` (the id of the source node)):

- `On_Drag_Start` on the source, once the pointer has moved `DRAG_START_PX` from the press (a plain click is never a drag).
- `On_Drag_Over` on a target that takes the kind, on every pointer move over it (`event.local_x` and `event.local_y` are from its top left corner). It need return nothing.
- `On_Drop` on the target the pointer is let go over, once, with `event.local_x` and `event.local_y` too.
- `On_Drag_End` on the source, once, whatever the end: `event.dropped` is true when a target took it, `event.cancelled` the other way. After a drop it runs after `On_Drop`.

Feedback: the source shows the dragged state layer and a ghost of itself follows the pointer; a target that takes the kind and is under the pointer shows a 2 dp outline in `primary` with a 12% fill; over a target that does not take the kind (or is disabled) nothing
highlights, the ghost dims and the pointer is `not_allowed`, and letting go there drops nowhere. Over no target at all a drop is a cancel as well. Escape, or the pointer capture lost, cancels: `On_Drag_End` with `cancelled` and no `On_Drop`. Any `ScrollView` or `VirtualList` scrolls
along its axis while the pointer is in it within 24 dp of its edge. A disabled source or target takes no part.

A row of a `Reorderable` container that holds a source is not moved by the pointer (the nearer of the two takes the press); Alt+Up and Alt+Down still move it.

There is no keyboard drag: an app offers the same action as a command (a menu item, a shortcut) for a user who cannot drag.

`wire(view)` runs after each build (`ComposedView._sync`); a drag in progress survives it, and ends when its source is gone.
"""

from __future__ import annotations

from collections.abc import Callable
from types import SimpleNamespace
from typing import Any, Optional

from tess_ui import behavior, drag, tokens
from tess_ui.drag import DragSession, DropOutline, DropRegistry, DropTarget, Ghost

__all__ = ["GHOST_MAX", "close", "source_within", "wire"]

#: The most (dp) wide and tall the ghost of a source is: a whole panel dragged is not drawn over the screen.
GHOST_MAX = (360.0, 80.0)
#: How much of itself the ghost shows over a target that does not take what it carries.
REFUSED_OPACITY = 0.5
_SCROLLERS = ("ScrollView", "VirtualList")
_TICK_MS = 16


def _on(inst: Any, name: str) -> bool:
    return name in inst.props and bool(inst.value(name))


class _DragDrop:
    def __init__(self, view: Any) -> None:
        self.view = view
        self.registry = DropRegistry()
        self.undos: list[Any] = []
        self.sources: dict[str, tuple[Any, Any]] = {}  # a source's id -> its instance and its node
        self.targets: dict[str, tuple[Any, Any]] = {}  # a target's id -> its instance and its node
        self.rects: dict[str, Callable[[], Optional[drag.Rect]]] = {}  # and where the part of it that shows is
        self.session: Optional[DragSession] = None
        self.session_source: Optional[str] = None
        self.session_inst: Any = None
        self.drag_undos: list[Any] = []
        self.ghost: Optional[Ghost] = None
        self.outline: Optional[DropOutline] = None
        self.captured: Any = None
        self.source_interaction: Any = None
        self.cursor_before: Any = None
        self.refused = False
        self.grab: tuple[float, float] = (0.0, 0.0)
        self.pending: Optional[SimpleNamespace] = None  # what `On_Drag_End` is told after a drop, held until `On_Drop` has run

    # -- wiring --------------------------------------------------------------------------------------------------------------------

    def rewire(self) -> None:
        for undo in self.undos:
            undo()
        self.undos = []
        self.registry.clear()
        self.sources = {}
        self.targets = {}
        self.rects = {}
        view = self.view
        outer = view._built.outer
        for inst in view.handle.composition.walk():
            if inst.id not in outer:
                continue
            if _on(inst, "drag_source"):
                if "drag_kind" not in inst.props or not str(inst.value("drag_kind")):
                    raise ValueError(f"{inst.id}: a Drag_Source needs a Drag_Kind (the text a Drop_Accepts names)")
                node = outer[inst.id]
                self.sources[inst.id] = (inst, node)
                for event, fn in (("pointer_down", self._down), ("pointer_move", self._move), ("pointer_up", self._up), ("pointer_cancel", self._cancel), ("pointer_leave", self._left)):
                    self.undos.append(view._listen(node, event, lambda e, fn=fn, key=inst.id: fn(key, e)))
            if _on(inst, "drop_target"):
                self.targets[inst.id] = (inst, outer[inst.id])
                self.undos.append(self.registry.add(self._target(inst)))
        if self.session is not None and (self.session_source not in self.sources or self.session.source != self.sources[self.session_source][1]):
            self._cancel_drag()  # the source it was dragging is gone

    def _target(self, inst: Any) -> DropTarget:
        tid = inst.id
        accepted = inst.value("drop_accepts") if "drop_accepts" in inst.props else None
        kinds = tuple(str(k) for k in (accepted or ()))

        def rect() -> Optional[drag.Rect]:
            found = self.targets.get(tid)
            if found is None:
                return None
            box = drag.rect_of(found[1])
            above = found[0].parent  # only the part of it that shows: every scrolling ancestor's viewport clips it
            while box is not None and above is not None:
                if above.widget in _SCROLLERS and above.id in self.view._built.outer:
                    view_box = drag.rect_of(self.view._built.outer[above.id])
                    if view_box is not None:
                        left, top = max(box[0], view_box[0]), max(box[1], view_box[1])
                        right, bottom = min(box[0] + box[2], view_box[0] + view_box[2]), min(box[1] + box[3], view_box[1] + view_box[3])
                        box = (left, top, max(0.0, right - left), max(0.0, bottom - top))
                above = above.parent
            return box

        self.rects[tid] = rect
        return DropTarget(rect=rect, kinds=kinds, accepts=lambda payload, pos: tid in self.targets and tid not in self.view._disabled_on,
                          on_over=lambda payload, pos: self._over(tid, payload, pos), on_leave=self._clear_outline,
                          on_drop=lambda payload, pos: self._drop(tid, payload, pos))

    # -- pointer -------------------------------------------------------------------------------------------------------------------

    def _down(self, source_id: str, event: Any) -> None:
        if self.session is not None and self.session.active:
            return
        if getattr(event, "button", "primary") not in (None, "primary") or event.window_x is None or event.window_y is None or source_id not in self.sources:
            return
        target = event.target
        try:
            if target is not None and target.get("kind") == "text_input":
                return
        except (AttributeError, ValueError):
            pass
        if target is not None and self._owner(target) != source_id:
            return  # a source nearer to the press (or a reorderable row) has it, and has made its session
        self._forget()  # a press that never came to anything (its release went elsewhere) is not a drag to carry on with
        inst, node = self.sources[source_id]
        if inst.id in self.view._disabled_on:
            return
        self.session_source, self.session_inst = source_id, inst
        self.session = DragSession(str(inst.value("drag_kind")), inst.value("drag_payload") if "drag_payload" in inst.props else None, node,
                                   (float(event.window_x), float(event.window_y)), self.registry, threshold=tokens.DRAG_START_PX, on_start=self._started, on_end=self._ended)

    def _owner(self, target: Any) -> Optional[str]:
        """Whose press this is: the id of the nearest source at or above `target`, or None when a row of a reorderable list is nearer (the list takes it)."""
        from tess_ui import reorder

        lists = reorder.list_nodes(self.view)
        node = target
        while node is not None:
            for sid, (_, source_node) in self.sources.items():
                if source_node == node:
                    return sid
            if any(node == each for each in lists):
                return None
            node = node.parent()
        return None

    def _move(self, source_id: str, event: Any) -> None:
        session = self.session
        if session is None or self.session_source != source_id or event.window_x is None or event.window_y is None:
            return
        if session.move(float(event.window_x), float(event.window_y)) and self.session is session:
            self._follow()
            self._judge()

    def _up(self, source_id: str, event: Any) -> None:
        session = self.session
        if session is None or self.session_source != source_id:
            return
        if event.window_x is not None and event.window_y is not None and session.active:
            session.move(float(event.window_x), float(event.window_y))
        if session.active:
            session.drop()
        else:
            self._forget()

    def _left(self, source_id: str, event: Any) -> None:
        """The pointer left the source with the button down and the drag not begun: it is not going to be one (a drag that has begun holds the pointer)."""
        session = self.session
        if session is not None and not session.active and self.session_source == source_id and getattr(event, "target", None) in (None, self.sources[source_id][1]):
            self._forget()

    def _cancel(self, source_id: str, event: Any = None) -> None:
        if self.session is not None and self.session_source == source_id:
            self._cancel_drag()

    def _forget(self) -> None:
        self.session = None
        self.session_source = None
        self.session_inst = None

    # -- the drag ------------------------------------------------------------------------------------------------------------------

    def _started(self) -> None:
        """Past the threshold: captures the pointer and shows what a drag shows. Every layout value is read first."""
        view, session, inst = self.view, self.session, self.session_inst
        assert session is not None and inst is not None and self.session_source is not None
        node = self.sources[self.session_source][1]
        box = drag.rect_of(node)
        scheme = view._scheme or tokens.BASELINE
        label = view._item_label(inst, node)
        text = view._tip_text("body_large")
        interaction = view._interactions.get(inst.id)
        try:
            self.cursor_before = node.get("cursor")
        except (AttributeError, ValueError):
            self.cursor_before = None
        # all read; now write
        self.refused = False
        self.source_interaction = interaction
        if interaction is not None:
            interaction.set_dragged(True)
        if box is not None:
            size = (min(box[2], GHOST_MAX[0]), min(box[3], GHOST_MAX[1]))
            fill = scheme["surface_container_high"]
            self.ghost = Ghost(view.window, size, (*fill[:3], 235), label, scheme["on_surface"], text)
            self.grab = (min(max(session.origin[0] - box[0], 0.0), size[0] - 1.0), min(max(session.origin[1] - box[1], 0.0), size[1] - 1.0))
        else:
            self.ghost, self.grab = None, (0.0, 0.0)
        self.outline = DropOutline(view.window, scheme["primary"])
        node.capture_pointer()
        self.captured = node
        self.drag_undos = [view._listen(view.window.root, "key_down", self._escape)]
        view.timers.every(_TICK_MS, self._tick, name="dragdrop-scroll")
        self._follow()
        self._fire(inst, "on_drag_start", self._told(session.payload, session.kind, session.pos, self.session_source))

    def _escape(self, event: Any) -> None:
        if getattr(event, "key", None) == "escape" and self.session is not None:
            self._cancel_drag()

    def _cancel_drag(self) -> None:
        if self.session is not None:
            self.session.cancel()
        self._forget()

    def _follow(self) -> None:
        if self.ghost is not None and self.session is not None:
            x, y = self.session.pos
            self.ghost.show(x - self.grab[0], y - self.grab[1])

    def _judge(self) -> None:
        """Over a target that does not take what is carried the drag is not allowed: the ghost dims and the pointer says so. Over one that does, or over none, it is as usual."""
        session = self.session
        if session is None or not session.active:
            return
        refused = session.target is None and any(rect is not None and drag.contains(rect, *session.pos) for rect in (fn() for fn in self.rects.values()))
        if refused == self.refused:
            return
        self.refused = refused
        if self.ghost is not None:
            self.ghost.node.set(opacity=REFUSED_OPACITY if refused else 1.0)
        if self.captured is not None:
            self.captured.set(cursor="not_allowed" if refused else self.cursor_before)

    def _tick(self) -> None:
        """While the pointer rests near the edge of a scrolling view it is in, scrolls it (the innermost one that can); then looks again at what is under the pointer."""
        session = self.session
        if session is None or not session.active:
            return
        view = self.view
        outer = view._built.outer
        pointer = session.pos
        found = []
        for inst in view.handle.composition.walk():
            if inst.widget in _SCROLLERS and inst.id in outer:
                box = drag.rect_of(outer[inst.id])
                if box is not None and drag.contains(box, *pointer):
                    found.append((inst, box))
        for inst, box in reversed(found):
            if drag.scrolls_sideways(inst):
                step = drag.edge_step(pointer[0], box[0], box[0] + box[2])
            else:
                step = drag.edge_step(pointer[1], box[1], box[1] + box[3])
            if not step:
                continue
            node = outer[inst.id]
            before = float(node.get("scroll_offset") or 0.0)
            node.set(scroll_offset=max(0.0, before + step))
            if float(node.get("scroll_offset") or 0.0) != before:
                session.refresh()
                self._judge()
                return

    def _over(self, tid: str, payload: Any, pos: drag.Point) -> None:
        """The pointer is over a target that takes the kind: outlines it and tells it."""
        found, session = self.targets.get(tid), self.session
        if found is None or session is None:
            return
        rect = self.rects[tid]()
        if self.outline is not None and rect is not None:
            self.outline.show(rect)
        self._fire(found[0], "on_drag_over", self._told(payload, session.kind, pos, self.session_source, drag.rect_of(found[1])))

    def _clear_outline(self) -> None:
        if self.outline is not None:
            self.outline.hide()

    def _ended(self, dropped: bool) -> None:
        """Takes down everything the drag showed and gives the pointer back; the source is told how it ended (after the drop, when there is one)."""
        view, session, inst = self.view, self.session, self.session_inst
        assert session is not None and inst is not None
        told = self._told(session.payload, session.kind, session.pos, self.session_source)
        told.dropped, told.cancelled = dropped, not dropped
        if self.ghost is not None:
            self.ghost.hide()
        if self.outline is not None:
            self.outline.hide()
        self.ghost = self.outline = None
        if self.source_interaction is not None:
            self.source_interaction.set_dragged(False)
            self.source_interaction = None
        view.timers.cancel("dragdrop-scroll")
        for undo in self.drag_undos:
            undo()
        self.drag_undos = []
        if self.captured is not None:
            if self.refused:
                self.captured.set(cursor=self.cursor_before)
            self.captured.release_pointer()
            self.captured = None
        self.refused = False
        self._forget()
        if dropped:
            self.pending = SimpleNamespace(inst=inst, told=told)  # `DragSession.drop` runs `On_Drop`'s side next, which tells the source
        else:
            self._fire(inst, "on_drag_end", told, always=True)

    def _drop(self, tid: str, payload: Any, pos: drag.Point) -> None:
        """What the session runs for a drop once it has ended: `On_Drop` on the target, then the source's `On_Drag_End`."""
        pending, self.pending = self.pending, None
        found = self.targets.get(tid)
        try:
            if found is not None and pending is not None:
                self._fire(found[0], "on_drop", self._told(payload, pending.told.kind, pos, pending.told.source, drag.rect_of(found[1])))
        finally:
            if pending is not None:
                self._fire(pending.inst, "on_drag_end", pending.told, always=True)

    def _told(self, payload: Any, kind: str, pos: drag.Point, source: Optional[str], box: Optional[drag.Rect] = None) -> SimpleNamespace:
        told = SimpleNamespace(payload=payload, kind=kind, x=pos[0], y=pos[1], source=source)
        if box is not None:
            told.local_x, told.local_y = pos[0] - box[0], pos[1] - box[1]
        return told

    def _fire(self, inst: Any, event: str, told: SimpleNamespace, always: bool = False) -> None:
        if event not in inst.handlers or (inst.id in self.view._disabled_on and not always):
            return
        self.view._firing.append(inst)
        try:
            with behavior.caused_by("pointer", inst.id):
                inst.fire(event, told)
        finally:
            self.view._firing.pop()

    def close(self) -> None:
        if self.session is not None:
            self._cancel_drag()
        for undo in self.undos:
            undo()
        self.undos = []


def _state_of(view: Any) -> _DragDrop:
    state = view.__dict__.get("_dragdrop")
    if state is None:
        state = view.__dict__["_dragdrop"] = _DragDrop(view)
    return state


def source_within(view: Any, target: Any, stop: Any) -> bool:
    """Whether a `Drag_Source` is at `target` or above it, up to and including the node `stop` (what a reorderable list asks of a press on one of its rows)."""
    state = view.__dict__.get("_dragdrop")
    if state is None or not state.sources:
        return False
    node = target
    while node is not None:
        if any(node == source_node for _, source_node in state.sources.values()):
            return True
        if node == stop:
            return False
        node = node.parent()
    return False


def wire(view: Any) -> None:
    """After each build: the pointer of every `Drag_Source` and the rectangle of every `Drop_Target`."""
    state = view.__dict__.get("_dragdrop")
    if state is None:
        outer = view._built.outer
        if not any(_on(inst, "drag_source") or _on(inst, "drop_target") for inst in view.handle.composition.walk() if inst.id in outer):
            return
        state = _state_of(view)
    state.rewire()


def close(view: Any) -> None:
    """When the view closes: ends a drag."""
    state = view.__dict__.get("_dragdrop")
    if state is not None:
        state.close()
