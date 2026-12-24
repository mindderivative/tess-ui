# Lists

*Containment*

## In Material Design 3

A list is a column of rows, each a headline with optional leading and trailing content and supporting text.

## In Tesserae

`ListItem` is a view Tesserae ships (`ListItem_View.tdl`): a row as wide as its place, 56, 72 or 88 pixels tall by its lines. A list is a
container of them (or a `For:`, or a `VirtualList`, over your data).

The `Headline` is the first line, `Supporting` the line under it and `Overline` a small line above it; they set the height (56 for one line, 72 for two, 88 for three) unless
`Lines` says. Before the text goes a 24 pixel `Leading_Icon`, a 40 pixel circle holding the letters of `Leading_Text`, or a 56 pixel `Leading_Image`; after it a `Trailing_Text` or a
`Trailing_Icon`. With `Selectable` a press flips `Selected`, and a selected row is `secondary_container`. `Divider` draws a line along the bottom edge.

In Python, `list_(...)` takes two options (both off by default). `empty_text="No messages"` makes a list with no rows show that text centered (`body_medium`, `on_surface_variant`) and say it politely to a
screen reader, instead of raising; the list keeps its role and `label`. `on_context(index)` is called with the row's place when its context menu is asked for: a right-click on it, or the Menu key or
Shift+F10 on the focused row. In a view, `On_Context` on a row (a `ListItem` call or any node) is the same request. Not built: an empty state for a `VirtualList` (it builds nothing for no rows).

A `VirtualList` keeps a current row by its place in the list: bind `Active` and Up, Down, Page Up, Page Down, Home and End move it (a Page is a viewport less a tenth), scrolling the row into view
and building it; `scroll_to_index('list', 5000, 'center')` in a handler scrolls any row into view. Not built: skipping disabled rows, type-ahead, Enter and Space on the current row.

Your own content goes in the `Leading` and `Trailing` slots (`Slot: trailing` on a child): a switch, a checkbox, a button. `Handlers { On_Click: ... }` on
the call is what a press does. A section's header can hold the top of a `ScrollView` while its rows scroll past: give it `Style { Sticky: 0 }`. For actions behind a swiped row, put the row inside [`SwipeActions`](swipe-actions.md).

