"""One table of named actions: a label, a shortcut, an icon, an enabled state, a checked state and a handler, kept in one place.

An `Action` holds what a menu item, a toolbar button and a palette row of the same command would otherwise each keep: `label`, `enabled` and `checked` are
`Signal`s, so everything that reads them follows one source of truth. An `ActionTable` (`app.actions` on an `App`) owns the actions of a window: `add` refuses a
second action with the same name or the same key chord, `invoke(name)` runs the handler, and once the table is attached to a window it listens for key
presses at the window's root and invokes the enabled action whose shortcut the press matches. A press that a view's own `On_Key` handler (or any node
below the root) stops with `event.stop()` never reaches the table, so the existing way keeps working and wins.
"""

from __future__ import annotations

from typing import Any, Callable, Iterator

from tess_ui import key_chords
from tess_ui.listeners import Listeners
from tess_ui.reactive import Signal

__all__ = ["Action", "ActionTable"]

#: Keys a focused text input uses for editing itself: a Ctrl or Meta chord with one of these is the input's, not an action's.
_EDITING_KEYS = frozenset("ACVXZY")


class Action:
    """A command by name. `shortcut` is a key chord as text (`"Ctrl+S"`, any way `key_chords.normalise` reads) and is kept in its canonical form; `""` is none.
    `enabled`, `checked` and `label` are signals (`checked` is `None` for an action that is not a toggle). `handler` is called with no argument, or with the new
    checked value when the action is a toggle."""

    def __init__(self, name: str, label: str, shortcut: str = "", icon: str = "", description: str = "", enabled: bool = True,
                 checked: bool | None = None, handler: Callable[..., Any] | None = None) -> None:
        if not name:
            raise ValueError("Action: a name is required")
        chord = ""
        if shortcut:
            normal = key_chords.normalise(shortcut)
            if normal is None:
                raise ValueError(f"Action {name!r}: {shortcut!r} is not a key chord")
            chord = normal
        self.name = name
        self.shortcut = chord
        self.icon = icon
        self.description = description
        self.handler = handler
        self.label = Signal(label)
        self.enabled = Signal(bool(enabled))
        self.checked = Signal(None if checked is None else bool(checked))

    def __repr__(self) -> str:
        return f"Action({self.name!r})"


