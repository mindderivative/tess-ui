"""An app-level undo and redo stack: commands, grouping, coalescing, a clean point and the two actions that drive it.

A `Command` is a label and two callables, `do` and `undo`. `UndoStack.run(label, do, undo)` calls `do()` and, when it did not raise, keeps the command so `undo()` can take
it back and `redo()` can do it again. The stack has no window: an app keeps one per document (several if it has several), and its state is `Signal`s a menu, a toolbar or
the action table read directly.

```python
stack = UndoStack()
stack.run("Rename", lambda: rename("b"), lambda: rename("a"))
stack.undo_label.get()          # "Undo Rename"
stack.undo()                    # rename("a")
stack.install(app.actions)      # the actions undo and redo (Ctrl+Z, Ctrl+Shift+Z and Ctrl+Y), their label and enabled state following the stack
```

Signals: `can_undo`, `can_redo`, `undo_label` (`"Undo Rename"`, or `"Undo"` when there is nothing to undo or the command has no label), `redo_label`, and `dirty` (the document
differs from the one `mark_clean()` was called on; undoing back to that point is clean again).

`with stack.group("Paste 3 rows"):` collapses the commands run inside into one step, whose `do` runs them in order and whose `undo` runs their `undo`s in reverse. A group
inside a group merges into the outer one (the inner label is dropped) and a group that ran nothing pushes nothing. The commands run at once, as they are given: a command
whose `do` raises is left out and the exception goes out of the `with` block, but the commands before it stay done and are still pushed as the group, so nothing is rolled
back but the failing command. `merge_key` is ignored inside a group. `undo`, `redo`, `mark_clean` and `clear` inside a group raise `RuntimeError`.

Coalescing: `run(..., merge_key="typing", merge_ms=800)` merges the command into the one before it when that one has the same key, nothing (an undo, a redo, `mark_clean`,
`clear`, a command with another key) came between, and fewer than `merge_ms` milliseconds passed since it. The merged step keeps the first command's `undo` (so it takes
back the whole run) and the last one's `do` and label (so `redo` runs only the last `do`: make a coalescing `do` set the new state, not step it). The time is read from
`clock`, a callable that returns milliseconds; the default is the monotonic clock, and a test or an app that counts its own time passes its own.

Errors: an exception in `do` leaves the stack as it was and goes on. An exception in `undo` or `redo` drops that command (it is not offered again), refreshes the signals
and goes on; as the document is then of unknown state, `dirty` stays true until `mark_clean()`.
"""

from __future__ import annotations

import time
import weakref
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Callable, Iterator

from tess_ui import i18n
from tess_ui.i18n import T
from tess_ui.reactive import Effect, Signal, batch, untrack

__all__ = ["Command", "UndoStack"]


@dataclass(frozen=True)
class Command:
    """One undoable step: `do` makes the change (and runs again on redo), `undo` takes it back."""

    label: str
    do: Callable[[], Any]
    undo: Callable[[], Any]


class _Gone:
    """The clean point that can no longer be reached (its command was dropped, or an undo or redo failed): the stack is dirty until the next `mark_clean`."""


_GONE = _Gone()


def _monotonic_ms() -> float:
    return time.monotonic() * 1000.0


