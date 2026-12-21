# Stepper_Stylesheet.tdl

The look of Stepper: a connector is a line of 2 dp (1 at dense) that is at least 16 dp long (12 at dense), 8 dp (4 at dense) from the steps beside it, `primary` after a completed step and before the current one and `outline_variant` otherwise. Horizontally the connectors share the room the steps leave, and meet the markers' center line; vertically a connector hangs below a marker on its center line.

The look of [`Stepper`](../../components/stepper.md) (in [Stepper](../../components/stepper.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: Stepper
Tesserae: "0.6"
---
# The look of Stepper: a connector is a line of 2 dp (1 at dense) that is at least 16 dp long (12 at dense), 8 dp (4 at dense) from the steps beside it, `primary` after a completed step and before the
# current one and `outline_variant` otherwise. Horizontally the connectors share the room the steps leave, and meet the markers' center line; vertically a connector hangs below a marker on its center line.
Styles {
  Rule { Widget: Stepper, Part: list, Style { Gap: <| density_token(density or 'default', 'icon_label_gap') |> } }
  Rule { Widget: Stepper, Part: item, Style { Gap: <| density_token(density or 'default', 'icon_label_gap') |> } }
  Rule { Widget: Stepper, Part: summary, Style { Gap: <| 2 if density == 'dense' else 4 |> } }
  Rule { Widget: Stepper, Part: announce_current, Style { Foreground: on_surface } }
  Rule { Widget: Stepper, Part: announce_errors, Style { Foreground: error } }
  Rule { Widget: Stepper, Part: summary_text, Style { Foreground: on_surface } }
  Rule { Widget: Stepper, Part: summary_label, Style { Foreground: on_surface_variant } }
  Rule {
    Widget: Stepper
    Part: connector
    Style {
      Height: <| density_token(density or 'default', 'stepper_connector') |>
      Min_Width: <| density_token(density or 'default', 'stepper_connector_min') |>
    }
  }
  Rule {
    Widget: Stepper
    Part: vconnector
    Style {
      Width: <| density_token(density or 'default', 'stepper_connector') |>
      Height: <| density_token(density or 'default', 'stepper_connector_min') |>
      Margin_Start: <| density_token(density or 'default', 'stepper_pad_x') + (density_token(density or 'default', 'stepper_marker') - density_token(density or 'default', 'stepper_connector')) / 2 |>
    }
  }
}
```

## How it reaches the view

Each rule names `Widget: Stepper` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `list` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Gap` | `<\| density_token(density or 'default', 'icon_label_gap') \|>` | Space between its children. |

### `item` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Gap` | `<\| density_token(density or 'default', 'icon_label_gap') \|>` | Space between its children. |

### `summary` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Gap` | `<\| 2 if density == 'dense' else 4 \|>` | Space between its children. |

### `announce_current` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `announce_errors` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `error` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `summary_text` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `summary_label` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `connector` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'stepper_connector') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Min_Width` | `<\| density_token(density or 'default', 'stepper_connector_min') \|>` | The least width it can take. |

### `vconnector` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Width` | `<\| density_token(density or 'default', 'stepper_connector') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `<\| density_token(density or 'default', 'stepper_connector_min') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Margin_Start` | `<\| density_token(density or 'default', 'stepper_pad_x') + (density_token(density or 'default', 'stepper_marke…` | Space outside it on the side text starts from: the left in `ltr`, the right in `rtl`. It wins over `Margin` for that side. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: Stepper
    Part: announce_current
    Style { Foreground: tertiary }
  }
}
```
