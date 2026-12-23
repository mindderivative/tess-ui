"""One listener per node and event, shared.

`tess_re`'s `node.on(event, handler)` keeps a single listener per event: a
second `on` replaces the first. Everything in Tesserae that listens on a
node -- a View's handlers and bindings, M39's `Interaction`, M40's
controls -- goes through one `Listeners` per window's tree, so they all
hear the event.
"""

from __future__ import annotations

import contextlib
import inspect
from typing import Any, Callable, Optional

__all__ = ["Listeners", "forget_window", "handled", "listen_window"]


#: What `inspect.signature` is asked for the dispatcher below: `node.on` asks it once for each listener, 27 listeners a table row, and the answer is always this one. The
#: dispatcher carries it as `__signature__`, so that `inspect` returns it without walking the function.
_ONE_ARGUMENT = inspect.Signature([inspect.Parameter("event_obj", inspect.Parameter.POSITIONAL_OR_KEYWORD)])


class Listeners:
    """Dispatchers for `node.on`, one per node and event."""

    def __init__(self) -> None:
        self._slots: dict[tuple[int, str], list[Callable[[Any], None]]] = {}
        self._claimed: dict[tuple[int, str], Callable[[Any], Any]] = {}  # the dispatchers registered with a `claim_axis`

    def listen(self, node: Any, event: str, fn: Callable[[Any], None], claim_axis: Optional[str] = None) -> Callable[[], None]:
        """Adds `fn` for `node`'s `event`, after any already there; returns
        the function that removes it. The last removal calls `node.off`.

        `claim_axis` (`pan` only) asks for the pans of one axis, on an engine
        that has it (`node.on` without it on one that does not). It holds only
        while every listener of the node asks for it: one that does not, before
        or after, gets every pan."""
        key = (id(node), event)
        slot = self._slots.get(key)
        if slot is None:
            slot = self._slots[key] = []
            dispatch: Callable[[Any], Any] = lambda event_obj: [cb(event_obj) for cb in list(slot)]
            dispatch.__signature__ = _ONE_ARGUMENT  # type: ignore[attr-defined]
            if claim_axis is None:
                node.on(event, dispatch)
            else:
                try:
                    node.on(event, dispatch, claim_axis=claim_axis)
                    self._claimed[key] = dispatch
                except TypeError:  # an engine with no axis claim (0.6.17): the listener takes every pan
                    node.on(event, dispatch)
        elif claim_axis is None and key in self._claimed:
            node.on(event, self._claimed.pop(key))
        slot.append(fn)

        def undo() -> None:
            if fn in slot:
                slot.remove(fn)
            if not slot and self._slots.get(key) is slot:
                del self._slots[key]
                self._claimed.pop(key, None)
                node.off(event)
        return undo


def handled(fn: Callable[[Any], Any]) -> Callable[[Any], None]:
    """`fn(event)`, then stop the event going on to the node's ancestors
. `tess_re`'s `click` and `secondary_click` bubble to every
    ancestor's listener; a clickable inside a clickable -- a button in a
    card, a checkbox in a list row -- takes its click alone, as MD3 (and
    Compose and Flutter) expect. Wraps every activation listener Tesserae
    adds; it stops the event even if `fn` raises, or ignores the click (a
    disabled control still takes it)."""
    def handle(event: Any) -> None:
        try:
            fn(event)
        finally:
            stop = getattr(event, "stop", None)
            if stop is not None:
                stop()
    return handle


#: One dispatcher per window for window events (M54): `tess_re`'s
#: `window.on(event, ...)` keeps a single listener, so every Tesserae
#: listener for a window's event shares one. The window is held while
#: anything listens, so its `id()` can't be reused meanwhile.
_WINDOWS: dict[int, tuple[Any, Listeners]] = {}


def listen_window(window: Any, event: str, fn: Callable[[Any], None]) -> Callable[[], None]:
    """Adds `fn` for the window's `event` (`resize`, ...) alongside every
    other Tesserae listener for it; returns the function that removes it."""
    entry = _WINDOWS.get(id(window))
    if entry is None:  # an entry holds its window, so a live entry's id is that window's
        entry = _WINDOWS[id(window)] = (window, Listeners())
    remove = entry[1].listen(window, event, fn)

    def undo() -> None:
        remove()
        if not entry[1]._slots and _WINDOWS.get(id(window)) is entry:
            del _WINDOWS[id(window)]
    return undo


def forget_window(window: Any) -> None:
    """Drops every `listen_window` listener of `window`, which has closed and hears no more events: what was still listening is held no longer. The functions
    `listen_window` returned stay safe to call."""
    entry = _WINDOWS.pop(id(window), None)
    if entry is None:
        return
    slots = entry[1]._slots
    for _, event in list(slots):
        with contextlib.suppress(ValueError, RuntimeError):  # a window the engine has let go of
            window.off(event)
    for callbacks in slots.values():
        callbacks.clear()
    slots.clear()