class UndoStack:
    """A stack of `Command`s with redo, grouping, coalescing and a clean point. `max_depth` steps are kept (the oldest is dropped first); `clock` returns milliseconds."""

    def __init__(self, max_depth: int = 200, clock: Callable[[], float] | None = None) -> None:
        if isinstance(max_depth, bool) or not isinstance(max_depth, int) or max_depth < 1:
            raise ValueError(f"UndoStack: max_depth is a whole number of 1 or more, not {max_depth!r}")
        self.max_depth = max_depth
        self._clock = clock if clock is not None else _monotonic_ms
        self._done: list[Command] = []
        self._undone: list[Command] = []
        self._clean: Command | _Gone | None = None  # the command on top when the document was clean; `None` is the empty stack
        self._merge_key: str | None = None  # the key of the command on top, while a command of the same key may still merge into it
        self._merge_at = 0.0
        self._group: list[Command] | None = None
        self._effects: list[Effect] = []
        self.can_undo = Signal(False)
        self.can_redo = Signal(False)
        self.undo_label = Signal(T("Undo"))
        self.redo_label = Signal(T("Redo"))
        self.dirty = Signal(False)

    # -- running --------------------------------------------------------------------------------------------------------------

    def run(self, label: str, do: Callable[[], Any], undo: Callable[[], Any], *, merge_key: str | None = None, merge_ms: float = 800) -> None:
        """Calls `do()` and keeps the command as the newest step (redo is cleared). When `do` raises the stack is unchanged and the exception goes on. See the module text for `merge_key` and `merge_ms`."""
        if isinstance(merge_ms, bool) or not isinstance(merge_ms, (int, float)) or merge_ms != merge_ms or merge_ms < 0:
            raise ValueError(f"UndoStack.run: merge_ms is milliseconds, 0 or more, not {merge_ms!r}")
        do()
        if self._group is not None:
            self._group.append(Command(label, do, undo))
            return
        now = float(self._clock())
        top = self._done[-1] if self._done else None
        if top is not None and merge_key is not None and merge_key == self._merge_key and now - self._merge_at < merge_ms:
            self._done[-1] = Command(label, do, top.undo)
        else:
            self._push(Command(label, do, undo))
        self._merge_key = merge_key
        self._merge_at = now
        self._refresh()

    @contextmanager
    def group(self, label: str) -> Iterator[None]:
        """Collects the commands run inside the block into one step called `label`; see the module text."""
        if self._group is not None:
            yield
            return
        self._group = []
        try:
            yield
        finally:
            commands, self._group = self._group, None
            if commands:
                self._push(Command(label, lambda: [c.do() for c in commands], lambda: [c.undo() for c in reversed(commands)]))
                self._merge_key = None
                self._refresh()

    def undo(self) -> bool:
        """Takes back the newest step and says whether there was one. If its `undo` raises, the step is dropped and the exception goes on."""
        self._refuse_in_group("undo")
        if not self._done:
            return False
        command = self._done.pop()
        self._merge_key = None
        try:
            command.undo()
        except BaseException:
            self._failed()
            raise
        self._undone.append(command)
        self._refresh()
        return True

    def redo(self) -> bool:
        """Does the newest undone step again and says whether there was one. If its `do` raises, the step is dropped and the exception goes on."""
        self._refuse_in_group("redo")
        if not self._undone:
            return False
        command = self._undone.pop()
        self._merge_key = None
        try:
            command.do()
        except BaseException:
            self._failed()
            raise
        self._done.append(command)
        self._refresh()
        return True

    def mark_clean(self) -> None:
        """Says the document is saved as it is: `dirty` is false until something changes, and true again after undoing past this point. Nothing merges into the step on top any more."""
        self._refuse_in_group("mark_clean")
        self._clean = self._done[-1] if self._done else None
        self._merge_key = None
        self._refresh()

    def clear(self) -> None:
        """Forgets every step, undone or not. The document is as it is, so `dirty` is not changed by this alone: it stays what it was, and is true if it was, until `mark_clean()`."""
        self._refuse_in_group("clear")
        was_dirty = self.dirty.get()
        self._done.clear()
        self._undone.clear()
        self._clean = _GONE if was_dirty else None
        self._merge_key = None
        self._refresh()

    # -- the table of actions ---------------------------------------------------------------------------------------------------

    def install(self, actions: Any, *, undo_shortcut: str = "Ctrl+Z", redo_shortcut: str = "Ctrl+Shift+Z", redo_alt_shortcut: str = "Ctrl+Y") -> None:
        """Adds the actions `undo` and `redo` to the `ActionTable` `actions`, with those chords (`""` for none). Their label and enabled state follow `undo_label`, `redo_label`,
        `can_undo` and `can_redo`, and their handlers call `undo()` and `redo()`. `redo_alt_shortcut` (default Ctrl+Y, the other chord people reach for) is a second, hidden action
        `redo_alt` with no label, because an action holds one chord; leave it `""` to add none. A text input that has the focus keeps its own Ctrl+Z and Ctrl+Y (the table leaves them
        to it). A name or chord the table already has is refused with `ValueError` (the actions before it stay added). The labels are in the app's language and follow `app.set_locale`."""
        specs: list[tuple[str, str, str, Signal | None, Signal, Callable[[], Any]]] = [
            ("undo", T("Undo"), undo_shortcut, self.undo_label, self.can_undo, self.undo),
            ("redo", T("Redo"), redo_shortcut, self.redo_label, self.can_redo, self.redo),
        ]
        if redo_alt_shortcut:
            specs.append(("redo_alt", "", redo_alt_shortcut, None, self.can_redo, self.redo))
        for name, label, shortcut, label_signal, can, handler in specs:
            action = actions.add(name=name, label=label, shortcut=shortcut, enabled=False, handler=handler)
            self._effects.append(Effect(self._follower(action, label_signal, can)))
        follower = Effect(self._locale_follower(weakref.ref(self)))
        self._effects.append(follower)
        weakref.finalize(self, follower.dispose)  # a stack nobody disposed leaves nothing on the translator

    @staticmethod
    def _locale_follower(stack: "weakref.ref[UndoStack]") -> Callable[[], None]:
        def sync() -> None:
            i18n.locale.get()  # the labels are words: a new language writes them again
            target = stack()
            if target is not None:
                untrack(target._refresh)  # noqa: SLF001 - the stack's own effect

        return sync

    @staticmethod
    def _follower(action: Any, label: Signal | None, can: Signal) -> Callable[[], None]:
        def sync() -> None:
            if label is not None:
                action.label.set(label.get())
            action.enabled.set(can.get())

        return sync

    # -- state ----------------------------------------------------------------------------------------------------------------

    def _push(self, command: Command) -> None:
        self._undone.clear()
        self._done.append(command)
        if len(self._done) > self.max_depth:
            dropped = self._done.pop(0)
            if self._clean is dropped or self._clean is None:  # the clean point was at, or before, a step that is gone
                self._clean = _GONE

    def _failed(self) -> None:
        self._clean = _GONE
        self._refresh()

    def _refuse_in_group(self, what: str) -> None:
        if self._group is not None:
            raise RuntimeError(f"UndoStack.{what}: not while a group is open")

    def _refresh(self) -> None:
        top = self._done[-1] if self._done else None
        below = self._undone[-1] if self._undone else None

        def undo_text() -> str:
            return T("Undo {label}", label=top.label) if top is not None and top.label else T("Undo")

        def redo_text() -> str:
            return T("Redo {label}", label=below.label) if below is not None and below.label else T("Redo")

        def write() -> None:
            self.can_undo.set(top is not None)
            self.can_redo.set(below is not None)
            self.undo_label.set(undo_text())
            self.redo_label.set(redo_text())
            self.dirty.set(self._clean is not top)  # the empty stack is `None` on both sides

        batch(write)
