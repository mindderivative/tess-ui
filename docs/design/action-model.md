# Design: one Action model (UI-5), one page

## Facts on main (checked 2026-12-11)
- Menus (`MenuItem`), toolbar buttons, key shortcuts (`Handlers { On_Key }` + `key_chords.normalise/from_event`) and the Command Palette (`Commands` list of {title, description, shortcut, ...}) each carry their own label, enabled state, shortcut text and handler. The config app has its own table (`actions.py`: `Command(name, label, shortcut)`) and keeps enabled flags by hand. Nothing guarantees that a menu item, its toolbar twin and the palette row agree (label, shortcut, enabled, icon).

## Proposal: `Action` objects the views refer to by name
1. Python: `tess_ui.actions.Action(name, label, shortcut="", icon="", description="", enabled=True, checked=None, handler=None)` and `app.actions: ActionTable` (`add`, `get`, `enable(name, bool)`, `set_checked(name, bool)`, `invoke(name)`). `enabled`/`checked`/`label` are Signals: every view bound to the action follows them (one source of truth, so a disabled action is disabled in the menu, toolbar and palette at once).
2. TDL: `MenuItem { Action: save }`, `IconButton { Action: save }`, `Button { Action: save }` take label (unless overridden), icon, shortcut text, enabled, checked from the table and call `invoke` on activation. `Commands` of the palette: `Commands: <| actions() |>` / `Palette { Actions: all }` lists every enabled action. Host function `action_enabled(name)`, `action_label(name)` for expressions (bindings.md).
3. Shortcuts: the table owns the chords: one root key listener (the window's) matches `from_event` against enabled actions (replaces hand-written `Handlers { On_Key }` per app; the old way keeps working). Conflict check at `add`: two actions with one chord raise.
4. a11y: shortcut text goes to `aria-keyshortcuts`-style description (the engine has `description`); disabled actions are `disabled` for the screen reader in every place.
5. Config app moves its `COMMANDS` table to it (proves the API; its tests stay).

## Not in scope
- Undo/redo stacks, customizable shortcuts UI (the table makes it easy later), menus built from the table automatically (apps still write the menu structure; items refer to actions).

## PR plan (max 2 open, each small)
- PR 1: `actions.py` (Action, ActionTable, chord matching, conflict check), Python tests, docs guide page `docs/guide/actions.md`. No TDL yet.
- PR 2: TDL `Action:` on MenuItem/IconButton/Button + palette `Actions`, host functions, schema, docs.
- PR 3: config app adoption.
