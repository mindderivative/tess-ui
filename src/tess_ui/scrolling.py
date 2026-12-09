"""What a `ScrollView` adds to `tess_re`'s `scroll_view`: telling a
two-way binding when it scrolls.

Since `tess_re` 0.4.2 (`tess_re` #24) a `scroll_view` does the rest itself: the
arrows, Page Up/Down and Home/End scroll the one around the focused node;
focusing a node scrolls it into view; it answers `scroll_into_view`; and
it fires a `scroll` event (`old_value`/`new_value`) on every change of
offset, from the wheel, the keys, a reveal or a `set`. (M71's `Scroller`
did the keys and reveals itself on 0.4.0-0.4.1; M73 handed them back,
since its `key_down` listener on the scroll view kept every key from
`tess_re`, so a focused child's keys didn't scroll.) A `Scroller` follows
that event, for `two_way: scroll_offset`.

A `VirtualList` builds only the rows in view, so the engine's keys and reveals do not reach a row that is not built: its keys and `scroll_to_index` act on the row
index instead, with the arithmetic below (`offset_for_row`, `page_rows`, `row_after_key`).
"""

from __future__ import annotations

from typing import Any, Callable, Optional

#: Where `offset_for_row` puts the row: the least scroll that shows it, or its start, middle or end at the matching place of the viewport.
ALIGNS = ("nearest", "start", "center", "end")
#: How much of a viewport a Page key keeps in view (the rest is how far it moves).
PAGE_OVERLAP = 0.1


def offset_for_row(index: int, extent: float, viewport: float, offset: float, count: Optional[int] = None, align: str = "nearest") -> float:
    """The scroll offset that shows row `index` of rows `extent` tall in a viewport `viewport` tall scrolled `offset`: `nearest` moves the least that shows the whole
    row (none if it shows already), `start`, `center` and `end` put it there. With `count` rows the result is kept inside the list (0 to its length less the viewport)."""
    if align not in ALIGNS:
        raise ValueError(f"align is one of {', '.join(ALIGNS)}, not {align!r}")
    if index < 0 or extent <= 0 or viewport <= 0:
        return offset
    top, bottom = index * extent, (index + 1) * extent
    if align == "start":
        target = top
    elif align == "end":
        target = bottom - viewport
    elif align == "center":
        target = top - (viewport - extent) / 2
    elif top < offset:
        target = top
    elif bottom > offset + viewport:
        target = bottom - viewport
    else:
        target = offset
    if count is None:
        return target
    return min(max(target, 0.0), max(count * extent - viewport, 0.0))


def page_rows(viewport: float, extent: float) -> int:
    """How many rows a Page key moves: a viewport less 10 percent, in rows, rounded down (at least one)."""
    if extent <= 0:
        return 1
    return max(1, int(viewport * (1.0 - PAGE_OVERLAP) / extent + 1e-9))


def row_after_key(key: str, active: int, count: int, page: int) -> Optional[int]:
    """The row a key makes the active one of a list of `count` rows, the one before it being `active` (-1: none): Up and Down by one, Page Up and Page Down by `page`,
    Home and End to the ends; never past them. `None` for a key that moves nothing (or a list with no rows)."""
    if count <= 0:
        return None
    if key == "home":
        return 0
    if key == "end":
        return count - 1
    step = {"arrow_up": -1, "arrow_down": 1, "page_up": -page, "page_down": page}.get(key)
    if step is None:
        return None
    return min(max(active + step, 0), count - 1)


class Scroller:
    """One `ScrollView`'s offset, followed: `node` is its `scroll_view`.
    `listen(node, event, fn)` is the owning view's shared dispatcher;
    `detach()` stops it."""

    def __init__(self, node: Any, listen: Callable[..., Callable[[], None]]) -> None:
        self.node = node
        self._followers: list[Callable[[float], Any]] = []
        self._undo = listen(node, "scroll", self._scrolled)

    @property
    def offset(self) -> float:
        return float(self.node.get("scroll_offset"))

    def on_scroll(self, fn: Callable[[float], Any]) -> Callable[[], None]:
        """Calls `fn(offset)` after each change of offset; returns the undo."""
        self._followers.append(fn)
        return lambda: self._followers.remove(fn) if fn in self._followers else None

    def detach(self) -> None:
        self._undo()
        self._followers = []

    def _scrolled(self, event: Any) -> None:
        offset = float(event.new_value)
        for fn in list(self._followers):
            fn(offset)
