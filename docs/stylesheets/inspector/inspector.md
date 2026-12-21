# Inspector_Stylesheet.tdl

The look of the Inspector panel: a `surface` page, the node facts on a `surface_container_low` card with the names in `on_surface_variant` and the values in `on_surface`, and the status line in `on_surface_variant`.

The look of [`Inspector`](../../components/inspector.md) (in [Inspector](../../components/inspector.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: Inspector
Tesserae: "0.6"
---
# The look of the Inspector panel: a `surface` page, the node facts on a `surface_container_low` card with the names in `on_surface_variant` and the values in `on_surface`, and the status line in `on_surface_variant`.
Styles {
  Rule { Widget: Inspector, Style { Background: surface } }
  Rule { Widget: Inspector, Part: detail, Style { Background: surface_container_low, Corner_Radius: 8, Min_Height: 120 } }
  Rule { Widget: Inspector, Part: fact_label, Style { Foreground: on_surface_variant } }
  Rule { Widget: Inspector, Part: fact_value, Style { Foreground: on_surface } }
  Rule { Widget: Inspector, Part: status, Style { Foreground: on_surface_variant } }
}
```

## How it reaches the view

Each rule names `Widget: Inspector` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `Inspector` itself

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `surface` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `detail` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `surface_container_low` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Corner_Radius` | `8` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Min_Height` | `120` | The least height it can take. |

### `fact_label` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `fact_value` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `status` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: Inspector
    Style { Background: tertiary }
  }
}
```
