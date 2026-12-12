# Peek_Stylesheet.tdl

The look of Peek: the body is `surface_container` with square corners and no shadow (a peek is part of its place, not a raised surface), the handle is `on_surface_variant` drawn at `Handle_Opacity` (the tab and the handle take no fill of their own). High contrast draws a 1 dp `outline` stroke round the body.

The look of [`Peek`](../../components/peeks.md) (in [Peeks](../../components/peeks.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: Peek
Tesserae: "0.6"
---
# The look of Peek: the body is `surface_container` with square corners and no shadow (a peek is part of its place, not a raised surface), the handle is `on_surface_variant` drawn at `Handle_Opacity`
# (the tab and the handle take no fill of their own). High contrast draws a 1 dp `outline` stroke round the body.
Styles {
  Rule {
    Widget: Peek
    Part: body
    Style {
      Background: surface_container
      Corner_Radius: 0
      Elevation: 0
      Border_Width: <| 1 if app.high_contrast else 0 |>
      Border_Color: outline
    }
  }
}
```

## How it reaches the view

Each rule names `Widget: Peek` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `body` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `surface_container` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Corner_Radius` | `0` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Elevation` | `0` | A shadow level, 0 to 5. |
| always | `Border_Width` | `<\| 1 if app.high_contrast else 0 \|>` | The width of its border, in pixels. |
| always | `Border_Color` | `outline` | The color of its border: a color or a gradient. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: Peek
    Part: body
    Style { Background: tertiary }
  }
}
```
