"""The drag session: what a drag that moves something inside the app is made of, so that a list that reorders its rows and (later) a drop target that takes a typed payload share it.

`DragSession` has no window and no clock. A drag source makes one when the pointer goes down on it, holding the `payload` (any object) and its `kind` (a string a target names to say what it takes),
and feeds it the pointer: `move(x, y)` does nothing until the pointer is `threshold` away from where it went down (the toolkit's `DRAG_START_PX`), then the session is active (`on_start` runs once) and each
move looks for the target under the pointer. `drop()` hands the payload to that target; `cancel()` (Escape, lost capture) hands it to nobody. `on_end(dropped)` runs once either way.

The source keeps the pointer captured, so the session does the hit testing itself against the `DropTarget`s of a `DropRegistry`: a target's rectangle is read once per move (`rect()`, in window coordinates) and the
last registered target that contains the pointer, takes the payload's kind and `accepts` it, is the one. A target hears `on_over(payload, pos)` on every move over it and `on_leave()` when the pointer goes to
another target, off all of them, or the session ends.

The functions are the arithmetic of a column or a row of items and need nothing else: `slot_at` (the gap between rows of a column the pointer is nearest), `flow_lines` and `gap_at` (the same for a row, which may wrap onto new lines, and for either), `move_target` (the index a move to a gap is, once the item has left its
place), `edge_step` (how far to scroll for a pointer near the edge of a viewport), `exceeds` (the drag threshold). `Ghost`, `DropLine` and `DropOutline` are the nodes a drag shows, each a layer of its own in the window.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any, Optional

from tess_ui import tokens

__all__ = ["AUTOSCROLL_MAX", "AUTOSCROLL_ZONE", "DragSession", "DropLine", "DropOutline", "DropRegistry", "DropTarget", "Ghost", "contains", "edge_step", "exceeds", "flow_lines", "gap_at", "inflate", "move_target", "rect_of",
           "scrolls_sideways", "slot_at"]

#: How near (dp) to the edge of a scrolling viewport the pointer starts a drag scrolling it.
AUTOSCROLL_ZONE = 24.0
#: The most (dp) a drag scrolls in one tick, at the edge itself or beyond it.
AUTOSCROLL_MAX = 16.0
#: The drop indicator's thickness (dp).
LINE_THICKNESS = 2.0

Point = tuple[float, float]
Rect = tuple[float, float, float, float]


def rect_of(node: Any) -> Optional[Rect]:
    """Where a node is laid out, `(x, y, width, height)` in window coordinates, or `None` before its first layout."""
    x, y, w, h = (node.get(k) for k in ("layout_x", "layout_y", "layout_width", "layout_height"))
    if None in (x, y, w, h):
        return None
    return float(x), float(y), float(w), float(h)


def scrolls_sideways(scroller: Any) -> bool:
    """Whether a scrolling view (its instance) scrolls along x."""
    try:
        return bool(scroller.value("orientation") == "horizontal")
    except KeyError:
        return False


def contains(rect: Rect, x: float, y: float) -> bool:
    """Whether the point is inside `rect` (`x, y, width, height`), its top and left edges in, its bottom and right edges out."""
    return rect[0] <= x < rect[0] + rect[2] and rect[1] <= y < rect[1] + rect[3]


def inflate(rect: Rect, by: float) -> Rect:
    """`rect` grown by `by` on every side."""
    return rect[0] - by, rect[1] - by, rect[2] + 2 * by, rect[3] + 2 * by


def exceeds(origin: Point, now: Point, threshold: float) -> bool:
    """Whether the pointer is `threshold` or more from `origin` (a straight line, not by axis)."""
    return math.hypot(now[0] - origin[0], now[1] - origin[1]) >= threshold


def slot_at(spans: Sequence[tuple[float, float]], pointer: float) -> int:
    """The gap of a column of rows the pointer is nearest, as the index of the row after the gap (`len(spans)` is the gap after the last): a row is passed once the pointer is below its middle.
    `spans` are the rows' `(top, height)` from the first to the last."""
    return sum(1 for top, height in spans if pointer > top + height / 2)


