# Banner_Stylesheet.tdl

The look of Banner: a full-width bar with square corners at level 1; info is surface_container_low with on_surface_variant text and primary actions, warning is tertiary_container and error error_container, each with its on_* role for text, icon and actions. Height, padding, gap and icon size follow the density (single line 52, 44 and 36 dp; padding 6 16, 6 12 and 4 8). The text is vertically padded to the control height of the density so the icon and the buttons, which sit at the top of the row, are centered on its first line. High contrast draws a 1 dp outline stroke and no shadow.

The look of [`Banner`](../../components/banners.md) (in [Banners](../../components/banners.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: Banner
Tesserae: "0.6"
---
# The look of Banner: a full-width bar with square corners at level 1; info is surface_container_low with on_surface_variant text and primary actions, warning is tertiary_container and error error_container,
# each with its on_* role for text, icon and actions. Height, padding, gap and icon size follow the density (single line 52, 44 and 36 dp; padding 6 16, 6 12 and 4 8). The text is vertically padded to the
# control height of the density so the icon and the buttons, which sit at the top of the row, are centered on its first line. High contrast draws a 1 dp outline stroke and no shadow.
Styles {
  Rule {
    Widget: Banner
    Part: bar
    Style {
      Corner_Radius: 0
      Elevation: <| 0 if app.high_contrast else 1 |>
      Border_Width: <| 1 if app.high_contrast else 0 |>
      Border_Color: outline
      Padding: <| {'left': density_token(density or 'default', 'banner_pad_x'), 'right': density_token(density or 'default', 'banner_pad_x'), 'top': density_token(density or 'default', 'banner_pad_y'), 'bottom': density_token(density or 'default', 'banner_pad_y')} |>
    }
  }
  Rule {
    Widget: Banner
    Part: text_box
    Style { Padding: <| {'left': 0, 'right': 0, 'top': (density_token(density or 'default', 'control_height') - 20) / 2, 'bottom': (density_token(density or 'default', 'control_height') - 20) / 2} |> }
  }
  Rule { Widget: Banner, Part: message, Style { Foreground: <| {'info': 'on_surface_variant', 'warning': 'on_tertiary_container', 'error': 'on_error_container'}[variant] |> } }
  Rule { Widget: Banner, Part: message_alert, Style { Foreground: <| {'info': 'on_surface_variant', 'warning': 'on_tertiary_container', 'error': 'on_error_container'}[variant] |> } }
  Rule { Widget: Banner, Part: message_urgent, Style { Foreground: <| {'info': 'on_surface_variant', 'warning': 'on_tertiary_container', 'error': 'on_error_container'}[variant] |> } }
  Rule {
    Widget: Banner
    Part: icon
    Style { Width: <| density_token(density or 'default', 'banner_icon') |>, Height: <| density_token(density or 'default', 'banner_icon') |> }
  }
  Rule {
    Widget: Banner
    Part: action
    Style {
      Height: <| density_token(density or 'default', 'control_height') |>
      Corner_Radius: full
      Align_Content: center
      Padding { Left: 12, Right: 12, Top: 0, Bottom: 0 }
    }
  }
  Rule { Widget: Banner, Part: divider, Style { Background: outline_variant } }

  # info
  Rule { Widget: Banner, Variant: info, Part: bar, Style { Background: surface_container_low } }
  Rule { Widget: Banner, Variant: info, Part: icon, Style { Foreground: on_surface_variant } }
  Rule { Widget: Banner, Variant: info, Part: action_text, Style { Foreground: primary } }

  # warning
  Rule { Widget: Banner, Variant: warning, Part: bar, Style { Background: tertiary_container } }
  Rule { Widget: Banner, Variant: warning, Part: icon, Style { Foreground: on_tertiary_container } }
  Rule { Widget: Banner, Variant: warning, Part: action_text, Style { Foreground: on_tertiary_container } }

  # error
  Rule { Widget: Banner, Variant: error, Part: bar, Style { Background: error_container } }
  Rule { Widget: Banner, Variant: error, Part: icon, Style { Foreground: on_error_container } }
  Rule { Widget: Banner, Variant: error, Part: action_text, Style { Foreground: on_error_container } }
}
```

## How it reaches the view

Each rule names `Widget: Banner` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `bar` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Corner_Radius` | `0` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Elevation` | `<\| 0 if app.high_contrast else 1 \|>` | A shadow level, 0 to 5. |
| always | `Border_Width` | `<\| 1 if app.high_contrast else 0 \|>` | The width of its border, in pixels. |
| always | `Border_Color` | `outline` | The color of its border: a color or a gradient. |
| always | `Padding` | `<\| {'left': density_token(density or 'default', 'banner_pad_x'), 'right': density_token(density or 'default',…` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |
| `Variant: info` | `Background` | `surface_container_low` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| `Variant: warning` | `Background` | `tertiary_container` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| `Variant: error` | `Background` | `error_container` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `text_box` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Padding` | `<\| {'left': 0, 'right': 0, 'top': (density_token(density or 'default', 'control_height') - 20) / 2, 'bottom':…` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |

### `message` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `<\| {'info': 'on_surface_variant', 'warning': 'on_tertiary_container', 'error': 'on_error_container'}[variant]…` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `message_alert` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `<\| {'info': 'on_surface_variant', 'warning': 'on_tertiary_container', 'error': 'on_error_container'}[variant]…` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `message_urgent` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `<\| {'info': 'on_surface_variant', 'warning': 'on_tertiary_container', 'error': 'on_error_container'}[variant]…` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `icon` (Icon)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Width` | `<\| density_token(density or 'default', 'banner_icon') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `<\| density_token(density or 'default', 'banner_icon') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| `Variant: info` | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |
| `Variant: warning` | `Foreground` | `on_tertiary_container` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |
| `Variant: error` | `Foreground` | `on_error_container` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `action` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'control_height') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Corner_Radius` | `full` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Align_Content` | `center` | Where its children sit: `top_left`, `Top`, `top_right`, `Left`, `center`, `Right`, `bottom_left`, `Bottom` or `bottom_right`. Not set, they fill the space across the layout. |
| always | `Padding` | `{ Left: 12, Right: 12, Top: 0, Bottom: 0 }` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |

### `divider` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `outline_variant` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `action_text` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| `Variant: info` | `Foreground` | `primary` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |
| `Variant: warning` | `Foreground` | `on_tertiary_container` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |
| `Variant: error` | `Foreground` | `on_error_container` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: Banner
    Part: message
    Style { Foreground: tertiary }
  }
}
```
