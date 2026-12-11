# Actions & Shortcuts

An action is a command with a name: its label, key shortcut, icon, enabled state, checked state and handler live in one place, so a menu item, a toolbar button and
a palette row for the same command can never disagree. This page covers the Python side; `app.actions` is the table every app has.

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