def move_target(source: int, slot: int) -> int:
    """The index row `source` has once it is taken out and put into gap `slot` (as `slot_at` counts them): the same as `source` when the gap is right before or after it, so nothing moves."""
    return slot - 1 if slot > source else slot


def flow_lines(rects: Sequence[Rect]) -> list[tuple[int, int]]:
    """The lines a row of items that may wrap is laid out in, as `(first, stop)` index ranges from the first item to the last: an item starts a new line when its top is at or below the bottom of the line so far.
    A row that does not wrap is one line."""
    lines: list[tuple[int, int]] = []
    first, bottom = 0, 0.0
    for i, (_, top, _, height) in enumerate(rects):
        if i and top >= bottom - 0.5:
            lines.append((first, i))
            first, bottom = i, top + height
        else:
            bottom = top + height if not i else max(bottom, top + height)
    if rects:
        lines.append((first, len(rects)))
    return lines


def gap_at(rects: Sequence[Rect], pos: Point, axis: str = "vertical", across: tuple[float, float] = (0.0, 0.0)) -> tuple[int, float, float, float]:
    """The gap among items the pointer at `pos` is nearest, as `(slot, x, y, length)`: `slot` is the index of the item after the gap (`len(rects)` is the gap after the last; `move_target` turns it into an
    index), and the indicator for it is a line of `length` at `(x, y)`: across the column (a horizontal line, `across` being its `(left, width)`) for the `vertical` axis, along the height of the
    line the gap is in (a vertical line) for the `horizontal` axis. An item is passed once the pointer is beyond its middle. A horizontal row may wrap: the line nearest the pointer's height is the one chosen."""
    if axis != "horizontal":
        slot = slot_at([(r[1], r[3]) for r in rects], pos[1])
        y = rects[slot][1] if slot < len(rects) else (rects[-1][1] + rects[-1][3] if rects else 0.0)
        return slot, across[0], y, across[1]
    lines = flow_lines(rects)
    if not lines:
        return 0, across[0], 0.0, 0.0

    def reach(line: tuple[int, int]) -> float:
        top, bottom = min(r[1] for r in rects[line[0]:line[1]]), max(r[1] + r[3] for r in rects[line[0]:line[1]])
        return max(top - pos[1], pos[1] - bottom, 0.0)

    first, stop = min(lines, key=reach)
    slot = first + sum(1 for r in rects[first:stop] if pos[0] > r[0] + r[2] / 2)
    if slot >= stop:
        x = rects[stop - 1][0] + rects[stop - 1][2]
    elif slot == first:
        x = rects[slot][0]
    else:
        x = (rects[slot - 1][0] + rects[slot - 1][2] + rects[slot][0]) / 2
    top = min(r[1] for r in rects[first:stop])
    return slot, x, top, max(r[1] + r[3] for r in rects[first:stop]) - top


def edge_step(pointer: float, low: float, high: float, zone: float = AUTOSCROLL_ZONE, top_speed: float = AUTOSCROLL_MAX) -> float:
    """How far to scroll for a pointer at `pointer` in a viewport from `low` to `high`: 0 further than `zone` from both edges, growing to `top_speed` at the edge and past it; negative near
    `low` (scroll back), positive near `high`. A viewport smaller than two zones scrolls by the nearer edge."""
    if zone <= 0:
        return 0.0
    from_low, from_high = pointer - low, high - pointer
    if from_low < zone and from_low <= from_high:
        return -top_speed * min(1.0, (zone - from_low) / zone)
    if from_high < zone:
        return top_speed * min(1.0, (zone - from_high) / zone)
    return 0.0


