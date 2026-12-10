# DateRangePicker_Stylesheet.tdl

The look of DateRangePicker (Material 3, ux spec Date Range Picker): the two fields are outlined boxes (1 pixel outline, 4 pixel corners; 2 pixels of primary while the field has the keyboard, error while it is the field the message is about), the popup a surface_container_high flyout with 16 pixel corners at elevation 3, the months in title_small and on_surface_variant, the weekday initials on_surface_variant, a 1 pixel outline_variant line after the quick ranges, the error line in error.

The look of [`DateRangePicker`](../../components/date-range-picker.md) (in [Date range picker](../../components/date-range-picker.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: DateRangePicker
Tesserae: "0.6"
---
# The look of DateRangePicker (Material 3, ux spec Date Range Picker): the two fields are outlined boxes (1 pixel outline, 4 pixel corners; 2 pixels of primary while the field has the keyboard, error
# while it is the field the message is about), the popup a surface_container_high flyout with 16 pixel corners at elevation 3, the months in title_small and on_surface_variant, the weekday initials
# on_surface_variant, a 1 pixel outline_variant line after the quick ranges, the error line in error.
Styles {
  Rule { Widget: DateRangePicker, Part: start_box, Style { Border_Width: 1, Border_Color: outline, Corner_Radius: 4 } }
  Rule { Widget: DateRangePicker, Part: end_box, Style { Border_Width: 1, Border_Color: outline, Corner_Radius: 4 } }
  Rule { Widget: DateRangePicker, Part: start_box, State: hovered, Style { Border_Color: on_surface } }
  Rule { Widget: DateRangePicker, Part: end_box, State: hovered, Style { Border_Color: on_surface } }
  Rule { Widget: DateRangePicker, Part: start_box, State: focused, Style { Border_Width: 2, Border_Color: primary } }
  Rule { Widget: DateRangePicker, Part: end_box, State: focused, Style { Border_Width: 2, Border_Color: primary } }
  Rule { Widget: DateRangePicker, Part: start_input, Style { Foreground: on_surface, Background: transparent } }
  Rule { Widget: DateRangePicker, Part: end_input, Style { Foreground: on_surface, Background: transparent } }
  Rule { Widget: DateRangePicker, Part: separator, Style { Foreground: on_surface_variant } }
  Rule { Widget: DateRangePicker, Part: error_line, Style { Foreground: error } }
  Rule { Widget: DateRangePicker, Part: live, Style { Foreground: on_surface_variant } }
  Rule {
    Widget: DateRangePicker
    Part: surface
    Style {
      Background: surface_container_high
      Corner_Radius: 16
      Elevation: 3
    }
  }
  Rule { Widget: DateRangePicker, Part: divider, Style { Background: outline_variant } }
  Rule { Widget: DateRangePicker, Part: month, Style { Foreground: on_surface_variant } }
  Rule { Widget: DateRangePicker, Part: initial, Style { Foreground: on_surface_variant } }
}
```

## How it reaches the view

Each rule names `Widget: DateRangePicker` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `start_box` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Border_Width` | `1` | The width of its border, in pixels. |
| always | `Border_Color` | `outline` | The color of its border: a color or a gradient. |
| always | `Corner_Radius` | `4` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| state `hovered` | `Border_Color` | `on_surface` | The color of its border: a color or a gradient. |
| state `focused` | `Border_Width` | `2` | The width of its border, in pixels. |
| state `focused` | `Border_Color` | `primary` | The color of its border: a color or a gradient. |

### `end_box` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Border_Width` | `1` | The width of its border, in pixels. |
| always | `Border_Color` | `outline` | The color of its border: a color or a gradient. |
| always | `Corner_Radius` | `4` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| state `hovered` | `Border_Color` | `on_surface` | The color of its border: a color or a gradient. |
| state `focused` | `Border_Width` | `2` | The width of its border, in pixels. |
| state `focused` | `Border_Color` | `primary` | The color of its border: a color or a gradient. |

### `start_input` (TextInput)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |
| always | `Background` | `transparent` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `end_input` (TextInput)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |
| always | `Background` | `transparent` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `separator` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `error_line` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `error` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `live` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `surface` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `surface_container_high` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Corner_Radius` | `16` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Elevation` | `3` | A shadow level, 0 to 5. |

### `divider` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `outline_variant` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `month` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `initial` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: DateRangePicker
    Part: start_input
    Style { Background: tertiary }
  }
}
```
