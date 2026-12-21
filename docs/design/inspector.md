# Design: a developer inspector (gap-list UI-6), one page

## What the engine gives (dev7, no pin move needed until it is released)
`Window.dump_tree(root, max_depth, include=props|layout|a11y|state, max_nodes)` (nested dicts: id, kind, rect, visible, focused, focusable, enabled, children), `Window.pick(x, y, all=False)` (the node input reaches, no side effects), `last_damage` / `last_damage_kind` (what the last frame redrew). All read-only, no property change.

## Proposal
1. `tess_ui.inspector.Inspector(app)`: Python only, a pure data layer first:
   - `snapshot(include=...)` wraps dump_tree and joins each engine node id to the toolkit's id (view id such as `root.dialog.card`, widget name, source file/line from the lowered spec) through the ComposedView's id maps. This join is the value-add over raw dump_tree.
   - `pick_at(x, y)` returns the chain of (toolkit id, kind, rect), outermost last.
   - `damage()` returns kind + rects of the last frame.
   - `find(text)` by id, name or accessible name.
2. UI: a shipped view `Inspector` (a dock panel, like the properties panel): a Tree of the nodes (lazy: children on expand, uses the existing Tree lazy loading), a property table of the selected node (Data Table), an overlay highlight rectangle on the window for the selected or hovered node (a non-hit-testable layer), "pick" mode (click on the app to select), a damage overlay toggle (flashes the last damage rects). It is itself excluded from its own tree (a flag on its root).
3. Enable: `App.run(inspector=True)`, env `TESS_UI_INSPECTOR=1`, and a command `tesserae inspect` is NOT added. Off by default; nothing is imported unless on. Shortcut Ctrl+Shift+I through the Action table.
4. Engine-gated: needs dump_tree/pick; on the pinned engine `inspector=True` raises a clear error naming the engine version needed (unlike RTL this has no useful degraded mode).

## PR plan (max 2 open)
- PR 1: inspector.py data layer + tests (dev-engine job, skipped on pinned) + docs page.
- PR 2: the panel view, highlight overlay, pick mode, damage overlay, Action shortcut.

## Open point for the owner
Ship in the wheel or as a dev-only extra (`tesserae-ui[inspector]`)? I propose in the wheel (small, lazy import).