@dataclass(eq=False)
class DropTarget:
    """Something a payload can be dropped on. `rect()` is where it is now in window coordinates (`None`: not now); `kinds` are the payload kinds it takes; `accepts` may refuse a payload of a kind it takes."""

    rect: Callable[[], Optional[Rect]]
    kinds: tuple[str, ...]
    on_drop: Callable[[Any, Point], None]
    accepts: Callable[[Any, Point], bool] = lambda payload, pos: True
    on_over: Optional[Callable[[Any, Point], None]] = None
    on_leave: Optional[Callable[[], None]] = None


@dataclass(eq=False)
class DropRegistry:
    """The targets a drag can be dropped on, the one added last on top."""

    targets: list[DropTarget] = field(default_factory=list)

    def add(self, target: DropTarget) -> Callable[[], None]:
        """Registers `target`; returns what takes it out again."""
        self.targets.append(target)
        return lambda: self.targets.remove(target) if target in self.targets else None

    def clear(self) -> None:
        self.targets.clear()

    def hit(self, kind: str, payload: Any, pos: Point, rects: Optional[Iterable[tuple[DropTarget, Optional[Rect]]]] = None) -> Optional[DropTarget]:
        """The topmost target that takes `kind`, accepts `payload` and has `pos` inside its rectangle. `rects` are the rectangles already read, else each target is asked."""
        pairs = list(rects) if rects is not None else [(t, t.rect()) for t in self.targets]
        for target, rect in reversed(pairs):
            if rect is not None and kind in target.kinds and contains(rect, *pos) and target.accepts(payload, pos):
                return target
        return None


class DragSession:
    """One drag, from the press to the drop or the cancel. See the module's note."""

    def __init__(self, kind: str, payload: Any, source: Any, origin: Point, registry: DropRegistry, *, threshold: float = tokens.DRAG_START_PX,
                 on_start: Optional[Callable[[], None]] = None, on_end: Optional[Callable[[bool], None]] = None) -> None:
        self.kind, self.payload, self.source, self.origin = kind, payload, source, origin
        self.registry = registry
        self.threshold = threshold
        self.pos: Point = origin
        self.active = False
        self.finished = False
        self.target: Optional[DropTarget] = None
        self._on_start, self._on_end = on_start, on_end

    def move(self, x: float, y: float) -> bool:
        """The pointer is at `(x, y)` in window coordinates. Returns whether the drag is active (past the threshold)."""
        if self.finished:
            return False
        self.pos = (x, y)
        if not self.active:
            if not exceeds(self.origin, self.pos, self.threshold):
                return False
            self.active = True
            if self._on_start is not None:
                self._on_start()
            if self.finished:  # `on_start` gave the drag up
                return False
        self._hover()
        return True

    def _hover(self) -> None:
        """Finds the target under the pointer (every rectangle is read once, before anything is told) and tells it and the one it replaced."""
        rects = [(target, target.rect()) for target in self.registry.targets]
        found = self.registry.hit(self.kind, self.payload, self.pos, rects)
        if found is not self.target:
            old, self.target = self.target, found
            if old is not None and old.on_leave is not None:
                old.on_leave()
        if found is not None and found.on_over is not None:
            found.on_over(self.payload, self.pos)

    def refresh(self) -> None:
        """Looks again at the same pointer position (what is under it moved: the list scrolled)."""
        if self.active and not self.finished:
            self._hover()

    def drop(self) -> bool:
        """Lets go. Hands the payload to the target under the pointer, if any, and ends; returns whether a target took it. A drag that never passed the threshold drops nowhere."""
        if self.finished:
            return False
        target = self.target if self.active else None
        pos = self.pos
        self._end(dropped=target is not None)
        if target is not None:
            target.on_drop(self.payload, pos)
        return target is not None

    def cancel(self) -> None:
        """Ends the drag with no drop (Escape, the pointer capture lost)."""
        if not self.finished:
            self._end(dropped=False)

    def _end(self, dropped: bool) -> None:
        self.finished = True
        target, self.target = self.target, None
        if target is not None and target.on_leave is not None:
            target.on_leave()
        if self.active and self._on_end is not None:
            self._on_end(dropped)


