# Undo & Redo

`tess_ui.history.UndoStack` is a stack of undoable steps for one document, with no window of its own. An app keeps one per document, and a menu, a toolbar button or the
[action table](actions.md) reads its state as [signals](reactivity.md). A text input keeps its own undo inside one field; the stack is for what the app does to its data.

```python
from tess_ui.history import UndoStack

stack = UndoStack()
stack.install(app.actions)       # the actions undo and redo

def rename(new):
    old = doc.name
    stack.run("Rename", lambda: setattr(doc, "name", new), lambda: setattr(doc, "name", old))

rename("b")
stack.undo_label.get()           # "Undo Rename"
stack.undo()                     # doc.name is the old name again
```

## Steps

A step is a `Command(label, do, undo)`: `do` makes the change and `undo` takes it back. `stack.run(label, do, undo)` calls `do()` and keeps the step. `undo()` and `redo()`
return `True` when there was a step and `False` when there was not. A new step clears redo.

`UndoStack(max_depth=200, clock=None)` keeps `max_depth` steps and drops the oldest first. `clock` is a callable that returns milliseconds, for coalescing (below); the default
is the monotonic clock.

## Signals

| Signal | Value |
|--------|-------|
| `can_undo`, `can_redo` | Whether there is a step to take back, or to do again. |
| `undo_label`, `redo_label` | `"Undo Rename"` and `"Redo Rename"`, or `"Undo"` and `"Redo"` when there is no step or the step has no label. |
| `dirty` | Whether the document differs from the one `mark_clean()` was last called on. Undoing back to that point makes it clean again, and undoing past it makes it dirty. |

`mark_clean()` is for after a save. A fresh stack is clean (its start is the clean point); if the step that held the clean point is dropped by `max_depth`, `dirty` stays
true until the next `mark_clean()`. `clear()` forgets every step and keeps `dirty` as it was.

## Groups

`with stack.group("Paste 3 rows"):` makes the steps run inside into one: undo runs their `undo`s in reverse, redo their `do`s in order. A group inside a group merges
into the outer one and its label is dropped. A group that ran nothing pushes nothing. Inside a group `merge_key` is ignored, and `undo`, `redo`, `mark_clean` and
`clear` raise `RuntimeError`.

The steps run as they are given. If one raises, that step is left out and the exception leaves the `with` block, but the steps before it stay done and are pushed as the
group: nothing is rolled back but the failing step.

## Coalescing

A burst of small changes, such as typing, should be one step:

```python
stack.run("Typing", do, undo, merge_key="typing", merge_ms=800)
```

A step merges into the one before it when that one has the same `merge_key`, nothing came between (an undo, a redo, `mark_clean()`, `clear()` or a step with another
key), and less than `merge_ms` milliseconds passed since the last of them (the gap is counted from the newest, so a steady run stays one step). The merged step keeps the
first `undo` and the last `do` and label, so `redo` runs only the last `do`: make a coalescing `do` set the new state rather than step it.

## Errors

- An exception in `do` leaves the stack as it was and goes on.
- An exception in `undo` or `redo` drops that step, refreshes the signals and goes on. The document is then of unknown state, so `dirty` stays true until `mark_clean()`.

## The actions

`stack.install(app.actions)` adds the actions `undo` (Ctrl+Z) and `redo` (Ctrl+Shift+Z), their label and enabled state following the stack's signals, so a menu item
with `Action: undo` shows "Undo Rename" and grays out when there is nothing to undo. An action holds one chord, so Ctrl+Y is a second, hidden action `redo_alt` with no
label. `install(actions, *, undo_shortcut="Ctrl+Z", redo_shortcut="Ctrl+Shift+Z", redo_alt_shortcut="Ctrl+Y")` takes other chords; `""` for the last leaves `redo_alt` out.
A focused text input keeps its own Ctrl+Z and Ctrl+Y, as in [Actions & Shortcuts](actions.md); a `RichEditor` with an `Undo_Stack` is the exception, as its own undo is the stack's (see [The undo history](rich-text-editor.md#the-undo-history)).
