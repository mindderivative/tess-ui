# DateRangeDay_Stylesheet.tdl

The look of DateRangeDay: the start and the end day are a primary circle with on_primary text; today and the day a preview ends on have a 1 pixel primary outline; the range band is surface_container_highest with a 2 pixel primary bar along its bottom edge (the preview's bar is dashed); the numbers are on_surface, a disabled day's at 38 percent; the focus ring is 3 pixels of secondary, painted over the band.

The look of [`DateRangeDay`](../../components/date-range-picker.md) (in [Date range picker](../../components/date-range-picker.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: DateRangeDay
Tesserae: "0.6"
---
# The look of DateRangeDay: the start and the end day are a primary circle with on_primary text; today and the day a preview ends on have a 1 pixel primary outline; the range band is
# surface_container_highest with a 2 pixel primary bar along its bottom edge (the preview's bar is dashed); the numbers are on_surface, a disabled day's at 38 percent; the focus ring is
# 3 pixels of secondary, painted over the band.
Styles {
  Rule { Widget: DateRangeDay, Part: band, Style { Background: surface_container_highest } }
  Rule { Widget: DateRangeDay, Part: bar, Style { Background: primary } }
  Rule { Widget: DateRangeDay, Part: dash, Style { Background: primary } }
  Rule {
    Widget: DateRangeDay
    Part: circle
    Style {
      Background: <| 'primary' if circle else 'transparent' |>
      Border_Width: <| 1 if edge else 0 |>
      Border_Color: primary
    }
  }
  Rule {
    Widget: DateRangeDay
    Part: number
    Style { Foreground: <| 'on_primary' if circle else ('on_surface@38%' if disabled else 'on_surface') |> }
  }
  Rule { Widget: DateRangeDay, Part: ring, Style { Border_Width: 3, Border_Color: secondary } }
}
```

## How it reaches the view

Each rule names `Widget: DateRangeDay` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `band` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `surface_container_highest` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `bar` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `primary` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `dash` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `primary` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `circle` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `<\| 'primary' if circle else 'transparent' \|>` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Border_Width` | `<\| 1 if edge else 0 \|>` | The width of its border, in pixels. |
| always | `Border_Color` | `primary` | The color of its border: a color or a gradient. |

### `number` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `<\| 'on_primary' if circle else ('on_surface@38%' if disabled else 'on_surface') \|>` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `ring` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Border_Width` | `3` | The width of its border, in pixels. |
| always | `Border_Color` | `secondary` | The color of its border: a color or a gradient. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: DateRangeDay
    Part: band
    Style { Background: tertiary }
  }
}
```
