# SwipeActions_Stylesheet.tdl

The look of SwipeActions: the row slides 200 ms (no time under reduced motion) over actions that are `secondary_container` (a destructive one `Error`), each 80 dp wide by default with a 24 dp icon over a `label_medium` label.

The look of [`SwipeActions`](../../components/swipe-actions.md) (in [Swipe actions](../../components/swipe-actions.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: SwipeActions
Tesserae: "0.6"
---
# The look of SwipeActions: the row slides 200 ms (no time under reduced motion) over actions that are `secondary_container` (a destructive one `error`), each 80 dp wide by default with a 24 dp icon over a `label_medium` label.
Styles {
  Rule { Widget: SwipeActions, Part: start_icon, Style { Foreground: on_secondary_container, Width: 24, Height: 24 } }
  Rule { Widget: SwipeActions, Part: end_icon, Style { Foreground: on_secondary_container, Width: 24, Height: 24 } }
}
```

## How it reaches the view

Each rule names `Widget: SwipeActions` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `start_icon` (Icon)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_secondary_container` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |
| always | `Width` | `24` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `24` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |

### `end_icon` (Icon)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_secondary_container` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |
| always | `Width` | `24` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `24` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: SwipeActions
    Part: start_icon
    Style { Foreground: tertiary }
  }
}
```
