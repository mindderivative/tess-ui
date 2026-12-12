# Status bar

*Beyond MD3*

## In Material Design 3

Material Design 3 has no status bar. A desktop app often wants one, so this is a thin strip in MD3's
surface and *label* style.

## In Tesserae

`StatusBar` is a view Tesserae ships (`StatusBar_View.tdl`): a 24 pixel `surface_container` strip as wide as the place it is put in, with
`label_small` text in `on_surface_variant`.

Each of `Items` is `{Text}` and optionally `{Icon, Side, Value, Tooltip}`; `Side` is `start` (the default), `center` or `end`. `Text` (a string) is a shorthand for one message
at the start, and `Width` sets the bar's width instead of the place it is put in. `Progress` (0 to 1) shows a 4 pixel determinate indicator along the top edge, and `Busy`
one with no end. `Clicked` is two-way: the `Value` of the item last pressed.

An item with a `Value` is a button: it has a state layer, a tooltip if it has one, and pressing it sets `Clicked`. The centre section is centred on the
bar whatever the sides hold. Each text is one line with an ellipsis, and each
message or item is announced politely by its own text, not the whole bar.

When the bar is too narrow, space is taken in a fixed order. First the start message shrinks to an ellipsis, down to 120 pixels, and its whole text becomes its tooltip. Then the
center items drop and then the end items: within a section the order of `Items` is the priority, so the last item goes first and the first item last (a start item beyond the
message goes only after those). The widths are measured, and the center stays centered however much the sides hold. A dropped item is gone from the bar; keep the command it
stood for somewhere else, such as a menu.

An item with `Error: true` (or `Kind: error`) is an error message: its text is in the `error` color, it has a leading icon (`error`, or its own `Icon`), and it is announced at once, as an `alert` with an assertive
live region (its text is the part `error_text`), where other text is polite. Text is announced when it changes, so the same text set twice is announced once. Not built: a queue with a limit of one
announcement a second, and the rule that an error stays until it is replaced (the application sets and clears the item).

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `StatusBar { ... }`. A file of the same name in your project replaces it.

### `StatusBar`

A status bar (a desktop convention, not Material 3): a thin strip at the bottom of a window with short items on its left, center and right. `Items` is a list of {text} and optionally {icon, side, value, tooltip, error, kind}: `Side` is start (the default), center or end; an item with a `Value` can be pressed, and pressing it sets `Clicked` to the value; `Tooltip` explains it. `Progress` (0 to 1) or `Busy` shows a 4 pixel indicator along the top edge. An item with `Error: true` (or `Kind: error`) is an error message: its text is in `Error` and it has a leading icon (`Error` unless it has its own), and it is announced at once (an `alert`, live `assertive`; its text is the part `error_text`) where other text is polite. Text is announced when it changes, so the same text set twice is announced once. When the bar is too narrow (its width is measured, see `tess_ui/statusbar.py`) the start message shrinks to an ellipsis first (to 120 dp, with its whole text as a tooltip), then the center items drop, then the end items: within a section the last item in the list goes first.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Text` | `str` |  | One message at the start, for a bar that only says one thing; the same as a first item {text}. |
| `Width` | `any` |  | The bar's width; the width of its place when not given. |
| `Items` | `list` | `[]` | The items, each {text} and optionally {icon, side, value, tooltip, error, kind}: `Error: true` or `Kind: error` makes an error message. |
| `Progress` | `any` |  | 0 to 1: a determinate indicator along the top edge. Empty shows none. |
| `Busy` | `bool` | `false` | An indicator with no end along the top edge. |
| `Clicked` | `any` |  | The value of the item last pressed. Two-way: give it a bare reference and the view writes it back. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `section` (Container), `note` (Container), `note_icon` (Icon), `error_note` (Container), `error_text` (Text), `note_text` (Text), `item` (Container), `icon` (Icon), `error_item_text` (Text), `text` (Text), `edge` (Container), `bar` (LinearProgress).

Its look is in [`StatusBar_Stylesheet.tdl`](../stylesheets/status-bar/status-bar.md).

## Using it

```tdl
Container {
  Name: editor
  Style { Flex_Direction: vertical, Width: 640, Height: 200 }
  Children {
    StatusBar {
      Clicked: <| item |>
      Busy: <| saving |>
      Items {
        Item { Text: Ready }
        Item { Text: Saved, Side: center }
        Item { Text: "Ln 4, Col 2", Side: end, Value: goto, Tooltip: "Go to line" }
        Item { Text: UTF-8, Side: end, Icon: home, Value: encoding }
      }
    }
  }
}
```

## Using it in Python

```python
from tess_ui.widgets import status_bar

status = status_bar(app.window, "Ready", style={"height": 32})
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# StatusBar_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: StatusBar
    Part: text
    Style { Foreground: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Windows And Docks](../guide/windows-and-docks.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
