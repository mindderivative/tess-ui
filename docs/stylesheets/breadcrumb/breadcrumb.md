# Breadcrumb_Stylesheet.tdl

The look of Breadcrumb: the trail is as tall as a button (40, 32, 28 dp at default, compact, dense). A link is a text button with a pill shape: `primary` text in the body role, 12 dp of padding (8 at compact and dense), at least 24 dp wide. The current item has the same padding, `on_surface` text in the prominent weight, no state layer. The separator (a chevron icon of 18 dp, 16 at dense, or the character /) is `on_surface_variant`; 2 dp separate every part. A link that is disabled is dimmed to 38 percent.

The look of [`Breadcrumb`](../../components/breadcrumb.md) (in [Breadcrumb](../../components/breadcrumb.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: Breadcrumb
Tesserae: "0.6"
---
# The look of Breadcrumb: the trail is as tall as a button (40, 32, 28 dp at default, compact, dense). A link is a text button with a pill shape: `primary` text in the body role,
# 12 dp of padding (8 at compact and dense), at least 24 dp wide. The current item has the same padding, `on_surface` text in the prominent weight, no state layer. The separator
# (a chevron icon of 18 dp, 16 at dense, or the character /) is `on_surface_variant`; 2 dp separate every part. A link that is disabled is dimmed to 38 percent.
Styles {
  Rule { Widget: Breadcrumb, Style { Height: <| 40 if density == '' else density_token(density, 'control_height') |>, Clip_Children: true } }
  Rule { Widget: Breadcrumb, Part: trail, Style { Gap: 2 } }
  Rule { Widget: Breadcrumb, Part: entry, Style { Gap: 2 } }
  Rule {
    Widget: Breadcrumb
    Part: link
    Style {
      Height: <| 40 if density == '' else density_token(density, 'control_height') |>
      Min_Width: 24
      Corner_Radius: full
      Padding: <| {'left': density_token(density or 'default', 'crumb_padding_x'), 'right': density_token(density or 'default', 'crumb_padding_x'), 'top': 0, 'bottom': 0} |>
    }
  }
  Rule {
    Widget: Breadcrumb
    Part: current
    Style {
      Height: <| 40 if density == '' else density_token(density, 'control_height') |>
      Min_Width: 24
      Padding: <| {'left': density_token(density or 'default', 'crumb_padding_x'), 'right': density_token(density or 'default', 'crumb_padding_x'), 'top': 0, 'bottom': 0} |>
    }
  }
  Rule {
    Widget: Breadcrumb
    Part: more
    Style {
      Height: <| 40 if density == '' else density_token(density, 'control_height') |>
      Min_Width: <| 40 if density == '' else density_token(density, 'control_height') |>
      Corner_Radius: full
      Padding: <| {'left': density_token(density or 'default', 'crumb_padding_x'), 'right': density_token(density or 'default', 'crumb_padding_x'), 'top': 0, 'bottom': 0} |>
    }
  }
  Rule { Widget: Breadcrumb, Part: link_text, Style { Foreground: primary } }
  Rule { Widget: Breadcrumb, Part: more_text, Style { Foreground: primary } }
  Rule { Widget: Breadcrumb, Part: current_text, Style { Foreground: on_surface } }
  Rule { Widget: Breadcrumb, Part: separator_text, Style { Foreground: on_surface_variant } }
  Rule {
    Widget: Breadcrumb
    Part: separator_icon
    Style {
      Foreground: on_surface_variant
      Width: <| density_token(density or 'default', 'crumb_icon') |>
      Height: <| density_token(density or 'default', 'crumb_icon') |>
    }
  }
  Rule { Widget: Breadcrumb, Part: link, State: disabled, Style { Opacity: 0.38 } }
}
```

## How it reaches the view

Each rule names `Widget: Breadcrumb` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `Breadcrumb` itself

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| 40 if density == '' else density_token(density, 'control_height') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Clip_Children` | `true` | Whether children are cut off at its edge. |

### `trail` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Gap` | `2` | Space between its children. |

### `entry` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Gap` | `2` | Space between its children. |

### `link` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| 40 if density == '' else density_token(density, 'control_height') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Min_Width` | `24` | The least width it can take. |
| always | `Corner_Radius` | `full` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Padding` | `<\| {'left': density_token(density or 'default', 'crumb_padding_x'), 'right': density_token(density or 'defaul…` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |
| state `disabled` | `Opacity` | `0.38` | From 0 (clear) to 1 (opaque). |

### `current` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| 40 if density == '' else density_token(density, 'control_height') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Min_Width` | `24` | The least width it can take. |
| always | `Padding` | `<\| {'left': density_token(density or 'default', 'crumb_padding_x'), 'right': density_token(density or 'defaul…` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |

### `more` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| 40 if density == '' else density_token(density, 'control_height') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Min_Width` | `<\| 40 if density == '' else density_token(density, 'control_height') \|>` | The least width it can take. |
| always | `Corner_Radius` | `full` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Padding` | `<\| {'left': density_token(density or 'default', 'crumb_padding_x'), 'right': density_token(density or 'defaul…` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |

### `link_text` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `primary` | Its text or glyph colour: a theme role, `#RRGGBB`, any CSS colour, or a gradient. |

### `more_text` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `primary` | Its text or glyph colour: a theme role, `#RRGGBB`, any CSS colour, or a gradient. |

### `current_text` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface` | Its text or glyph colour: a theme role, `#RRGGBB`, any CSS colour, or a gradient. |

### `separator_text` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph colour: a theme role, `#RRGGBB`, any CSS colour, or a gradient. |

### `separator_icon` (Icon)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph colour: a theme role, `#RRGGBB`, any CSS colour, or a gradient. |
| always | `Width` | `<\| density_token(density or 'default', 'crumb_icon') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `<\| density_token(density or 'default', 'crumb_icon') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: Breadcrumb
    Part: link_text
    Style { Foreground: tertiary }
  }
}
```
