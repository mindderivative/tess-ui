"""Takes tooltips away from nodes that go out of sight. Hiding a layer, a screen or a node leaves the node built and sends it no `pointer_leave` or
`unfocus`, so whatever hides one says so here.

An owner of tooltips (a view, an `overlays.Tooltip`) calls `watch(self)` and has a `window` and a `_drop_tips(matches, detail)` that takes away the
tooltip, shown or waiting, of every anchor node for which `matches(node)` is true."""

from __future__ import annotations

import weakref
from typing import Any, Callable, Iterator

_OWNERS: "weakref.WeakSet[Any]" = weakref.WeakSet()


def watch(owner: Any) -> None:
    _OWNERS.add(owner)


def _chain(node: Any) -> Iterator[Any]:
    """`node` and everything it is in."""
    while node is not None:
        yield node
        node = node.parent()


def seen(node: Any) -> bool:
    """Whether `node` and everything it is in is `visible`; false for a node that is gone."""
    try:
        return all(each.get("visible") is not False for each in _chain(node))
    except (ValueError, RuntimeError):
        return False


def top_of(node: Any) -> Any:
    """The outermost node `node` is in: the window's root, a layer, or the root of what was taken off either."""
    try:
        for node in _chain(node):
            pass
    except (ValueError, RuntimeError):
        return None
    return node


def stayed(node: Any, top: Any) -> bool:
    """Whether a tooltip that waited for its delay may still show: `node` is seen, and is where it was (`top` is what `top_of` said when the wait began)."""
    return seen(node) and top_of(node) == top


def _drop(matches: Callable[[Any], bool], detail: str, window: Any = None) -> None:
    for owner in list(_OWNERS):
        if window is None or owner.window == window:
            owner._drop_tips(matches, detail)


def drop_inside(layer: Any) -> None:
    """For a layer about to be hidden: the tooltips of the nodes in it."""

    def inside(node: Any) -> bool:
        try:
            return any(each == layer for each in _chain(node))
        except (ValueError, RuntimeError):
            return False

    _drop(inside, "overlay")


def drop_hidden() -> None:
    """The tooltips of the nodes that are not `visible` now."""
    _drop(lambda node: not seen(node), "hidden")


def drop_window(window: Any) -> None:
    """Every tooltip on `window`: for a change of screen."""
    _drop(lambda node: True, "screen", window)
