# StepperStep_Stylesheet.tdl

The look of a Stepper step: as tall as a control (40, 32, 28 dp at default, compact, dense; 40, 36, 34 with a description line), a pill for the state layer, at least 24 dp each way, padded 8 dp (4 at dense) at each side, and a marker, a circle of 28, 24, 20 dp, 8 dp (4 at dense) before the text. A current, completed or error marker is filled `primary`, `primary` or `Error` with the content in `on_primary` or `on_error`; a step not started or skipped has a 1 dp `outline` ring and `on_surface_variant` content; a step that cannot be chosen (a DISABLED one, or a later one of a linear stepper) is disabled, and the toolkit shows a disabled node at 38 percent. The label is `on_surface_variant` (not started, skipped), `on_surface` (current, completed) or `Error`, 700 weight on the current step; the error text under it is `Error`.

The look of [`StepperStep`](../../components/stepper.md) (in [Stepper](../../components/stepper.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: StepperStep
Tesserae: "0.6"
---
# The look of a Stepper step: as tall as a control (40, 32, 28 dp at default, compact, dense; 40, 36, 34 with a description line), a pill for the state layer, at least 24 dp each way, padded
# 8 dp (4 at dense) at each side, and a marker, a circle of 28, 24, 20 dp, 8 dp (4 at dense) before the text. A current, completed or error marker is filled `primary`, `primary` or `error` with the
# content in `on_primary` or `on_error`; a step not started or skipped has a 1 dp `outline` ring and `on_surface_variant` content; a step that cannot be chosen (a DISABLED one, or a later one of a linear stepper) is disabled, and the toolkit shows a disabled node at 38 percent. The label is
# `on_surface_variant` (not started, skipped), `on_surface` (current, completed) or `error`, 700 weight on the current step; the error text under it is `error`.
Styles {
  Rule {
    Widget: StepperStep
    Style {
      Height: <| row['height'] |>
      Min_Width: 24
      Min_Height: 24
      Corner_Radius: full
      Gap: <| density_token(density or 'default', 'icon_label_gap') |>
      Padding: <| {'left': density_token(density or 'default', 'stepper_pad_x'), 'right': density_token(density or 'default', 'stepper_pad_x'), 'top': 0, 'bottom': 0} |>
      Width: <| '100%' if vertical else 'auto' |>
    }
  }
  Rule {
    Widget: StepperStep
    Part: marker
    Style {
      Width: <| density_token(density or 'default', 'stepper_marker') |>
      Height: <| density_token(density or 'default', 'stepper_marker') |>
      Min_Width: <| density_token(density or 'default', 'stepper_marker') |>
      Corner_Radius: full
      Transition { Background: 150 }
      Background: <| row['fill'] or 'transparent' |>
      Border_Width: <| 0 if row['fill'] else 1 |>
      Border_Color: outline
    }
  }
  Rule {
    Widget: StepperStep
    Part: glyph
    Style {
      Width: <| density_token(density or 'default', 'stepper_glyph') |>
      Height: <| density_token(density or 'default', 'stepper_glyph') |>
      Foreground: <| row['mark'] |>
    }
  }
  Rule { Widget: StepperStep, Part: number, Style { Foreground: <| row['mark'] |> } }
  Rule {
    Widget: StepperStep
    Part: text
    Style {
      Flex: <| 'expand_horizontal' if vertical else 'none' |>
      Min_Width: 0
      Width: <| 'auto' if (vertical or row['text_width'] <= 0) else row['text_width'] |>
    }
  }
  Rule { Widget: StepperStep, Part: label, Style { Foreground: <| row['label_color'] |>, Min_Width: 0, Width: <| '100%' if vertical else 'auto' |> } }
  Rule { Widget: StepperStep, Part: description, Style { Foreground: <| 'error' if row['invalid'] else 'on_surface_variant' |>, Min_Width: 0, Width: <| '100%' if vertical else 'auto' |> } }
}
```

## How it reaches the view

Each rule names `Widget: StepperStep` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `StepperStep` itself

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| row['height'] \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Min_Width` | `24` | The least width it can take. |
| always | `Min_Height` | `24` | The least height it can take. |
| always | `Corner_Radius` | `full` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Gap` | `<\| density_token(density or 'default', 'icon_label_gap') \|>` | Space between its children. |
| always | `Padding` | `<\| {'left': density_token(density or 'default', 'stepper_pad_x'), 'right': density_token(density or 'default'…` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |
| always | `Width` | `<\| '100%' if vertical else 'auto' \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |

### `marker` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Width` | `<\| density_token(density or 'default', 'stepper_marker') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `<\| density_token(density or 'default', 'stepper_marker') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Min_Width` | `<\| density_token(density or 'default', 'stepper_marker') \|>` | The least width it can take. |
| always | `Corner_Radius` | `full` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Transition` | `{ Background: 150 }` | Which style changes ease to their new value: a duration in milliseconds, or `{Duration, easing, bounce}`. `all` covers every one that can. A node is where it says when first drawn; only a change eases. |
| always | `Background` | `<\| row['fill'] or 'transparent' \|>` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Border_Width` | `<\| 0 if row['fill'] else 1 \|>` | The width of its border, in pixels. |
| always | `Border_Color` | `outline` | The color of its border: a color or a gradient. |

### `glyph` (Icon)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Width` | `<\| density_token(density or 'default', 'stepper_glyph') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `<\| density_token(density or 'default', 'stepper_glyph') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Foreground` | `<\| row['mark'] \|>` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `number` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `<\| row['mark'] \|>` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `text` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Flex` | `<\| 'expand_horizontal' if vertical else 'none' \|>` | How it takes room in its parent: `none` (the default) is as big as its content and never squeezed, `expand_horizontal` and `expand_vertical` take the room left over in that direction, `fill` both. |
| always | `Min_Width` | `0` | The least width it can take. |
| always | `Width` | `<\| 'auto' if (vertical or row['text_width'] <= 0) else row['text_width'] \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |

### `label` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `<\| row['label_color'] \|>` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |
| always | `Min_Width` | `0` | The least width it can take. |
| always | `Width` | `<\| '100%' if vertical else 'auto' \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |

### `description` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `<\| 'error' if row['invalid'] else 'on_surface_variant' \|>` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |
| always | `Min_Width` | `0` | The least width it can take. |
| always | `Width` | `<\| '100%' if vertical else 'auto' \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: StepperStep
    Part: marker
    Style { Background: tertiary }
  }
}
```
