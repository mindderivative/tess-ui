"""A `Tree { Movable: true }` as `treedrag` sees it. The pointer drag, the hover timer, the keys, the announcements and the event are `treedrag`'s, the rules `treemove`'s and the records `treetable.rows_of`'s, so the
two widgets move rows alike. What differs is here: every row of a `Tree` is a node (where a row is comes from its layout, not from arithmetic), what scrolls it is the nearest scrolling view above it, and its cursor is
the keyboard focus.
"""

from __future__ import annotations

from typing import Any, Optional

from tess_ui import direction, drag, tel, tokens, treetable, treewindow
from tess_ui.datatable import _assign, _read
from tess_ui.treedrag import _Geometry, _Host, _keyed

__all__ = ["TreeHost"]

_SCROLLERS = ("ScrollView", "VirtualList")


class _Nodes:
    """The nodes of row instances, each looked up only when asked for."""

    def __init__(self, view: Any, children: list[Any]) -> None:
        self.view, self.children = view, children

    def __len__(self) -> int:
        return len(self.children)

    def __getitem__(self, row: int) -> Any:
        return self.view._built.outer[self.children[row].id]


class _RowNodes(_Geometry):
    """The rows of a Tree where they are laid out. A `y` is handed to the rules in rows: 2.25 is a quarter down the third one."""

    def __init__(self, box: drag.Rect, nodes: Any, indent: float, start: float, rtl: bool) -> None:
        super().__init__(box, indent, start, rtl)
        self.nodes = nodes

    def span(self, row: int) -> tuple[float, float]:
        if row >= len(self.nodes):
            found = drag.rect_of(self.nodes[-1])
            return (0.0, 0.0) if found is None else (found[1] + found[3], 0.0)
        found = drag.rect_of(self.nodes[max(row, 0)])
        return (0.0, 0.0) if found is None else (found[1], found[3])

    def measure(self, y: float) -> tuple[float, float]:
        low, high = 0, len(self.nodes)  # the last row whose top is at or above `y`, by halves: a pointer move does not walk the rows
        while low < high:
            middle = (low + high) // 2
            if self.span(middle)[0] <= y:
                low = middle + 1
            else:
                high = middle
        if not low:
            return -1.0, 1.0
        top, height = self.span(low - 1)
        if height <= 0 or (low == len(self.nodes) and y >= top + height):
            return float(len(self.nodes) + 1), 1.0
        return low - 1 + min((y - top) / height, 0.999), 1.0


class _DataRows(_RowNodes):
    """The rows of a windowed Tree: most are not built, and every row is as tall as the next, so where one is comes from arithmetic."""

    def __init__(self, box: drag.Rect, count: int, top: float, tall: float, indent: float, start: float, rtl: bool) -> None:
        super().__init__(box, range(count), indent, start, rtl)
        self.top, self.tall = top, tall

    def span(self, row: int) -> tuple[float, float]:
        if row >= len(self.nodes):
            return self.top + len(self.nodes) * self.tall, 0.0
        return self.top + max(row, 0) * self.tall, self.tall