class Ghost:
    """The dragged thing following the pointer: a layer of its own (nothing the engine has to know about a drag). It is the width and height of what is dragged, `fill` with a `label` in `ink`.
    `show(x, y)` puts its top left corner there; `move` follows; `hide` removes it. Not hit tested and not in the accessibility tree."""

    def __init__(self, window: Any, size: tuple[float, float], fill: tuple[int, ...], label: str = "", ink: tuple[int, ...] = (0, 0, 0, 255), text: Optional[dict[str, Any]] = None,
                 corner: float = 8.0) -> None:
        self.window = window
        self.node = window.create("box", position="absolute", x=0.0, y=0.0, width=float(size[0]), height=float(size[1]), fill=tuple(fill), corner_radius=corner,
                                  align_items="center", padding_left=16.0, padding_right=16.0, hit_testable=False, a11y_hidden=True, shadows=tokens.elevation_shadows(2))
        if label:
            self.node.add_child(window.create("text", text=label, fill=tuple(ink), wrap="none", overflow="ellipsis", **(text or {})))
        self.up = False

    def show(self, x: float, y: float) -> None:
        self.node.set(x=float(x), y=float(y))
        if not self.up:
            self.window.show_layer(self.node, modal=False, dismissible=False)
            self.up = True

    def move(self, x: float, y: float) -> None:
        self.node.set(x=float(x), y=float(y))

    def hide(self) -> None:
        if self.up:
            self.up = False
            self.window.hide_layer(self.node)


class DropLine:
    """The drop indicator between items: a 2 dp line in `color`, a layer of its own: across `[x, x + length)` at `y` for a column, down `[y, y + length)` at `x` for a row. Not hit tested and not in the accessibility tree."""

    def __init__(self, window: Any, color: tuple[int, ...]) -> None:
        self.window = window
        self.node = window.create("box", position="absolute", x=0.0, y=0.0, width=1.0, height=LINE_THICKNESS, fill=tuple(color), corner_radius=LINE_THICKNESS / 2,
                                  hit_testable=False, a11y_hidden=True)
        self.up = False

    def show(self, x: float, y: float, length: float, vertical: bool = False) -> None:
        """The line's middle is at `y` (`x` when `vertical`)."""
        if vertical:
            self.node.set(x=float(x) - LINE_THICKNESS / 2, y=float(y), width=LINE_THICKNESS, height=max(1.0, float(length)))
        else:
            self.node.set(x=float(x), y=float(y) - LINE_THICKNESS / 2, width=max(1.0, float(length)), height=LINE_THICKNESS)
        if not self.up:
            self.window.show_layer(self.node, modal=False, dismissible=False)
            self.up = True

    def hide(self) -> None:
        if self.up:
            self.up = False
            self.window.hide_layer(self.node)


class DropOutline:
    """What shows a container is taking the drag: `primary` at 12% with a 2 dp outline in `primary`, a layer of its own over `rect` (`x, y, width, height`). Not hit tested and not in the accessibility tree."""

    ALPHA = 0x1F
    WIDTH = 2.0

    def __init__(self, window: Any, color: tuple[int, ...]) -> None:
        self.window = window
        r, g, b = color[:3]
        self.node = window.create("box", position="absolute", x=0.0, y=0.0, width=1.0, height=1.0, fill=(r, g, b, self.ALPHA), stroke_width=self.WIDTH, stroke_color=(r, g, b, 0xFF),
                                  corner_radius=4.0, hit_testable=False, a11y_hidden=True)
        self.up = False

    def show(self, rect: Rect) -> None:
        self.node.set(x=float(rect[0]), y=float(rect[1]), width=max(1.0, float(rect[2])), height=max(1.0, float(rect[3])))
        if not self.up:
            self.window.show_layer(self.node, modal=False, dismissible=False)
            self.up = True

    def hide(self) -> None:
        if self.up:
            self.up = False
            self.window.hide_layer(self.node)
