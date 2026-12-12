# FormRow_Stylesheet.tdl

The look of FormRow: no fill, border or shape of its own. The label is on_surface, the markers on_surface_variant and the "required" marker and the error line error. The label is padded at the top so that its first line is centered on the first control line (the control height of the density less the 20 dp line, halved), and so is the reset button's box: it is as high as the control. The help line is body_small in on_surface_variant.

The look of [`FormRow`](../../components/form-rows.md) (in [Form row](../../components/form-rows.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: FormRow
Tesserae: "0.6"
---
# The look of FormRow: no fill, border or shape of its own. The label is on_surface, the markers on_surface_variant and the "required" marker and the error line error. The label is padded at the top so
# that its first line is centered on the first control line (the control height of the density less the 20 dp line, halved), and so is the reset button's box: it is as high as the control. The help line is body_small in on_surface_variant.
Styles {
  Rule {
    Widget: FormRow
    Part: label_text
    Style {
      Foreground: on_surface
      Padding: <| {'left': 0, 'right': 0, 'top': (density_token(density or 'default', 'control_height') - 20) / 2, 'bottom': 0} |>
    }
  }
  Rule { Widget: FormRow, Part: required, Style { Foreground: error } }
  Rule { Widget: FormRow, Part: marker_text, Style { Foreground: on_surface_variant } }
  Rule { Widget: FormRow, Part: help_line, Style { Foreground: on_surface_variant } }
  Rule { Widget: FormRow, Part: error_icon, Style { Foreground: error } }
  Rule { Widget: FormRow, Part: error_text, Style { Foreground: error } }
}
```

## How it reaches the view

Each rule names `Widget: FormRow` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `label_text` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |
| always | `Padding` | `<\| {'left': 0, 'right': 0, 'top': (density_token(density or 'default', 'control_height') - 20) / 2, 'bottom':…` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |

### `required` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `error` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `marker_text` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `help_line` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `error_icon` (Icon)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `error` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `error_text` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `error` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: FormRow
    Part: label_text
    Style { Foreground: tertiary }
  }
}
```
