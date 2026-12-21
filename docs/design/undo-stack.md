# Design: an app-level undo/redo stack (gap-list UI-12), one page

## Facts on main
Text inputs have engine history inside one field. The config app has its own undo. No framework stack, so every app re-invents grouping and menu state.

## Proposal: `tess_ui.history.UndoStack`
1. Commands are plain objects: `Command(label, do, undo)` (callables), or the decorator-free shortcut `stack.run(label, do, undo)` which calls `do()` and pushes it.
2. Signals: `can_undo`, `can_redo`, `undo_label`, `redo_label` ("Undo Rename"), `dirty` (changed since `mark_clean()`), so menus, toolbars and the Action table bind directly.
3. Grouping: `with stack.group("Paste 3 rows"):` collapses the commands inside into one undo step; nested groups merge into the outer.
4. Coalescing: `stack.run(..., merge_key="typing", merge_ms=800)` merges a command with the previous one when the key matches and the engine-clock gap is under `merge_ms` (the command class gets `merge(other)`; default: keep the first `undo` and the last `do`).
5. Limits and rules: `max_depth` (default 200, oldest dropped), a new command clears redo, an exception in `do` leaves the stack unchanged, an exception in `undo` or `redo` drops that command and re-raises after the signals are consistent.
6. Actions: `stack.install(app.actions)` registers `undo` (Ctrl+Z) and `redo` (Ctrl+Shift+Z / Ctrl+Y) bound to the stack's Signals (label, enabled); a focused text input keeps its own Ctrl+Z (the action table already leaves it).
7. Scope: a stack per document: apps keep several; no persistence, no branching history.

## PR plan
One PR: history.py, tests (pure Python, no window except the clock coalescing), guide page `undo.md`. Config app adoption separate.
