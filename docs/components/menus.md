# Menus

*Navigation*

## In Material Design 3

A menu shows a list of choices on a temporary surface, opened by a button, a right click or a keyboard
shortcut.

## In Tesserae

Two views Tesserae ships: `Menu`, an anchored `Overlay` holding the rows, and `MenuItem`, one 48 pixel row.

A `Menu` is shown while `Open` is true; Escape and a press outside write `false` back. `Anchor` is the name of the node in the calling view it sits against, and `Placement`
(`below` by default, `above`, `start` or `end`) the side, which it flips or shifts to fit. The `Items` are rows `{Value, Label}` and optionally `{icon, shortcut, checked, disabled,
submenu}`, `{divider: true}` for a line and `{heading: Text}` for a small heading. Pressing an item writes its `value` to `chosen`, closes the menu and calls `on_pick`. With `mode:
check` pressing an item flips its check (the checked values are `checks`); with `mode: radio` one item is checked (`selected`). The menu is `width` wide, 112 to 280 pixels (200 by
default), and `Frosted: true` makes the surface translucent and blurred.

A `MenuItem` has a `Label`, an `Icon`, `Trailing_Text` (a shortcut), `Checked` (true shows a check, false keeps the room, empty is not checkable), `Submenu` (a chevron) and
`Disabled`. An item with a `Submenu` list opens another `Menu` beside it, on a press, the Right arrow, Enter or Space, and choosing in it closes all of them. Opened from the keyboard, the submenu
has the focus on its first row; opened with the pointer, the focus stays where it was. The submenus nest to any depth, and the keys follow the WAI-ARIA menu pattern: Up and Down move between rows and wrap,
Home and End go to the first and the last, typing the start of a label jumps to the next row that starts with it, Enter chooses. Left or Escape in a submenu closes that submenu only and the focus
goes back to the row that opened it; Escape in the first menu closes it. A long press can open it (`Handlers { On_Long_Press: ... }` on the node, writing `Open`), and in Python `attach_context(node)`
on a `menu(...)` makes it that node's context menu: a right-click or a long press opens it at the pointer or finger, the Menu key or Shift+F10 below the node. Not built: the exposed dropdown under a text field.

**A context menu (`Context_Target`).** Name a node of the calling view and the menu is that node's context menu, with no handler to write: a right-click or a long press on it (or inside it) opens the menu at that point, and the
Menu key or Shift+F10, while the focus is in it, opens it below the node with its first row in focus. A request writes `true` to `Open`; `Anchor` and `Placement` still say where the menu goes when your own code writes `Open`.
After a long press it is modal, with no scrim, until the finger lifts, so the lift is no click. The innermost request wins: a node inside the target that has `On_Context` (or the target itself), a text input in it and a menu with a `Context_Target` of its own take it first, and
a `SwipeActions` row that is the target or holds it leaves its own menu closed. With no `Items`, or on a disabled target, nothing opens and the event goes on to the node's ancestors. It adds no Tab stop: a target with nothing
focusable has no keyboard route, so give the same commands a button or a shortcut. A name that is no node in the view raises, as `Anchor` does. Not tried on a real touch screen, desktop or screen reader.

```tdl
Container {
  Name: files
  Children {
    ListItem { Name: file, Headline: report.txt }
    Menu { Context_Target: file, Label: report.txt, Items { Item { Value: rename, Label: Rename }, Item { Value: delete, Label: Delete } } }
  }
}
```

`Action: name` on a `MenuItem` takes the label, the icon, the shortcut text (`Trailing_Text`) and the checked state from the action `name` of `app.actions`, follows its enabled state (the row is disabled while the action is) and runs the action on a
press. A `Label`, `Icon`, `Trailing_Text` or `Checked` the call sets itself wins. The rows of a `Menu`'s `Items` are data: write them with `action_label(name)`, `action_shortcut(name)` and `action_enabled(name)`, and
call `invoke_action(name)` in `On_Pick` (see the Actions & Shortcuts page).

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `Menu { ... }`. A file of the same name in your project replaces it.

### `Menu`

