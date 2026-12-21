"""A developer's read-only view of a running app's node tree.

`app.inspector` gives an `Inspector`. It asks the engine for the live tree (`Window.dump_tree`), the node at a point (`Window.pick`) and what the last frame redrew
(`last_damage`), and joins each engine node to what the toolkit knows of it: the view id (`root.dialog.card`), the widget, the `Name` and the place in the view file. Nothing
here changes a property, so looking at an app does not change it. The module is imported only when `app.inspector` is read. A node with `Inspector_Hidden: true` (and what is
under it), and the nodes the inspector's own overlays register with `hide`, are left out of `snapshot`, `find` and `pick_at`.

It needs an engine with those three; on one without, every method raises `InspectorUnavailable`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Sequence

import tess_re

from tess_ui.reactive import Signal

if TYPE_CHECKING:
    from tess_ui.app import App

__all__ = ["Inspector", "InspectorUnavailable"]


class InspectorUnavailable(RuntimeError):
    """The engine installed cannot be inspected: it has no `Window.dump_tree`, `Window.pick` or `last_damage`."""


class Inspector:
    """Reads the node tree of `app`'s window. `selected` holds the view id the panel has chosen (or `None`); `select` sets it."""

    def __init__(self, app: "App") -> None:
        self.app = app
        #: The view id of the node chosen in the inspector, or `None`.
        self.selected: Signal = Signal(None)
        self._hidden: set[int] = set()

    def hide(self, node: Any) -> None:
        """Keeps the engine node `node` (and what is under it) out of what the inspector reads: for a node the inspector's own overlays make in the inspected window, which no view made."""
        self._hidden.add(node.id)

    @property
    def available(self) -> bool:
        """Whether the installed engine has `dump_tree`, `pick` and `last_damage`. When it does not, every other method raises `InspectorUnavailable`."""
        return not self._missing()

    def _missing(self) -> list[str]:
        """What the installed engine lacks of what the inspector reads, by the engine's names."""
        lacking = [name for name in ("dump_tree", "pick") if not hasattr(tess_re.Window, name)]
        if "last_damage" not in self.app.window.frame_stats():
            lacking.append("last_damage")
        return lacking

    def _require(self) -> Any:
        lacking = self._missing()
        if lacking:
            raise InspectorUnavailable(
                f"the inspector needs the engine's {', '.join(lacking)}, which the installed tesserae-engine does not have: install a newer tesserae-engine (0.6.18.dev7 or later has them)")
        return self.app.window

    # -- the join: engine node id -> what the toolkit knows ------------------------------------------------------------------

    def _index(self) -> dict[int, dict[str, Any]]:
        """For each engine node a view built, `{view_id, widget, name, source, hidden}`, keyed by the engine's `Node.id`. `hidden` is the view's `Inspector_Hidden`."""
        index: dict[int, dict[str, Any]] = {}
        for built in self.app._built:
            view = built.view
            if view.window != self.app.window:  # another window's nodes are numbered on their own: an id there is not one here
                continue
            made = view._built
            composition = getattr(getattr(view, "handle", None), "composition", None)
            for view_id, spec in made.specs.items():
                inst = composition.find(view_id) if composition is not None else None
                if inst is not None:
                    widget = [identity.widget for identity in inst.identities if identity.part is None][-1]  # a view's root is also the call that made it: the call's name is the last
                    info = {"view_id": view_id, "widget": widget, "name": inst.name, "source": inst.source,
                            "hidden": "inspector_hidden" in inst.props and bool(inst.value("inspector_hidden"))}
                else:
                    info = {"view_id": view_id, "widget": spec.get("kind"), "name": spec.get("name"), "source": None, "hidden": False}
                for nodes in (made.outer, made.nodes):  # a widget's outer node and the one its children live in are both its
                    node = nodes.get(view_id)
                    if node is not None:
                        index.setdefault(node.id, info)
        return index

    def _is_hidden(self, node_id: int, index: dict[int, dict[str, Any]]) -> bool:
        return node_id in self._hidden or bool((index.get(node_id) or {}).get("hidden"))

    def _join(self, tree: dict[str, Any], index: dict[int, dict[str, Any]]) -> None:
        """Gives `tree` and what is under it the toolkit's keys, and takes out the hidden nodes with what is under them."""
        info = index.get(tree["id"]) or {"view_id": None, "widget": None, "name": None, "source": None}
        tree.update({key: info[key] for key in ("view_id", "widget", "name", "source")})
        if "children" in tree:
            tree["children"] = [child for child in tree["children"] if not self._is_hidden(child["id"], index)]
            for child in tree["children"]:
                self._join(child, index)

    # -- what it reads -------------------------------------------------------------------------------------------------------

    def snapshot(self, include: Sequence[str] = (), max_depth: Optional[int] = None, root: Any = None) -> dict[str, Any]:
        """The engine's `dump_tree` of the window (or of the engine node `root` and what is under it), with `view_id`, `widget`, `name` and `source` on every node.

        `include` is any of `"props"`, `"layout"`, `"a11y"` and `"state"` (what `dump_tree` adds); `max_depth` cuts the tree. A node the toolkit did not make (the engine's own) has
        `None` for all four. `source` is `file:line` of the node in its view file, and `None` for a view built from a spec rather than a file. A node with `Inspector_Hidden: true`,
        and what is under it, is not in the tree."""
        window = self._require()
        tree = window.dump_tree(root=root, max_depth=max_depth, include=list(include) or None)
        self._join(tree, self._index())
        return tree

    def pick_at(self, x: float, y: float) -> list[dict[str, Any]]:
        """The nodes input at window point `(x, y)` reaches, from the one it reaches outward to the root: each `{id, view_id, kind, rect}` (`id` is the engine's `Node.id`, the one `snapshot` gives). Empty when nothing is there.
        Nothing is hovered or pressed by asking. A hidden node (`Inspector_Hidden`) is not in the chain, nor is what is under it: a point on one gives only what is outside it."""
        window = self._require()
        index = self._index()
        chain: list[dict[str, Any]] = []
        for node in window.pick(x, y, all=True):
            flat = window.dump_tree(root=node, max_depth=0)
            if self._is_hidden(flat["id"], index):
                chain.clear()  # the chain runs outward: what came before is under the hidden node
                continue
            chain.append({"id": flat["id"], "view_id": (index.get(flat["id"]) or {}).get("view_id"), "kind": flat["kind"], "rect": flat["rect"]})
        return chain

    def damage(self) -> dict[str, Any]:
        """What the last frame redrew: `{"kind": "none" | "rects" | "full" | None, "rects": [(x, y, w, h), ...]}`. `kind` is `None` before the first frame; `rects` is empty
        unless `kind` is `"rects"`."""
        stats = self._require().frame_stats()
        return {"kind": stats["last_damage_kind"], "rects": list(stats["last_damage"])}

    def find(self, text: str) -> list[dict[str, Any]]:
        """The nodes whose view id, `Name` or accessible name contains `text` (ignoring case), in tree order; each is the snapshot's node without its `children`."""
        needle = text.lower()
        found: list[dict[str, Any]] = []

        def walk(node: dict[str, Any]) -> None:
            names = (node["view_id"], node["name"], (node.get("a11y") or {}).get("name"))
            if any(name and needle in name.lower() for name in names):
                found.append({key: value for key, value in node.items() if key != "children"})
            for child in node.get("children", ()):
                walk(child)

        walk(self.snapshot(include=("a11y",)))
        return found

    def select(self, view_id: Optional[str]) -> None:
        """Chooses the node with this view id (`None` clears it): sets `selected`."""
        self.selected.set(view_id)
