"""The keys that move a `Tree`'s focus by the rows' data, and a windowed `Tree` (more than `tel.TREE_VIRTUAL_ROWS` rows showing, or `Virtual: true`): only the rows in view are built (`tel._tree_window`), so what the engine and the focus group do over the built rows
is done here over the rows' data. It keeps the window on what shows as the `ScrollView` around the tree scrolls, moves the focus to any row (arrows, Home, End, type-ahead, Right and Left), and, with `Multiple`,
chooses ranges and every row. The rows come from `tel._tree_rows`, which remembers them per list of siblings.
PageUp and PageDown (`page`) work the same in every `Tree`, windowed or not (`tree_of`).
"""

from __future__ import annotations

from typing import Any, Optional

from tess_ui import drag, tel, tokens
from tess_ui.datatable import _read, page_rows
from tess_ui.listeners import listen_window
from tess_ui.reactive import batch
from tess_ui.spec.compose import Instance

__all__ = ["OVERSCAN", "TreeWindow", "of", "row_height", "tree_of", "wire"]

OVERSCAN = 10
_SCROLLERS = ("ScrollView", "VirtualList")


def row_height(scope: Any) -> float:
    """The height of a row, as `Tree_View.tdl` and `TreeNode` have it."""
    density = _read(scope, "density", "")
    if density == "":
        return 40.0 if _read(scope, "compact") else 56.0
    return float(tokens.density_token(density, "row_height"))