A list the user can reorder is a `Container` with `Reorderable: true` whose children are the rows (a `For` over the app's list with a `Key`, so each row keeps its identity). The toolkit never
changes the app's list: a move runs `On_Reorder` with `event.from_index`, `event.to_index` (where the row ends up) and `event.reason` (`pointer` or `keyboard`), and the ViewModel moves the item, for example
`On_Reorder { Call { Action: move_row, Args: [<| event.from_index |>, <| event.to_index |>] } }`. With the pointer, press a row and move 4 pixels: the row shows the dragged state, a ghost of it follows
the pointer, a 2 pixel line in `primary` shows the gap it would go to, and a scrolling parent scrolls while the pointer is within 24 pixels of its edge. Letting go in the list moves the row; Escape, or
the pointer capture lost, cancels and nothing moves. With the keyboard, Alt+Up and Alt+Down move the focused row one place (the first row does not go up, the last not down), and a live region says
`Moved to position 3 of 7`. Nothing animates, so reduced motion changes nothing: the rows jump when the app's list does. Not built: the screen reader's own move up and move down actions (the toolkit has no
custom action for a row), and reordering a `VirtualList`.

The rows lie along the container's `Flex_Direction` (a `Container` with none is horizontal, as in the engine): rows in a row move with Alt+Left and Alt+Right and a vertical gap line, and a row that wraps
takes the gap in the line the pointer is nearest to. `Reorder_Items: name` makes only the children of that name rows, and a `ScrollView` takes `Reorderable` too. `Tabs` and `ChipGroup` use this (`Reorderable` and `On_Reorder`).

A row can also be dragged to another container: `Drag_Source: true` with a `Drag_Kind` and a `Drag_Payload` on the row (a `Container` around its content), and `Drop_Target: true` with `Drop_Accepts: ["file-row"]` and `On_Drop` on the container
that takes it (the payload is `event.payload`; the ViewModel moves the data). The target outlines in `primary` while a drag it takes is over it, a target that does not take the kind shows not allowed, and Escape cancels. A row that is a source is
not moved by the pointer inside a `Reorderable` list (Alt+Up and Alt+Down still work); there is no keyboard drag, so offer the same action as a menu item or a shortcut. See [Gestures](../guide/gestures.md#dragging-something-to-another-container).

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `ListItem { ... }`. A file of the same name in your project replaces it.

### `ListItem`

The Material 3 list item: one, two or three lines of text with something before it and something after it. `Headline` is the first line, `Supporting` the second, and an `Overline` goes above the headline; the item is 56, 72 or 88 pixels tall by how many of those it has (`Lines` overrides). Before the text: a `Leading_Icon`, a `Leading_Text` in a circle (an avatar), a `Leading_Image` (56 pixels), or your own content in the `Leading` slot. After it: a `Trailing_Text`, a `Trailing_Icon`, or your own content in the `Trailing` slot (a switch, a checkbox, a button). It is pressable (a state layer, a ripple, Enter); `Handlers: {On_Click: open}` on the call is what a press does. With `Selectable` a press flips `Selected`, and a selected item is `secondary_container`. `Divider` draws a line along its bottom edge.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Headline` | `str` |  | The first line. |
| `Supporting` | `str` |  | The line under the headline. |
| `Overline` | `str` |  | A small line above the headline. |
| `Leading_Icon` | `str` |  | An icon before the text. |
| `Leading_Text` | `str` |  | One or two letters in a circle before the text (an avatar). |
| `Leading_Image` | `str` |  | A picture before the text, 56 pixels, relative to the view. |
| `Trailing_Text` | `str` |  | Small text after it. |
| `Trailing_Icon` | `str` |  | An icon after it. |
| `Lines` | `int` | `0` | 1, 2 or 3 lines; 0 works it out from the text it has. |
| `Selectable` | `bool` | `false` | A press flips `Selected`. |
| `Selected` | `bool` | `false` | Whether it is selected. Two-way: give it a bare reference and the view writes it back. |
| `Pickable` | `bool` | `false` | The row is a choice in a list that does the selecting (a selectable `list_` sets it): it tells assistive technology whether it is selected, and a press does not flip `Selected` itself. |
| `Disabled` | `bool` | `false` | Dimmed, not focusable, and it does not respond. |
| `Divider` | `bool` | `false` | A line along the bottom edge. |
| `Actionable` | `bool` | `true` | Whether the row is a Tab stop that a press and Enter act on. False for a row that only shows something (a plain list's row): it takes no focus (Focus none). |

Children go in the `leading` slot, the `trailing` slot.

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `leading_icon` (Icon), `avatar` (Container), `avatar_text` (Text), `picture` (Image), `text` (Container), `overline` (Text), `headline` (Text), `supporting` (Text), `trailing_text` (Text), `trailing_icon` (Icon), `line` (Divider).

Its look is in [`ListItem_Stylesheet.tdl`](../stylesheets/lists/list-item.md).

## Using it

```tdl
Container {
  Name: mail
  Style { Flex_Direction: vertical, Width: 360, Height: 300 }
  Children {
    ListItem {
      Headline: Inbox
      Supporting: "12 unread"
      Leading_Icon: home
      Trailing_Text: "5m"
      Divider: true
      Handlers {
        On_Click: open_inbox
      }
    }
    ListItem {
      Headline: Wi-Fi
      Supporting: Connected
      Children {
        Switch {
          Slot: trailing
          Selected: <| wifi |>
        }
      }
    }
  }
}
```

## Using it in Python

```python
from tess_ui.widgets import list_, list_item

rows = list_(app.window, [list_item(app.window, name) for name in ("Inbox", "Sent", "Drafts")], width=320)
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# ListItem_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: ListItem
    Part: headline
    Style { Foreground: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Lists](../guide/lists.md)
- [Effects](../guide/effects.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