class ActionTable:
    """The actions of an app or a window, by name."""

    def __init__(self) -> None:
        self._actions: dict[str, Action] = {}
        self._chords: dict[str, str] = {}
        self._undo: Callable[[], None] | None = None

    def add(self, action: Action | None = None, **kwargs: Any) -> Action:
        """Adds `action`, or one made from `kwargs` (`name`, `label`, ...). `ValueError` on a name already in the table and on a shortcut another action has."""
        if action is None:
            action = Action(**kwargs)
        elif kwargs:
            raise TypeError("ActionTable.add: give an Action or keyword arguments, not both")
        if action.name in self._actions:
            raise ValueError(f"ActionTable: an action named {action.name!r} is already in the table")
        if action.shortcut and action.shortcut in self._chords:
            raise ValueError(f"ActionTable: {action.name!r} and {self._chords[action.shortcut]!r} have the same shortcut, {action.shortcut}")
        self._actions[action.name] = action
        if action.shortcut:
            self._chords[action.shortcut] = action.name
        return action

    def get(self, name: str) -> Action:
        """The action called `name`; `KeyError` naming it when there is none."""
        try:
            return self._actions[name]
        except KeyError:
            raise KeyError(f"no action named {name!r}") from None

    def __contains__(self, name: object) -> bool:
        return name in self._actions

    def __iter__(self) -> Iterator[Action]:
        return iter(list(self._actions.values()))

    def __len__(self) -> int:
        return len(self._actions)

    def enable(self, name: str, enabled: bool = True) -> None:
        """Enables or disables the action `name`."""
        self.get(name).enabled.set(bool(enabled))

    def set_checked(self, name: str, checked: bool) -> None:
        """Sets the checked state of the toggle action `name` (the handler is not called)."""
        action = self.get(name)
        if action.checked.get() is None:
            raise ValueError(f"Action {name!r} is not a toggle (it was added with checked=None)")
        action.checked.set(bool(checked))

    def invoke(self, name: str) -> bool:
        """Runs the action `name`. Does nothing and returns `False` when it is disabled or has no handler. Otherwise a toggle first flips `checked` and the handler gets the
        new value, any other handler gets no argument; returns `True`."""
        action = self.get(name)
        if not action.enabled.get() or action.handler is None:
            return False
        checked = action.checked.get()
        if checked is None:
            action.handler()
        else:
            action.checked.set(not checked)
            action.handler(not checked)
        return True

    def match(self, key: str, ctrl: bool = False, alt: bool = False, shift: bool = False, meta: bool = False) -> Action | None:
        """The enabled action whose shortcut is the press of `key` (the engine's key name) with those modifiers, or `None`."""
        chord = key_chords.from_event(key, ctrl=ctrl, alt=alt, shift=shift, meta=meta)
        if chord is None:
            return None
        name = self._chords.get(chord)
        action = self._actions.get(name) if name is not None else None
        return action if action is not None and action.enabled.get() else None

    # -- the window's key listener --------------------------------------------------------------------------------------------------

    def attach(self, target: Any, listeners: Listeners | None = None, root: Any = None) -> None:
        """Listens at the root of `target`'s window (an `App`, or a window) for key presses that match an enabled action, and invokes it. Attaching again moves the table to the new window. `listeners` is the `Listeners` that already holds the window root's key listeners and `root` is the node it was given (the engine keeps one listener per node and event, and `window.root` hands out a new wrapper on each call, so a second `Listeners` or a second wrapper would replace the app's own listeners); the app passes both.
        Only chords with Ctrl, Alt or Meta, and function keys, act: a plain key is typed text. In a text input a Ctrl or Meta chord for its own editing (A, C, V, X, Y, Z) is left to it."""
        self.detach()
        window = getattr(target, "window", target)
        self._undo = (listeners or Listeners()).listen(root if root is not None else window.root, "key_down", self._key)

    def press(self, key: str, *, ctrl: bool = False, alt: bool = False, shift: bool = False, meta: bool = False) -> bool:
        """Invokes the enabled action whose chord is this press and says whether there was one. For an app that reads key presses itself (a root `On_Key` handler stops the event, so the
        table's own listener never hears it) and wants the table to have the first word: call this from that handler."""
        action = self.match(key, ctrl, alt, shift, meta)
        if action is None:
            return False
        self.invoke(action.name)
        return True

    def detach(self) -> None:
        """Stops listening to the window."""
        if self._undo is not None:
            self._undo()
            self._undo = None

    def _key(self, event: Any) -> None:
        ctrl, alt, shift, meta = (bool(getattr(event, n, False)) for n in ("ctrl", "alt", "shift", "meta"))
        key = str(getattr(event, "key", ""))
        chord = key_chords.from_event(key, ctrl=ctrl, alt=alt, shift=shift, meta=meta)
        if chord is None:
            return
        function_key = chord.rsplit("+", 1)[-1].startswith("F") and chord.rsplit("+", 1)[-1][1:].isdigit()
        if not (ctrl or alt or meta or function_key):
            return
        action = self.match(key, ctrl, alt, shift, meta)
        if action is None:
            return
        target = getattr(event, "target", None)
        try:
            in_text = target is not None and target.get("kind") in ("text_input", "terminal")
        except (AttributeError, ValueError):
            in_text = False
        if in_text and (ctrl or meta) and not alt and chord.rsplit("+", 1)[-1] in _EDITING_KEYS:
            return
        self.invoke(action.name)
        stop = getattr(event, "stop", None)
        if stop is not None:
            stop()