class TreeWindow:
    """One tree (`tree_of`), or one windowed tree (`of`)."""

    def __init__(self, view: Any, inst: Instance, scope: Any) -> None:
        self.view, self.inst, self.scope = view, inst, scope

    # -- the rows --------------------------------------------------------------------------------------------------------------------

    def rows(self) -> list[dict[str, Any]]:
        return tel._tree_rows(_read(self.scope, "nodes"), _read(self.scope, "expanded"))

    def built(self) -> dict[Any, Instance]:
        """The row instances there are, by the row's value."""
        return {c.value("selection_key"): c for c in self.inst.children if c.name == "row" and c.id in self.view._built.outer}

    def value_of(self, target: Any) -> Any:
        """The value of the row `target` (a node) is in, else none."""
        by_node = [(self.view._focus_node(c), value) for value, c in self.built().items()]
        while target is not None:
            for node, value in by_node:
                if target == node:
                    return value
            try:
                target = target.parent()
            except ValueError:  # destroyed by this very event
                return None
        return None

    # -- the window ------------------------------------------------------------------------------------------------------------------

    def scrollers(self) -> list[Any]:
        """The boxes of the scrolling views above the tree, nearest first."""
        found: list[Any] = []
        above = self.inst.parent
        while above is not None:
            if above.widget in _SCROLLERS and above.id in self.view._built.outer and not drag.scrolls_sideways(above):
                found.append(self.view._built.outer[above.id])
            above = above.parent
        return found

    def shown(self) -> tuple[float, float]:
        """The top and bottom, in window coordinates, of where the rows can be seen: the window, cut by the scrolling views above the tree."""
        top, bottom = 0.0, float(self.view.window.get("height"))
        for scroller in self.scrollers():
            box = drag.rect_of(scroller)
            if box is not None:
                top, bottom = max(top, box[1]), min(bottom, box[1] + box[3])
        return top, bottom

    def update(self) -> None:
        """Sets the window to the rows in view and `OVERSCAN` past each edge, when what shows is no longer well inside it."""
        if self.view.handle.closed or self.inst.id not in self.view._built.outer:
            return
        box = drag.rect_of(self.view._built.outer[self.inst.id])
        if box is None:
            return
        top, bottom = self.shown()
        tall = row_height(self.scope)
        first = max(0, int((top - box[1]) // tall))
        last = max(first, int((max(bottom, top) - box[1]) // tall))
        held_first, held_last = int(_read(self.scope, "window_first")), int(_read(self.scope, "window_last"))
        wanted = (max(0, first - OVERSCAN), last + OVERSCAN)
        near = OVERSCAN // 2
        if held_first <= max(0, first - near) and held_last >= last + near and held_last - held_first <= wanted[1] - wanted[0] + 4 * OVERSCAN:
            return
        # one change, not two: between them the window would run from the new first row to the old last one (Home from the end would build every row)
        batch(lambda: self.assign(window_first=wanted[0], window_last=wanted[1]))

    def assign(self, **values: Any) -> None:
        for name, value in values.items():
            if _read(self.scope, name) != value:
                self.scope.assign(name, value)

    # -- the focus -------------------------------------------------------------------------------------------------------------------

    def go(self, value: Any, after: Any = None) -> None:
        """Puts the focus on the row `value`, building it first (it scrolls into view as it is focused). `after(instance)` runs before the focus moves."""
        self.assign(keep=value)

        def focus() -> None:
            if self.view.handle.closed:
                return
            inst = self.built().get(value)
            node = None if inst is None else self.view._focus_node(inst)
            if inst is None or node is None:
                return
            if after is not None:
                after(inst)
            node.focus()

        self.view.window.after(0, focus)

    def step(self, key: str, before: tuple[str, ...], after: tuple[str, ...], value: Any, ahead: Any) -> Any:
        """The value of the row the key `key` moves to from the row `value` (none: the key moves nothing). A disabled row is passed over."""
        rows = [r for r in self.rows() if not r["disabled"]]
        at = next((i for i, r in enumerate(rows) if r["value"] == value), None)
        if at is None:
            return None
        if key in before:
            return rows[(at - 1) % len(rows)]["value"]
        if key in after:
            return rows[(at + 1) % len(rows)]["value"]
        if key == "home":
            return rows[0]["value"]
        if key == "end":
            return rows[-1]["value"]
        if len(key) == 1 and key.isprintable():
            found = ahead.find(key, at, [str(r["label"]) for r in rows])
            return None if found is None else rows[found]["value"]
        return None

    def page(self, key: str, value: Any) -> Any:
        """The value of the row PageUp or PageDown moves to from the row `value`: a page of rows away (`datatable.page_rows`, as in a `TreeTable`), not past the ends. A disabled row is
        passed over, onward first, else back toward `value`. None: the key moves nothing."""
        rows = self.rows()
        at = next((i for i, r in enumerate(rows) if r["value"] == value), None)
        if at is None:
            return None
        top, bottom = self.shown()
        step = page_rows(max(bottom - top, 0.0), row_height(self.scope))
        way = 1 if key == "page_down" else -1
        target = max(0, min(at + way * step, len(rows) - 1))
        onward = range(target, len(rows) if way > 0 else -1, way)
        back = range(target - way, at, -way)
        return next((rows[i]["value"] for places in (onward, back) for i in places if i != at and not rows[i]["disabled"]), None)

    def around(self, key: str, is_open: bool, is_branch: bool, level: int, value: Any) -> Any:
        """Right on an open branch: its first child. Left on a leaf or a closed branch below the top: its parent."""
        rows = self.rows()
        at = next((i for i, r in enumerate(rows) if r["value"] == value), None)
        if at is None:
            return None
        if key == "arrow_right" and is_branch and is_open and at + 1 < len(rows):
            return rows[at + 1]["value"]
        if key == "arrow_left" and not (is_branch and is_open) and level > 0:
            return next((r["value"] for r in reversed(rows[:at]) if r["level"] == level - 1), None)
        return None

    # -- choosing several ------------------------------------------------------------------------------------------------------------

    def chosen(self, keys: list[Any], anchor: Any, target: Any) -> Optional[list[Any]]:
        """The selection after a range from `anchor` to `target`: the chosen rows that do not show, then the rows from one to the other. None when either row does not show."""
        rows = self.rows()
        places = {r["value"]: i for i, r in enumerate(rows)}
        if anchor not in places or target not in places:
            return None
        low, high = sorted((places[anchor], places[target]))
        return [k for k in keys if k not in places] + [r["value"] for r in rows[low:high + 1] if r["selectable"] and not r["disabled"]]

    def every(self, keys: list[Any]) -> list[Any]:
        """The selection after Ctrl+A: what was chosen and does not show, and every row that shows."""
        rows = self.rows()
        shown = {r["value"] for r in rows}
        return [k for k in keys if k not in shown] + [r["value"] for r in rows if r["selectable"] and not r["disabled"]]


def tree_of(view: Any, inst: Instance) -> Optional[TreeWindow]:
    """`inst`'s rows and focus when it is a Tree, else none."""
    if inst.id not in view._built.outer or "on_key" not in inst.handlers or not any(i.widget == "Tree" and i.part is None for i in inst.identities):
        return None
    return TreeWindow(view, inst, inst.handlers["on_key"][1])


def of(view: Any, inst: Instance) -> Optional[TreeWindow]:
    """The window of `inst` when it is a Tree with more rows than it builds, else none."""
    found = tree_of(view, inst)
    return found if found is not None and tel._tree_is_virtual(len(found.rows()), _read(found.scope, "virtual")) else None


def wire(view: Any) -> None:
    """After each build: each windowed tree follows the scrolling views above it and the window's size."""
    for undo in view.__dict__.pop("_tree_window_undos", []):
        undo()
    undos: list[Any] = []
    for inst in view.handle.composition.walk():
        found = of(view, inst)
        if found is None:
            continue

        def moved(event: Any = None, found: TreeWindow = found) -> None:
            view.timers.after(0, found.update, name=f"tree-window:{found.inst.id}")

        undos.extend([view._listen(scroller, "scroll", moved) for scroller in found.scrollers()])
        undos.append(listen_window(view.window, "resize", moved))
        moved()
    view.__dict__["_tree_window_undos"] = undos
