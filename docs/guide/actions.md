# Actions & Shortcuts

An action is a command with a name: its label, key shortcut, icon, enabled state, checked state and handler live in one place, so a menu item, a toolbar button and
a palette row for the same command can never disagree. The first sections cover the Python side (`app.actions` is the table every app has), the last one how a view uses it.

```python
from tess_ui import App

app = App()
app.actions.add(name="save", label="Save", shortcut="Ctrl+S", icon="save", handler=save_document)
app.actions.add(name="wrap", label="Word wrap", checked=False, handler=lambda on: set_wrap(on))

app.actions.enable("save", False)   # nothing can run it now, and Ctrl+S does nothing
app.actions.invoke("wrap")          # flips checked to True, then calls set_wrap(True)
```

## An action

`Action(name, label, shortcut="", icon="", description="", enabled=True, checked=None, handler=None)`.

- `label`, `enabled` and `checked` are [signals](reactivity.md): read them in a binding or an effect and the view follows when they change.
- `shortcut` is a key chord as text, in any way a person writes it (`ctrl+s`, `Control + Return`). It is kept in its canonical form (`Ctrl+Enter`); see the
  Key chords section of the Python API page. An empty shortcut means none.
- `checked` is `None` for an ordinary action and `True` or `False` for a toggle.
- `handler` is called with no argument, or, for a toggle, with the new checked value.

## The table

| Call | What it does |
|------|--------------|
| `add(action)` or `add(name=..., label=..., ...)` | Adds an action. A `ValueError` for a name already in the table, or a shortcut that another action has. |
| `get(name)` | The action; a `KeyError` naming it when there is none. |
| `name in table`, `for action in table` | Membership and iteration, in the order added. |
| `enable(name, bool)` | Enables or disables an action. |
| `set_checked(name, bool)` | Sets a toggle's state without calling its handler. |
| `invoke(name)` | Runs the action. Returns `False` and does nothing when it is disabled or has no handler. A toggle flips first. |
| `match(key, ctrl, alt, shift, meta)` | The enabled action whose shortcut is that key press, or `None`. |

## Shortcuts

An `App` attaches its table to its window: one key listener at the window's root matches each key press against the enabled actions and invokes the one that
matches. Another window can have its own table: make an `ActionTable` and call `attach(window)`.

- Only chords with Ctrl, Alt or Meta, and the function keys, act. A plain key is typed text and is never an action's.
- In a text input, Ctrl or Meta with A, C, V, X, Y or Z is the input's own editing, not an action's.
- A disabled action's shortcut does nothing.
- The existing `On_Key` handlers keep working. They run on the node first, and a handler that calls `event.stop()` keeps the press from reaching the table.

## In a view

A view names an action; the app's table holds what it is. `Action: name` goes on a `MenuItem`, an `IconButton` or a `Button`:

```text
Container {
  Children {
    MenuItem { Action: save }
    IconButton { Action: save }
    Button { Action: save, Variant: tonal }
    Button { Action: wrap }
  }
}
```

The node takes from the action what it does not say itself, and follows the action's signals, so a change in the table shows everywhere at once:

| | `MenuItem` | `IconButton` | `Button` |
|---|---|---|---|
| label | `Label` | `Label` (its tooltip and accessible name) | `Label` |
| icon | `Icon` | `Icon` | `Icon` |
| shortcut text | `Trailing_Text` | `Shortcut` (in the tooltip) | none |
| checked state | `Checked` (a check shows) | a toggle that shows it | a toggle that shows it |
| enabled | `Disabled` while the action is disabled | the same | the same |

- **What the node sets wins.** A `Label`, `Icon`, `Trailing_Text`, `Shortcut` or `Checked` on the call is used instead of the action's. `Disabled` is the exception that adds up: the node is disabled
  when the action is or when `Disabled` on the call says so, so a disabled action cannot be enabled by one view.
- **A press invokes the action.** It calls `app.actions.invoke(name)` once, and a disabled node takes no press, so a disabled action's handler never runs from a click. A toggle action flips in
  the table and the node follows it. An `On_Click` on the call still runs after the action.
- **A name the table does not have is an error** when the view is built, with the line of the key; it names the action and lists the ones there are.
- The name is plain text and cannot change while the view is open, and the view has to be on an `App`'s window (the table is `app.actions`). Add the actions before the view is built.

### In an expression

`action_enabled(name)`, `action_label(name)`, `action_checked(name)`, `action_icon(name)` and `action_shortcut(name)` read one action in any expression, and follow its signals:

```text
Text { Text: <| 'Saved' if not action_enabled('save') else action_label('save') |> }
Menu {
  Items: <| [{'value': 'save', 'label': action_label('save'), 'shortcut': action_shortcut('save'), 'disabled': not action_enabled('save')}] |>
  On_Pick: "invoke_action(chosen)"
}
```

They read the table of the app made last. `invoke_action(name)` is the handler call that does what a press on an action node does: it runs the action unless it is disabled (and says whether it did).

### The command palette

`CommandPalette { Actions: true }` lists the enabled actions after the palette's own `Commands`; `Actions: [save, open]` lists only those, in that order. Each is a command with the action's label as its
title and its description, shortcut text and icon. Picking one closes the palette, puts the command in `Ran` (it has the action's name under `action`), runs the action and then calls `On_Run`. A disabled action is not listed, and the
list is the one the palette opens with. A command you write in `Commands` with an `action: name` key runs that action in the same way.