The Material 3 menu: a list of choices on a temporary surface next to the node it comes from (`Anchor`, the name of a node in the view that has the menu). `Items` is a list of {value, label} and optionally {icon, shortcut, checked, disabled, destructive, submenu}; a {divider: true} is a line and a {heading: "Text"} a small heading. Pressing an item sets `Chosen` to its `Value` and closes the menu; `Mode: check` makes pressing an item flip its check (kept in `Checks`, the list of checked values) and `Mode: radio` keeps one checked (`Selected`). An item with a `Submenu` list opens another menu beside it (with Right, Enter or Space, or a press; opened from the keyboard its first row has the focus). Escape and a press outside close it (writing false to `Open`); in a submenu Left and Escape close only that submenu and the focus goes back to its parent row. The arrows move (and wrap), Home and End go to the first and last row, Enter chooses, typing the start of a label jumps to it.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Frosted` | `bool` | `false` | A translucent surface that blurs what is behind it (72% of its color, a 20 pixel backdrop blur). |
| `Open` | `bool` | `false` | Whether the menu is showing; Escape and a press outside write false. Two-way: give it a bare reference and the view writes it back. |
| `Anchor` | `str` |  | The name of the node in the calling view the menu sits against. |
| `Context_Target` | `str` |  | The name of a node in the calling view whose context menu this is: a right-click or a long press on it opens the menu at that point, the Menu key or Shift+F10 below it. |
| `Label` | `str` |  | The accessible name of the menu: the label of the control that opens it (a submenu is named by its parent row). |
| `Items` | `list` | `[]` | The rows: {value, label} and optionally {icon, shortcut, checked, disabled, destructive, submenu}; {divider: true}; {heading: Text}. |
| `Chosen` | `any` |  | The value of the item last pressed. Two-way: give it a bare reference and the view writes it back. |
| `Mode` | `plain` or `check` or `radio` | `plain` | plain: actions; check: items flip their checks; radio: one item is checked. |
| `Checks` | `list` | `[]` | check mode: the values that are checked. Two-way: give it a bare reference and the view writes it back. |
| `Selected` | `any` |  | radio mode: the value that is checked. Two-way: give it a bare reference and the view writes it back. |
| `Placement` | `below` or `above` or `start` or `end` | `below` | Which side of the anchor; it flips or shifts to fit. |
| `Width` | `float` | `200` | How wide the menu is, from 112 to 280 pixels. |
| `Focus_First` | `bool` | `false` | When it opens, the focus moves to its first row (a menu opened with the keyboard). |
| `Focus_Checked` | `bool` | `false` | When it opens, the focus moves to its checked row (the selected one of a radio menu) before `Focus_First` applies; with no checked row it goes where `Focus_First` says. |
| `Focus_Last` | `bool` | `false` | When it opens, the focus moves to its last row (a menu opened with the up arrow). Focus_First wins when both are set. |
| `Modal` | `bool` | `false` | The menu blocks input beneath it and keeps focus inside, with no scrim: the lift after a long press that opened it is then no click. |
| `On_Pick` | `handler` |  | Called after an item has been chosen (a submenu uses it to close the menu it came from). |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `surface` (Container), `row` (Container), `divider` (Divider), `heading` (Text), `item` (MenuItem), `parent_item` (MenuItem), `sub` (Menu).

Its look is in [`Menu_Stylesheet.tdl`](../stylesheets/menus/menu.md).

### `MenuItem`

One row of a menu (Material 3): 48 pixels tall, `label_large` text, an optional 24 pixel leading icon, trailing text such as a keyboard shortcut, and a chevron when it opens a submenu. `Checked` makes it a checkable item: true shows a check where the icon would be, false leaves the space, and nothing (null) is no check at all. It is pressable (a state layer, a ripple, Enter); `Handlers: {On_Click: ...}` on the call is what a press does. Roles: a `menuitem`, with `Checked` for a checkable one (the engine has no `menuitemcheckbox` or `menuitemradio` role) and `Expanded` for a submenu parent while its submenu is open.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Label` | `str` |  | The text. |
| `Icon` | `str` |  | A leading icon. |
| `Trailing_Text` | `str` |  | Text at the end, such as a shortcut. |
| `Hint` | `str` |  | A line of explanation under the label (`body_small`, `on_surface_variant`, up to two lines): the row grows to hold it. |
| `Checked` | `any` |  | true: a check shows; false: its space is kept; empty: not checkable. |
| `Submenu` | `bool` | `false` | A chevron at the end: the item opens another menu. |
| `Expanded` | `bool` | `false` | A submenu item: whether its submenu is open (what a screen reader hears; an item without a submenu has no such state). |
| `Disabled` | `bool` | `false` | Dimmed, not focusable, and it does not respond. |
| `Destructive` | `bool` | `false` | The item does something that loses data: its label and icon are drawn in the error color. |
| `Action` | `str` |  | The name of an action in `app.actions`: the item takes its label, icon, shortcut text and checked state from it (what the call sets itself wins), follows its enabled state and a press invokes it. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `lead` (Icon), `lead_space` (Container), `label` (Text), `filler` (Container), `trailing` (Text), `chevron` (Icon).

Its look is in [`MenuItem_Stylesheet.tdl`](../stylesheets/menus/menu-item.md).

## Using it

```tdl
Container {
  Name: editor
  Style { Width: 480, Height: 360 }
  Children {
    Button {
      Name: more
      Label: More
      Handlers {
        On_Click { Set { Target: open, Value: <| True |> } }
      }
    }
    Menu {
      Open: <| open |>
      Anchor: more
      Chosen: <| command |>
      Items {
        Item { Value: cut, Label: Cut, Shortcut: "Ctrl+X" }
        Item { Value: copy, Label: Copy, Icon: content_copy }
        Item { Divider: true }
        Item { Value: share, Label: Share, Submenu { Item { Value: mail, Label: Mail }, Item { Value: link, Label: Link } } }
      }
    }
  }
}
```

## Using it in Python

```python
from tess_ui.widgets import menu

# a list in place of the function is a submenu, opened as in the view (see Submenus of a menu in the overlays guide)
actions = menu(app.window, [("Cut", viewmodel.cut), ("Share", [("Mail", viewmodel.mail), ("Link", viewmodel.link)])], width=200)
actions.open(save.node)
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# Menu_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: Menu
    Part: surface
    Style { Background: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Overlays](../guide/overlays.md)
- [Effects](../guide/effects.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