class TreeHost(_Host):
    def __init__(self, view: Any, inst: Any, scope: Any) -> None:
        super().__init__(view, inst.id, scope, view._built.outer[inst.id])
        self.inst = inst
        self._kept: Optional[tuple[Any, dict[Any, int]]] = None
        self._kids: Optional[list[Any]] = None
        self._window = treewindow.of(view, inst)

    # -- the records -----------------------------------------------------------------------------------------------------------------

    def fresh(self) -> tuple[Any, dict[Any, int]]:
        rows = treetable.rows_of(self.nodes(), _read(self.scope, "expanded"), "label")
        self._kept = (rows, {r["value"]: i for i, r in enumerate(rows)})
        return self._kept

    def rows(self) -> tuple[Any, dict[Any, int]]:
        return self.fresh() if self._kept is None else self._kept  # a host is made again at each build, so what is kept is what shows

    def nodes(self) -> Any:
        return _read(self.scope, "nodes")

    def column(self) -> str:
        return "label"

    def open(self, rows: Any, index: int, value: Any) -> None:
        held = list(_read(self.scope, "expanded") or ())
        if value in held:
            return
        lazy = tel._tree_to_load(self.nodes(), held, [*held, value])
        _assign(self.scope, "expanded", [*held, value])
        self._kept = self._kids = None
        self.view.tree_load(self.scope, lazy)

    # -- the row nodes ---------------------------------------------------------------------------------------------------------------

    def _children(self) -> list[Any]:
        """The row instances, in the order they show, kept like the records: a pointer move must not walk them."""
        if self._kids is None:
            self._kids = [c for c in self.inst.children if c.name == "row" and c.id in self.view._built.outer]
        return self._kids

    def _row_of(self, row: int) -> Optional[Any]:
        """The built instance of row `row` (its place among the rows that show), none when it is not built."""
        children = self._children()
        if self._window is None:
            return children[row] if row < len(children) else None
        rows = self.rows()[0]
        if not 0 <= row < len(rows):
            return None
        return next((c for c in children if c.value("selection_key") == rows[row]["value"]), None)

    def _scroller(self) -> Optional[Any]:
        above = self.inst.parent
        while above is not None:
            if above.widget in _SCROLLERS and above.id in self.view._built.outer and not drag.scrolls_sideways(above):
                return self.view._built.outer[above.id]
            above = above.parent
        return None

    def geometry(self) -> Optional[_RowNodes]:
        box = drag.rect_of(self.node)
        nodes = _Nodes(self.view, self._children())
        if box is None or not nodes or (self._window is None and len(nodes) != len(self.rows()[0])):
            return None
        top_of_rows = box[1]
        scroller = self._scroller()
        shown = None if scroller is None else drag.rect_of(scroller)
        if shown is not None:  # only the part of the tree that shows
            top = max(box[1], shown[1])
            box = (box[0], top, box[2], max(0.0, min(box[1] + box[3], shown[1] + shown[3]) - top))
        density = _read(self.scope, "density", "")
        if density == "":
            start, indent = 16.0, 24.0  # `TreeNode_Stylesheet`'s own, as `tel._chevron_hit` reads them
        else:
            start, indent = tokens.density_token(density, "row_padding_x"), tokens.density_token(density, "tree_indent")
        rtl = direction.is_rtl(self.node)
        if self._window is None:
            sizes = _RowNodes(box, nodes, indent, start, rtl)
        else:
            sizes = _DataRows(box, len(self.rows()[0]), top_of_rows, treewindow.row_height(self.scope), indent, start, rtl)
        if shown is not None:
            sizes.view_span = (shown[0], shown[0] + shown[2])
        return sizes

    def draggable(self, row: int, along: float) -> bool:
        rows, _places = self.rows()
        inst = self._row_of(row)
        if inst is None or inst.id in self.view._disabled_on:
            return False
        meta = rows[row]["tree"]
        return not (meta["branch"] and tel._chevron_hit(along, meta["level"], _read(self.scope, "density", "")))

    def grab(self, row: int, sizes: Any) -> tuple[float, float, float]:
        inst = self._row_of(row)
        found = (None if inst is None else drag.rect_of(self.view._built.outer[inst.id])) or sizes.box
        return found[0], found[2], found[3]

    def mark(self, value: Any) -> None:
        held = self.view._interactions.get(self.view.__dict__.pop("_tree_marked", ""))  # none when its row is gone
        if held is not None:
            held.set_dragged(False)
        if value is None:
            return
        row = self.rows()[1].get(value)
        inst = None if row is None else self._row_of(row)
        if inst is None:
            return
        found = self.view._interactions.get(inst.id)
        if found is not None:
            found.set_dragged(True)
            self.view.__dict__["_tree_marked"] = inst.id

    def remark(self, value: Any) -> None:
        self.mark(value)

    def scroll(self, y: float) -> bool:
        scroller = self._scroller()
        box = None if scroller is None else drag.rect_of(scroller)
        if scroller is None or box is None:
            return False
        step = drag.edge_step(y, box[1], box[1] + box[3])
        if not step:
            return False
        before = float(scroller.get("scroll_offset") or 0.0)
        scroller.set(scroll_offset=max(0.0, before + step))
        return float(scroller.get("scroll_offset") or 0.0) != before

    # -- the cursor and the keys -----------------------------------------------------------------------------------------------------

    def follow(self, places: dict[Any, int], value: Any) -> None:
        if value not in places:
            return

        def focus() -> None:  # on the next tick, when the rows are built again; focusing a row scrolls it into view
            if self.view.handle.closed:
                return
            row = self.fresh()[1].get(value)
            self._kids = None
            if self._window is not None:
                self._window.go(value)
                return
            inst = None if row is None else self._row_of(row)
            if inst is not None:
                node = self.view._focus_node(inst)
                if node is not None:
                    node.focus()

        self.view.window.after(0, focus)

    def pressed(self, state: Any, event: Any) -> None:
        node = event.target
        found = _Nodes(self.view, self._children())
        nodes = [found[i] for i in range(len(found))]
        while node is not None and node != self.node:
            if node in nodes:
                event.stop()
                row = nodes.index(node)
                if self._window is not None:  # its place among all the rows, not among the built ones
                    row = self.rows()[1].get(self._children()[row].value("selection_key"), -1)
                _keyed(self.view, self, row, direction.step_key(event.key, node))
                return
            node = node.parent()
