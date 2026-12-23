# Floating action buttons

*Actions*

## In Material Design 3

A floating action button (FAB) is the screen's most important action, as an icon in a prominent container.
There are four colours (primary, secondary, tertiary and surface) and three sizes: small (40dp), the
default (56dp) and large (96dp).

## In Tesserae

`Fab` is a view Tesserae ships (`Fab_View.tdl`): one widget for the four colours and three sizes, and for the extended form too (give it a
`Label`).

The glyph is 24 pixels, 36 on a large FAB, and the corners are 12, 16 and 28 pixels for the three sizes. A collapsed extended FAB shows only its icon, and its
label becomes its tooltip; the label is also the accessible name.

With an app density the sizes follow it: small, medium and large are 40, 56 and 96 pixels by default, 32, 48 and 72 at compact and 28, 40 and 56 at dense, with the glyph 24, 24 and 36, then 20, 24 and 28, then 20, 20 and 24. An extended FAB is 56, 40 and 32 tall, with 16 before the icon and 20 after the text, then 12 and 16, then 8 and 12, and a gap of 8, 8 and 4. The corners stay.

It rests at elevation level 3, lifts to 4 when hovered and settles to 3 when pressed. To collapse as a list scrolls down and extend as it scrolls up, bind
`Collapsed: "<| way == 'down' |>"` to the `Scroll_Direction` of the list. Not built: easing the collapse and the extend (the width goes between a number and `auto`,
which the engine does not animate, so the FAB changes shape at once), and the FAB menu.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `Fab { ... }`. A file of the same name in your project replaces it.

### `Fab`

The Material 3 floating action button, and its extended form: an icon in a prominent container, with a label beside it when `Label` is given. In four colours (`Variant`: primary, secondary, tertiary, surface) and three sizes (`Size`: small 40, medium 56, large 96). An extended FAB collapses to just its icon when `Collapsed` is true; bind that to the way a list scrolls (`Collapsed: "<| way == 'down' |>"`) for the usual behaviour. `Label` names it for a screen reader and, when it is only an icon, is its tooltip; with no `Label` the icon's name (`add`, `edit note`, in the app's language where a catalog has it with the context `icon name`) is the name and the tooltip, so it is never unnamed. `Handlers: {On_Click: add}` on the call is what a press does. Colours, sizes and how it lifts are in Fab_Stylesheet.tdl.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Icon` | `str` |  | The icon. |
| `Label` | `str` |  | The text beside the icon (an extended FAB); also its accessible name. |
| `Variant` | `primary` or `secondary` or `tertiary` or `surface` | `primary` | The container color. |
| `Size` | `small` or `medium` or `large` | `medium` | 40, 56 or 96 pixels (32, 48, 72 at compact density; 28, 40, 56 at dense). An extended FAB is 56 tall (40, 32). |
| `Collapsed` | `bool` | `false` | An extended FAB shows only its icon. |
| `Disabled` | `bool` | `false` | Dimmed, not focusable, and it does not respond. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `icon` (Icon), `label` (Text).

Its look is in [`Fab_Stylesheet.tdl`](../stylesheets/fabs/fab.md).

## Using it

```tdl
Container {
  Name: inbox
  Style { Flex_Direction: vertical, Width: 360, Height: 480 }
  Children {
    ScrollView {
      Scroll_Direction: <| way |>
      Style { Height: 400 }
      Children {
        Text {
          Text: Messages
          Typography_Role: body_medium
          Style { Foreground: on_surface }
        }
      }
    }
    Fab {
      Icon: add
      Label: Compose
      Collapsed: <| way == 'down' |>
      Handlers {
        On_Click: compose
      }
    }
  }
}
```

## Using it in Python

```python
from tess_ui.widgets import fab

add = fab(app.window, "add", size="default", variant="primary")
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# Fab_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: Fab
    Variant: primary
    Part: icon
    Style { Foreground: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
