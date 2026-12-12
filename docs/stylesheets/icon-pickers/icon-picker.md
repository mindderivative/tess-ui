# IconPicker_Stylesheet.tdl

The look of IconPicker: the button that opens a popup (`field`, with its trigger pressable over it) is 48 pixels tall with no density (a control's height otherwise: 40, 32, 28, with corners of half that, as the choice picker's button) with 12 pixel corners, 12 pixels of padding and a 1 pixel `outline` border, and the layer is a `surface_container` surface with 12 pixel corners and 8 pixels of padding at level 2. The button has the state layer, ripple and focus ring of any pressable node, and a disabled one fades to 38%.

The look of [`IconPicker`](../../components/icon-pickers.md) (in [Icon picker](../../components/icon-pickers.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: IconPicker
Tesserae: "0.6"
---
# The look of IconPicker: the button that opens a popup (`field`, with its trigger pressable over it) is 48 pixels tall with no density (a control's height otherwise: 40, 32, 28, with corners of half that, as the choice picker's button) with 12 pixel corners, 12 pixels of padding and a 1 pixel `outline` border, and the layer is a
# `surface_container` surface with 12 pixel corners and 8 pixels of padding at level 2. The button has the state layer, ripple and focus ring of any pressable node, and a disabled one fades to 38%.
Styles {
  Rule {
    Widget: IconPicker
    Part: field
    Style {
      Min_Height: <| 48 if density == '' else density_token(density, 'control_height') |>
      Corner_Radius: <| 12 if density == '' else density_token(density, 'control_height') / 2 |>
      Border_Width: 1
      Border_Color: outline
      Padding: <| {'left': 12 if density == '' else density_token(density, 'field_padding_x'), 'right': 12 if density == '' else density_token(density, 'field_padding_x'), 'top': 0, 'bottom': 0} |>
    }
  }
  Rule { Widget: IconPicker, Part: trigger, Style { Corner_Radius: <| 12 if density == '' else density_token(density, 'control_height') / 2 |> } }
  Rule {
    Widget: IconPicker
    Part: surface
    Style { Background: surface_container, Corner_Radius: 12, Padding: 8, Elevation: 2 }
  }
}
```

## How it reaches the view

Each rule names `Widget: IconPicker` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `field` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Min_Height` | `<\| 48 if density == '' else density_token(density, 'control_height') \|>` | The least height it can take. |
| always | `Corner_Radius` | `<\| 12 if density == '' else density_token(density, 'control_height') / 2 \|>` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Border_Width` | `1` | The width of its border, in pixels. |
| always | `Border_Color` | `outline` | The color of its border: a color or a gradient. |
| always | `Padding` | `<\| {'left': 12 if density == '' else density_token(density, 'field_padding_x'), 'right': 12 if density == '' …` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |

### `trigger` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Corner_Radius` | `<\| 12 if density == '' else density_token(density, 'control_height') / 2 \|>` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |

### `surface` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `surface_container` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Corner_Radius` | `12` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Padding` | `8` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |
| always | `Elevation` | `2` | A shadow level, 0 to 5. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: IconPicker
    Part: surface
    Style { Background: tertiary }
  }
}
```
